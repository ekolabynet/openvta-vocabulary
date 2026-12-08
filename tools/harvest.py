#!/usr/bin/env python3
"""Zbiórka nowych wpisów ze zwrotu z terenu → lista kandydatów do przeglądu.

Czyta bazy zwrotu (dane.gpkg z modułem OpenVTA v1.3): skróty dopisane w terenie (openvta_dictionary,
status „new”) i podpowiedzi zmienione przez wykonawcę (openvta_suggestions, decyzja „modified”).
Każdego kandydata klasyfikuje mechanicznie, zanim oceni go człowiek albo AI:

  jest           ta sama para skrót + tekst jest już w słownictwie
  alias          to samo brzmienie jest pod innym skrótem — nowy skrót do istniejącego wpisu
  wariant        inne brzmienie, ale silnik czyta je tak samo jak istniejący wpis (ta sama sygnatura)
  nowa_forma     te same pojęcia (znaczniki), inne parametry — nowe brzmienie znanego pojęcia
  takson         nazwa łacińska; z --gbif dopasowanie do GBIF Backbone
  opisowe        silnik nie znajduje pojęcia — do oceny znaczenia (AI + kurator), z trzema najbliższymi wpisami

Do każdego: ile opisów drzew go używa i ilu wykonawców. Wynik: candidates.tsv z pustą kolumną decision
(wypełnia kurator, potem tools/apply_decisions.py) i candidates.md do zgłoszenia albo rozmowy z AI.
  python3 tools/harvest.py zwrot1/dane.gpkg [zwrot2/dane.gpkg …] --out harvest/2026-12 [--overlay …] [--gbif]
"""
import argparse
import difflib
import os
import re
import sqlite3
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402

CAND_COLUMNS = ["cand_id", "class", "shortcut", "text", "engine_tags", "organ", "match_entry", "match_text",
                "uses", "operators", "origin", "shortcut_clash", "nearest", "gbif", "decision", "decision_note"]
LATIN = re.compile(r"^[A-Z][a-z]+( [a-z×x-]+)?( (subsp|var|f)\. [a-z-]+)?( '[^']+')?$")
ACTIONS = """decision (wypełnia kurator): accept_core | propose_core | accept_local:<nakładka> | keep_private | reject
  accept_core — wpis rdzenia od następnej wersji; propose_core — rdzeń ze statusem „proposed”;
  accept_local:<nakładka> — do overlays/<nakładka>/entries.tsv; keep_private — zostaje u wykonawcy; reject — odrzucony."""


def tables(con):
    return [r[0] for r in con.execute("select name from sqlite_master where type='table'")]


def cols(con, t):
    return [r[1] for r in con.execute(f'pragma table_info("{t}")')]


def read_return(path):
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        ts = tables(con)
        cands, descs = [], []
        trees = next((t for t in ts if {"tree_uuid", "description"} <= set(cols(con, t))), None)
        if trees:
            descs = [r[0] for r in con.execute(f'select description from "{trees}" where description is not null')]
        if "openvta_dictionary" in ts:
            for s, t, op in con.execute("select shortcut, text, operator_id from openvta_dictionary where status = 'new'"):
                cands.append({"shortcut": s or "", "text": t or "", "operator": op or "", "origin": "skrót z terenu"})
        if "openvta_suggestions" in ts:
            q = ("select suggestion, final_text, operator_id from openvta_suggestions "
                 "where decision = 'modified' and final_text is not null and final_text <> suggestion")
            for sug, fin, op in con.execute(q):
                cands.append({"shortcut": "", "text": fin, "operator": op or "",
                              "origin": f"zmieniona podpowiedź („{sug}”)"})
        return cands, descs
    finally:
        con.close()


