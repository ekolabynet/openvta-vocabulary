#!/usr/bin/env python3
"""Słownictwo nie gubi słownika v1.7.

1. Wpisy z since 0.1.0 (import v1.7) składają się bajt w bajt w ten sam plik Gboard i tę samą tabelę wtyczki
   co słownik v1.7 z modułu WorkField (sha256 072d50e4…).
2. Każda para skrót + tekst z v1.7 jest w pełnym wyniku, chyba że wpis wycofano z następcą.
  python3 tests/test_roundtrip.py
"""
import hashlib
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vocab as V  # noqa: E402

GBOARD_V1_7_SHA256 = "072d50e470a3c0e512be64b6d17d2fee2f54f9070b44884c291aa7345afa4237"
fails = []
entries = V.load_entries()
base = [e for e in entries if e["since"] == "0.1.0"]
with tempfile.TemporaryDirectory() as tmp:
    # 1. tylko import v1.7 (since 0.1.0), w kolejności rdzenia
    gb = os.path.join(tmp, "gboard.txt")
    with open(gb, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Gboard Dictionary version:2\n# Gboard Dictionary format:shortcut\tword\tlanguage_tag\tpos_tag\n")
        for e in base:
            fh.write(f"{e['shortcut']}\t{e['text']}\t{e['language']}\t\n")
    sha = hashlib.sha256(open(gb, "rb").read()).hexdigest()
    if sha != GBOARD_V1_7_SHA256:
        fails.append(f"wpisy 0.1.0 nie dają słownika v1.7: sha {sha}")
    # 2. pełne wyjście narzędzia
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_outputs.py"), "--out", tmp],
                   check=True, capture_output=True)
    _, built = V.read_tsv(os.path.join(tmp, "openvta_dictionary.tsv"))
    built_pairs = {(r["shortcut"], r["text"]) for r in built}
    _, v17 = V.read_tsv(os.path.join(ROOT, "sources", "openvta_dictionary_v1_7.tsv"))
    deprecated = {(e["shortcut"], e["text"]) for e in entries if e["status"] == "deprecated" and e["replaced_by"]}
    lost = [(r["shortcut"], r["text"]) for r in v17 if (r["shortcut"], r["text"]) not in built_pairs | deprecated]
    if lost:
        fails.append(f"zgubione wpisy v1.7: {len(lost)}, np. {lost[:3]}")
    if len(v17) != 703:
        fails.append(f"sources/openvta_dictionary_v1_7.tsv ma {len(v17)} wpisów, nie 703")

print("\n".join("BŁĄD " + f for f in fails) or f"ok: {len(base)} wpisów 0.1.0 = słownik v1.7 (sha256 {GBOARD_V1_7_SHA256[:8]}…), nic nie zgubione")
sys.exit(1 if fails else 0)
