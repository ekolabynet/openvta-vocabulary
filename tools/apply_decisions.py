#!/usr/bin/env python3
"""Decyzje kuratora z candidates.tsv → słownictwo (rdzeń albo nakładka). Idempotentne.

  accept_core            nowy wpis rdzenia, status accepted
  propose_core           nowy wpis rdzenia, status proposed (wtyczka pokaże „do przeglądu”)
  accept_local:<nazwa>   wpis w overlays/<nazwa>/entries.tsv, tier local, status accepted
  keep_private, reject   bez zmian w repozytorium

Kandydat bez skrótu (zmieniona podpowiedź) wymaga skrótu w decision_note („skrót: xyz”).
Wpis, który już jest (ta sama para skrót + tekst), nie jest dopisywany drugi raz.
  python3 tools/apply_decisions.py harvest/2026-12/candidates.tsv --version 0.2.0 [--dry-run]
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402

ROLE_BY_TEXT = (("takson", re.compile(r"^[A-Z][a-z]+ ")), ("dopina", re.compile(r"^\(")), ("otwiera", re.compile(r"^•")))


def guess_role(text):
    for role, rx in ROLE_BY_TEXT:
        if rx.search(text):
            return role
    return "dopina"


def next_id(rows, prefix):
    nums = [int(m.group(1)) for r in rows for m in [re.fullmatch(re.escape(prefix) + r"(\d+)", r["entry_id"])] if m]
    return f"{prefix}{(max(nums) if nums else 0) + 1:04d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("candidates")
    ap.add_argument("--version", required=True, help="wersja słownictwa, od której wpis obowiązuje (since)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    _, cands = V.read_tsv(a.candidates)
    core_path = os.path.join(V.VOCAB, "entries.tsv")
    core = V.load_entries()
    overlays = {}
    added, skipped = [], []
    for c in cands:
        d = c["decision"].strip()
        if d in ("", "keep_private", "reject"):
            continue
        short = c["shortcut"]
        m = re.search(r"skrót:\s*(\S+)", c["decision_note"])
        if m:
            short = m.group(1)
        if not short:
            skipped.append(f"{c['cand_id']}: brak skrótu (dopisz „skrót: …” w decision_note)")
            continue
        if d in ("accept_core", "propose_core"):
            target, tier, prefix = core, "core", "e"
            status = "accepted" if d == "accept_core" else "proposed"
        elif d.startswith("accept_local:"):
            name = d.split(":", 1)[1]
            if not re.fullmatch(r"[a-z][a-z0-9_]*", name):
                skipped.append(f"{c['cand_id']}: nazwa nakładki „{name}” (małe litery, cyfry, _)")
                continue
            if name not in overlays:
                p = os.path.join(V.ROOT, "overlays", name, "entries.tsv")
                overlays[name] = (p, V.read_tsv(p)[1] if os.path.exists(p) else [])
            target, tier, prefix, status = overlays[name][1], "local", name, "accepted"
        else:
            skipped.append(f"{c['cand_id']}: nieznana decyzja „{d}”")
            continue
        if any(r["shortcut"] == short and r["text"] == c["text"] for r in target + core):
            skipped.append(f"{c['cand_id']}: już jest ({short} = {c['text']})")
            continue
        e = {"entry_id": next_id(target, prefix), "shortcut": short, "text": c["text"], "language": "pl-PL",
             "role": guess_role(c["text"]), "type": "takson" if guess_role(c["text"]) == "takson" else "fraza",
             "tier": tier, "status": status, "engine_tags": V.engine_tags(c["text"]), "organ": V.organ_of(c["text"]),
             "taxon_id": "", "replaced_by": "", "source": f"zwrot: {c['origin']}", "since": a.version,
             "note": c["decision_note"]}
        target.append(e)
        added.append(f"{e['entry_id']} [{tier}/{status}] {short} = {c['text']}")
    for x in added:
        print("dodany " + x)
    for x in skipped:
        print("pominięty " + x)
    if a.dry_run or not added:
        print("bez zapisu" if a.dry_run else "nic do zapisania")
        return
    V.write_tsv(core_path, V.ENTRY_COLUMNS, core,
                comment="Wpisy słownika OpenVTA. Kolumny engine_tags i organ liczy silnik (tools/validate.py sprawdza zgodność).")
    for name, (p, rows) in overlays.items():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        V.write_tsv(p, V.ENTRY_COLUMNS, rows, comment=f"Nakładka „{name}” (tier local). Schemat jak vocabulary/entries.tsv.")
    print("Sprawdź: python3 tools/validate.py" + "".join(f" --overlay overlays/{n}/entries.tsv" for n in overlays))


if __name__ == "__main__":
    main()