def gbif_match(name):
    import json
    import urllib.parse
    import urllib.request
    q = urllib.parse.urlencode({"name": re.sub(r"\s*'[^']*'", "", name), "kingdom": "Plantae", "strict": "true"})
    try:
        with urllib.request.urlopen(f"https://api.gbif.org/v1/species/match?{q}", timeout=30) as r:
            m = json.load(r)
    except OSError as e:
        return f"błąd zapytania: {e}"
    if m.get("matchType") != "EXACT":
        return f"brak dokładnego dopasowania ({m.get('matchType')})"
    return f"{m['usageKey']} {m.get('scientificName', '')} {m.get('status', '')}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("returns", nargs="+", help="bazy zwrotu (dane.gpkg)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--overlay", action="append", default=[], help="nakładki do porównania (entries.tsv)")
    ap.add_argument("--gbif", action="store_true", help="dopasuj nazwy łacińskie w GBIF Backbone (sieć)")
    a = ap.parse_args()

    known = [e for e in V.load_entries() if e["status"] != "deprecated"]
    for ov in a.overlay:
        known += [e for e in V.read_tsv(ov)[1] if e["status"] != "deprecated"]
    pairs = {(e["shortcut"], e["text"]): e for e in known}
    by_norm = {V.norm(e["text"]): e for e in known}
    by_short = defaultdict(list)
    for e in known:
        by_short[e["shortcut"]].append(e)
    by_sig, by_tagset = {}, defaultdict(list)
    for e in known:
        if e["role"] == "takson":
            continue
        sig = V.signature(e["text"])
        if sig:
            by_sig.setdefault(sig, e)
            by_tagset[tuple(sorted({s[0] for s in sig}))].append(e)
    norms = list(by_norm)

    raw, descs = [], []
    for p in a.returns:
        c, d = read_return(p)
        for x in c:
            x["file"] = p
        raw += c
        descs += d
    fdescs = [V.norm(d) for d in descs]

    merged = {}
    for c in raw:
        key = (c["shortcut"], V.norm(c["text"]))
        m = merged.setdefault(key, {"shortcut": c["shortcut"], "text": c["text"], "ops": set(), "origin": set()})
        if c["operator"]:
            m["ops"].add(c["operator"])
        m["origin"].add(c["origin"])

    out = []
    for i, ((short, ntext), c) in enumerate(sorted(merged.items()), 1):
        text = c["text"].strip()
        r = {"cand_id": f"c{i:04d}", "shortcut": short, "text": text, "operators": str(len(c["ops"])),
             "origin": "; ".join(sorted(c["origin"])), "engine_tags": V.engine_tags(text), "organ": V.organ_of(text),
             "uses": str(sum(1 for d in fdescs if ntext and ntext in d)), "decision": "", "decision_note": "",
             "match_entry": "", "match_text": "", "nearest": "", "gbif": ""}
        clash = [e for e in by_short.get(short, []) if V.norm(e["text"]) != ntext] if short else []
        r["shortcut_clash"] = "; ".join(f"{e['entry_id']} {e['text']}" for e in clash[:3])
        sig = V.signature(text)
        if (short, text) in pairs:
            r["class"], e = "jest", pairs[(short, text)]
        elif ntext in by_norm:
            r["class"], e = "alias", by_norm[ntext]
        elif sig and sig in by_sig:
            r["class"], e = "wariant", by_sig[sig]
        elif sig and tuple(sorted({s[0] for s in sig})) in by_tagset:
            r["class"], e = "nowa_forma", by_tagset[tuple(sorted({s[0] for s in sig}))][0]
        elif LATIN.match(text):
            r["class"], e = "takson", None
            r["gbif"] = gbif_match(text) if a.gbif else "nie sprawdzano (--gbif)"
        else:
            r["class"], e = "opisowe", None
        if e is not None:
            r["match_entry"], r["match_text"] = e["entry_id"], e["text"]
        if r["class"] in ("opisowe", "nowa_forma", "takson"):
            near = difflib.get_close_matches(ntext, norms, n=3, cutoff=0.5)
            r["nearest"] = " ‖ ".join(f"{by_norm[n]['entry_id']} {by_norm[n]['text']}" for n in near)
        out.append(r)

    os.makedirs(a.out, exist_ok=True)
    V.write_tsv(os.path.join(a.out, "candidates.tsv"), CAND_COLUMNS, out,
                comment=f"Kandydaci ze zwrotu: {', '.join(a.returns)}\n{ACTIONS}")
    order = ["opisowe", "nowa_forma", "wariant", "alias", "takson", "jest"]
    title = {"opisowe": "Opisowe — do oceny znaczenia (AI + kurator)", "nowa_forma": "Nowe brzmienia znanych pojęć",
             "wariant": "Warianty istniejących wpisów (ta sama sygnatura)", "alias": "Nowe skróty do istniejących wpisów",
             "takson": "Nazwy łacińskie", "jest": "Już w słownictwie"}
    with open(os.path.join(a.out, "candidates.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# Kandydaci ze zwrotu ({len(out)})\n\nŹródła: {', '.join(os.path.basename(p) for p in a.returns)}; "
                 f"opisów drzew: {len(descs)}.\n\n")
        for k in order:
            rows = [r for r in out if r["class"] == k]
            if not rows:
                continue
            fh.write(f"## {title[k]} ({len(rows)})\n\n| id | skrót | tekst | pojęcia | użycia / wykonawcy | porównanie |\n|---|---|---|---|---|---|\n")
            for r in rows:
                ref = r["match_entry"] and f"{r['match_entry']} „{r['match_text']}”" or r["nearest"] or r.get("gbif", "")
                if r["shortcut_clash"]:
                    ref += f" — skrót zajęty: {r['shortcut_clash']}"
                fh.write(f"| {r['cand_id']} | `{r['shortcut']}` | {r['text']} | {r['engine_tags'] or '—'} | "
                         f"{r['uses']} / {r['operators']} | {ref} |\n")
            fh.write("\n")
        fh.write("## Pytania do oceny znaczenia\n\nDla każdego kandydata „opisowego”: czy to nowe pojęcie, czy inne brzmienie "
                 "pojęcia z listy najbliższych? Jeśli nowe — jaki organ (strefa S/P/K/B/W), jaka rola w łańcuchu "
                 "(stressor_input → structural_mediator → endogenous_response → vitality_state; management; status), "
                 "czy ma sprawcę (takson) i czy wpływa na grupę zał. 5? Odpowiedź wpisz w decision i decision_note.\n")
    from collections import Counter
    cnt = Counter(r["class"] for r in out)
    print(f"kandydaci: {len(out)} (" + ", ".join(f"{k} {cnt[k]}" for k in order if cnt[k]) + f"); opisów drzew: {len(descs)}")
    print(f"zapisano: {a.out}/candidates.tsv, {a.out}/candidates.md")


if __name__ == "__main__":
    main()
