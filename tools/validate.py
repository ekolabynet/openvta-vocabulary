#!/usr/bin/env python3
"""Kontrola słownictwa OpenVTA (uruchamiana w CI przy każdym PR).

Błędy (kod 1): schemat kolumn, powtórzone ID, nieznane stopnie i statusy, wycofany wpis bez następcy,
odwołania do nieistniejących taksonów i pojęć, para skrót+tekst powtórzona, pojęcia niezgodne z profilem,
kolumny liczone (engine_tags, organ) niezgodne z silnikiem — wtedy --fix przelicza je na miejscu.
Ostrzeżenia: skrót z kilkoma rozwinięciami, to samo brzmienie pod kilkoma skrótami, brak definicji,
takson bez klucza GBIF.
  python3 tools/validate.py [--fix] [--overlay overlays/<nazwa>/entries.tsv …]
"""
import argparse
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402


def check(entries, tags, taxa, errors, warns, where="core", core_ids=None):
    ids = Counter(e["entry_id"] for e in entries)
    for i, n in ids.items():
        if n > 1:
            errors.append(f"{where}: entry_id {i} powtórzone {n}×")
    known_ids = set(ids) | set(core_ids or ())
    tag_names = {t["tag"] for t in tags}
    taxon_ids = {t["taxon_id"] for t in taxa}
    pairs = Counter((e["shortcut"], e["text"]) for e in entries if e["status"] != "deprecated")
    for (s, t), n in pairs.items():
        if n > 1:
            errors.append(f"{where}: para skrót+tekst powtórzona {n}×: {s} = {t}")
    for e in entries:
        eid = e["entry_id"]
        if not re.fullmatch(r"[a-z][a-z0-9_]*\d+", eid):
            errors.append(f"{where}: {eid}: zła postać entry_id")
        if e["tier"] not in V.TIERS:
            errors.append(f"{where}: {eid}: tier „{e['tier']}” (dozwolone: {', '.join(V.TIERS)})")
        if where == "core" and e["tier"] != "core":
            errors.append(f"{eid}: w vocabulary/entries.tsv tylko tier core; local i private idą do nakładek")
        if e["status"] not in V.STATUSES:
            errors.append(f"{where}: {eid}: status „{e['status']}”")
        if e["role"] not in V.ROLES:
            errors.append(f"{where}: {eid}: rola „{e['role']}”")
        if not e["shortcut"] or not e["text"]:
            errors.append(f"{where}: {eid}: pusty skrót albo tekst")
        if e["status"] == "deprecated":
            if not e["replaced_by"]:
                errors.append(f"{where}: {eid}: wycofany bez replaced_by (wpisów się nie kasuje; wskaż następcę albo „none”)")
            elif e["replaced_by"] != "none" and e["replaced_by"] not in known_ids:
                errors.append(f"{where}: {eid}: replaced_by {e['replaced_by']} nie istnieje")
        if e["taxon_id"] and e["taxon_id"] not in taxon_ids:
            errors.append(f"{where}: {eid}: taxon_id {e['taxon_id']} nie ma w taxa.tsv")
        for t in filter(None, e["engine_tags"].split("|")):
            if t not in tag_names:
                errors.append(f"{where}: {eid}: znacznik {t} nie ma w tags.tsv")
    by_short = defaultdict(set)
    by_text = defaultdict(set)
    for e in entries:
        if e["status"] != "deprecated":
            by_short[e["shortcut"]].add(e["text"])
            by_text[V.norm(e["text"])].add(e["shortcut"])
    multi = {s: t for s, t in by_short.items() if len(t) > 1}
    alias = {t: s for t, s in by_text.items() if len(s) > 1}
    if multi:
        warns.append(f"{where}: {len(multi)} skrótów z kilkoma rozwinięciami (Gboard pokaże wybór): "
                     + ", ".join(sorted(multi)[:12]) + (" …" if len(multi) > 12 else ""))
    if alias:
        warns.append(f"{where}: {len(alias)} brzmień pod kilkoma skrótami (aliasy): "
                     + "; ".join("/".join(sorted(s)) for s in list(alias.values())[:10]) + (" …" if len(alias) > 10 else ""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fix", action="store_true", help="przelicz engine_tags i organ silnikiem i zapisz")
    ap.add_argument("--overlay", action="append", default=[], help="plik entries.tsv nakładki (tier local/private)")
    a = ap.parse_args()
    errors, warns = [], []

    head, entries = V.read_tsv(os.path.join(V.VOCAB, "entries.tsv"))
    if head != V.ENTRY_COLUMNS:
        errors.append(f"entries.tsv: kolumny {head} ≠ {V.ENTRY_COLUMNS}")
    th, tags = V.read_tsv(os.path.join(V.VOCAB, "tags.tsv"))
    if th != V.TAG_COLUMNS:
        errors.append(f"tags.tsv: kolumny {th} ≠ {V.TAG_COLUMNS}")
    xh, taxa = V.read_tsv(os.path.join(V.VOCAB, "taxa.tsv"))
    if xh != V.TAXON_COLUMNS:
        errors.append(f"taxa.tsv: kolumny {xh} ≠ {V.TAXON_COLUMNS}")
    if errors:
        print("\n".join("BŁĄD " + e for e in errors))
        sys.exit(1)

    prof = V.load_profile()
    ptags = {k: d for k, d in prof["znaczniki"].items() if not k.startswith("_")}
    for t in tags:
        if t["tag"] not in ptags:
            errors.append(f"tags.tsv: {t['tag']} nie ma w profilu (mappings/)")
            continue
        if t["zone"] != ptags[t["tag"]]["strefa"] or t["causal_role"] != ptags[t["tag"]]["rola"]:
            errors.append(f"tags.tsv: {t['tag']}: strefa/rola niezgodne z profilem")
        if t["zone"] not in V.ZONES or t["causal_role"] not in V.CAUSAL_ROLES:
            errors.append(f"tags.tsv: {t['tag']}: nieznana strefa albo rola")
    for k in set(ptags) - {t["tag"] for t in tags}:
        errors.append(f"tags.tsv: brak pojęcia {k} z profilu")
    nodef = [t["tag"] for t in tags if not t["definition_pl"]]
    if nodef:
        warns.append(f"tags.tsv: {len(nodef)}/{len(tags)} pojęć bez definicji")

    drift = 0
    for e in entries:
        if e["role"] == "takson":
            continue
        want = {"engine_tags": V.engine_tags(e["text"]), "organ": V.organ_of(e["text"])}
        for k, v in want.items():
            if e[k] != v:
                drift += 1
                if a.fix:
                    e[k] = v
                elif drift <= 10:
                    errors.append(f"{e['entry_id']}: {k} „{e[k]}” ≠ silnik „{v}” (tools/validate.py --fix)")
    if drift and a.fix:
        V.write_tsv(os.path.join(V.VOCAB, "entries.tsv"), V.ENTRY_COLUMNS, entries,
                    comment="Wpisy słownika OpenVTA. Kolumny engine_tags i organ liczy silnik (tools/validate.py sprawdza zgodność).")
        print(f"przeliczone kolumny: {drift}")
    elif drift > 10:
        errors.append(f"… razem {drift} niezgodności kolumn liczonych")

    check(entries, tags, taxa, errors, warns)
    for ov in a.overlay:
        oh, oe = V.read_tsv(ov)
        if oh != V.ENTRY_COLUMNS:
            errors.append(f"{ov}: kolumny niezgodne ze schematem")
            continue
        for e in oe:
            if e["tier"] == "core":
                errors.append(f"{ov}: {e['entry_id']}: nakładka nie może mieć tier core")
        check(oe, tags, taxa, errors, warns, where=ov, core_ids=[e["entry_id"] for e in entries])

    nokey = [t["name_latin"] for t in taxa if not t["gbif_key"]]
    if nokey:
        warns.append(f"taxa.tsv: {len(nokey)} bez klucza GBIF: " + ", ".join(nokey))

    for w in warns:
        print("uwaga " + w)
    for e in errors:
        print("BŁĄD " + e)
    st = Counter((e["tier"], e["status"]) for e in entries)
    print(f"wpisy: {len(entries)} ({', '.join(f'{k[0]}/{k[1]} {v}' for k, v in sorted(st.items()))}); "
          f"pojęcia: {len(tags)}; taksony: {len(taxa)}; błędy: {len(errors)}, uwagi: {len(warns)}")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
