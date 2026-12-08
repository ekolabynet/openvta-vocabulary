#!/usr/bin/env python3
"""Tablica konwersji na słowniku v1.7 (sources/): liczby z uruchomienia 0.2.0 jako regresja.
  python3 tests/test_conversion.py
"""
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import vocab as V  # noqa: E402

fails = []
with tempfile.TemporaryDirectory() as tmp:
    d = os.path.join(tmp, "dict.tsv")
    with open(d, "w", encoding="utf-8") as fh:
        fh.write("shortcut\ttext\n")
        for r in V.read_tsv(os.path.join(ROOT, "sources", "openvta_dictionary_v1_7.tsv"))[1]:
            fh.write(f"{r['shortcut']}\t{r['text']}\n")
    out = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "conversion_table.py"), "--team", "test",
                          "--dict", d, "--out", tmp], capture_output=True, text=True)
    if out.returncode:
        fails.append(out.stderr[-800:])
    else:
        rows = V.read_tsv(os.path.join(tmp, "konwersja.tsv"))[1]
        tax = [r for r in rows if r["group"].startswith("takson")]
        if len(rows) != 703:
            fails.append(f"wierszy {len(rows)} ≠ 703")
        if sum(1 for r in rows if r["engine_tags"]) != 255:
            fails.append("fraz z pojęciem ≠ 255")
        if not tax or any(not r["gbif_key"] for r in tax):
            fails.append("takson bez klucza GBIF: " + ", ".join(r["text"] for r in tax if not r["gbif_key"]))
        lae = next(r for r in rows if r["shortcut"] == "lae")
        if lae["taxon_id"] != "larix_decidua" or "ten sam takson" not in lae["redundancy"]:
            fails.append(f"stara pisownia nie trafia do taksonu: {lae}")
        if not os.path.exists(os.path.join(tmp, "systematyka.md")):
            fails.append("brak systematyka.md")
print("\n".join("BŁĄD " + f for f in fails) or "ok: 703 brzmienia, 255 z pojęciem, wszystkie taksony z GBIF, stara pisownia → takson")
sys.exit(1 if fails else 0)
