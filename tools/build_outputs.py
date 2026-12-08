#!/usr/bin/env python3
"""Słownik do użycia: plik Gboard i tabela dla wtyczki WorkField OpenVTA (format openvta_dictionary_v1_7.tsv).

Składa warstwy w kolejności: rdzeń (vocabulary/entries.tsv) → nakładki (--overlay, np. organizacji
albo użytkownika). Wycofane wpisy nie wchodzą. Status w tabeli wtyczki: accepted → active,
proposed → new (wtyczka pokazuje je jako „do przeglądu”).
Bez nakładek wynik jest bajt w bajt równy słownikowi v1.7 (tests/test_roundtrip.py).

  python3 tools/build_outputs.py --out dist [--overlay overlays/<nazwa>/entries.tsv …] [--name openvta_dictionary]
"""
import argparse
import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402

PLUGIN_STATUS = {"accepted": "active", "proposed": "new"}


def layered(overlays):
    rows = [e for e in V.load_entries() if e["status"] != "deprecated"]
    seen = {(e["shortcut"], e["text"]) for e in rows}
    for ov in overlays:
        for e in V.read_tsv(ov)[1]:
            if e["status"] == "deprecated" or (e["shortcut"], e["text"]) in seen:
                continue
            seen.add((e["shortcut"], e["text"]))
            rows.append(e)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="dist")
    ap.add_argument("--overlay", action="append", default=[])
    ap.add_argument("--name", default="openvta_dictionary")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rows = layered(a.overlay)
    gb = os.path.join(a.out, f"{a.name}_gboard.txt")
    with open(gb, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Gboard Dictionary version:2\n# Gboard Dictionary format:shortcut\tword\tlanguage_tag\tpos_tag\n")
        for e in rows:
            fh.write(f"{e['shortcut']}\t{e['text']}\t{e['language']}\t\n")
    tsv = os.path.join(a.out, f"{a.name}.tsv")
    with open(tsv, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("shortcut\ttext\tlanguage\trole\ttype\tstatus\tsource\n")
        for e in rows:
            fh.write("\t".join([e["shortcut"], e["text"], e["language"], e["role"], e["type"],
                                PLUGIN_STATUS[e["status"]], e["source"]]) + "\n")
    for p in (gb, tsv):
        print(f"{p}: {len(rows)} wpisów, sha256 {hashlib.sha256(open(p, 'rb').read()).hexdigest()}")


if __name__ == "__main__":
    main()
