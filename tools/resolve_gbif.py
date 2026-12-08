#!/usr/bin/env python3
"""Uzupełnia vocabulary/taxa.tsv kluczami GBIF Backbone (API species/match).

Zapisuje to, co zwrócił GBIF: klucz, nazwę, rangę, status, klucz nazwy przyjętej (dla synonimów),
typ dopasowania i pewność. Niczego nie zgaduje: przy braku dokładnego dopasowania pola zostają puste,
a typ dopasowania mówi dlaczego. Kultywar ('Purpureum') dopasowuje się na poziomie gatunku (uwaga w note).
Gdy źródło łaciny podaje adres gbif.org/species/<klucz>, wynik jest z nim porównany.

  python3 tools/resolve_gbif.py            # tylko taksony bez klucza
  python3 tools/resolve_gbif.py --all      # wszystkie od nowa
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402

API = "https://api.gbif.org/v1/species/match"
KINGDOM = {"tree": "Plantae", "fungus": "Fungi"}


def match(name, kingdom):
    q = urllib.parse.urlencode({"name": name, "kingdom": kingdom, "strict": "true"})
    with urllib.request.urlopen(f"{API}?{q}", timeout=30) as r:
        return json.load(r)


def query_name(latin):
    """Nazwa do dopasowania: bez kultywaru w cudzysłowie, bez „spp.”."""
    n = re.sub(r"\s*×?\s*'[^']*'", "", latin).strip()
    n = re.sub(r"\s+spp?\.$", "", n)
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true")
    a = ap.parse_args()
    path = os.path.join(V.VOCAB, "taxa.tsv")
    taxa = V.load_taxa()
    done = mism = 0
    for t in taxa:
        if t["gbif_key"] and not a.all:
            continue
        q = query_name(t["name_latin"])
        m = match(q, KINGDOM.get(t["kind"], ""))
        time.sleep(0.1)
        hyb = re.match(r"^([A-Z][a-z]+)\s*×?\s*'([A-Za-z]+)'$", t["name_latin"])
        if hyb and m.get("rank") == "GENUS":
            # kultywar zapisany jak mieszaniec: Tilia 'Euchlora' → Tilia × euchlora (tylko gdy GBIF zna gatunek)
            q2 = f"{hyb.group(1)} × {hyb.group(2).lower()}"
            m2 = match(q2, KINGDOM.get(t["kind"], ""))
            time.sleep(0.1)
            if m2.get("matchType") == "EXACT" and m2.get("rank") != "GENUS":
                q, m = q2, m2
        exact = m.get("matchType") == "EXACT"
        t["gbif_match"] = m.get("matchType", "")
        t["gbif_confidence"] = str(m.get("confidence", ""))
        if exact:
            t["gbif_key"] = str(m["usageKey"])
            t["gbif_name"] = m.get("scientificName", "")
            t["gbif_rank"] = m.get("rank", "")
            t["gbif_status"] = m.get("status", "")
            t["gbif_accepted"] = str(m.get("acceptedUsageKey", "")) if m.get("status") == "SYNONYM" else ""
        else:
            for k in ("gbif_key", "gbif_name", "gbif_rank", "gbif_status", "gbif_accepted"):
                t[k] = ""
        notes = [x for x in t["note"].split(" | ") if x and not x.startswith(("dopasowano jako", "GBIF w źródle"))]
        if q != t["name_latin"]:
            notes.append(f"dopasowano jako „{q}”")
        src = re.search(r"gbif\.org/species/(\d+)", t["name_source"])
        if src and t["gbif_key"] and src.group(1) not in (t["gbif_key"], t["gbif_accepted"]):
            notes.append(f"GBIF w źródle łaciny: {src.group(1)} ≠ {t['gbif_key']} — sprawdzić")
            mism += 1
        t["note"] = " | ".join(notes)
        done += 1
    V.write_tsv(path, V.TAXON_COLUMNS, taxa,
                comment="Taksony: drzewa ze skrótów słownika, grzyby z tabeli grzybów v1.1. Klucze GBIF: tools/resolve_gbif.py.")
    print(f"sprawdzone: {done}; dokładne: {sum(1 for t in taxa if t['gbif_match'] == 'EXACT')}/{len(taxa)}; "
          f"synonimy w GBIF: {sum(1 for t in taxa if t['gbif_accepted'])}; niezgodne ze źródłem: {mism}")
    for t in taxa:
        if t["gbif_match"] != "EXACT":
            print(f"  bez klucza: {t['name_latin']} ({t['gbif_match'] or 'brak odpowiedzi'})")


if __name__ == "__main__":
    main()
