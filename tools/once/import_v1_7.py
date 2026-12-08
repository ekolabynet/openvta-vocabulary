#!/usr/bin/env python3
"""Jednorazowy import słownika OpenVTA v1.7 do układu repozytorium (wersja słownictwa 0.1.0).

Wejścia (zamrożone w sources/): openvta_dictionary_v1_7.tsv (703 wpisy, moduł WorkField v1.3),
grzyby_v1_1_wyciag.tsv; profil zał. 5 z mappings/. Wyjścia: vocabulary/entries.tsv, tags.tsv, taxa.tsv
(taksony bez kluczy GBIF — uzupełnia je tools/resolve_gbif.py).

Założenie importu: wszystkie 703 wpisy → tier core, status accepted (przeszły rundy odpowiedzi Piotra,
czaty 1–6). Pierwszy przegląd stopni należy do kuratora.
  python3 tools/once/import_v1_7.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import vocab as V  # noqa: E402

SRC = os.path.join(V.ROOT, "sources")

LABELS = {
    "x_prace_ziemne_pct": "prace ziemne w strefie korzeniowej", "x_nasyp_m": "nasyp, zasypanie podstawy",
    "x_nabiegi_uszk": "uszkodzenie nabiegów korzeniowych", "x_nabiegi_pct": "przerwanie nabiegów albo korzeni",
    "x_nabiegi_wydatne": "wydatne nabiegi korzeniowe", "x_nekroza_pct": "martwica kory",
    "x_ubytek_pow": "ubytek powierzchniowy", "x_rozklad_pct": "rozkład drewna (próchnienie)",
    "x_rozklad_podejrzenie": "podejrzenie ubytku wewnętrznego", "x_barani_rogi": "tkanka przyranna (barani róg)",
    "x_ubytek_rynnowy": "ubytek szczelinowy albo rynnowy", "x_pekniecie_pien": "pęknięcie pnia",
    "x_butelkowatosc": "zgrubienie butelkowate albo beczkowate", "x_dzieciol": "rozkucie przez dzięcioła",
    "x_rozwidlenie": "rozwidlenie (wada budowy)", "x_wyciek": "wyciek, wysięk", "x_grzyb": "owocniki grzybów",
    "x_susz_galeziowy": "posusz gałęziowy", "x_susz_konarowy": "posusz konarowy", "x_ciecia": "rany po cięciach",
    "x_pekniecie_galaz": "pęknięcie gałęzi", "x_pekniecie_konar": "pęknięcie konaru",
    "x_rozklad_korona": "ubytek wgłębny w koronie", "x_zagrozenie_zlamaniem": "zagrożenie złamaniem albo wywrotem",
    "x_ostaniec": "ostaniec, ogłowienie", "x_gniazdo": "gniazdo", "x_gniazdowate_rozgal": "gniazdowate rozgałęzienia",
    "x_budka": "budka lęgowa", "x_dziupla": "dziupla", "x_wiazanie": "wiązanie, odciąg",
    "x_cialo_obce": "wrośnięte ciało obce", "x_pochylenie": "pochylenie", "x_defoliacja": "korona luźna albo ażurowa",
    "x_jemiola": "jemioła", "x_martwe": "drzewo martwe", "x_wskazanie": "wskazanie, zalecenie",
    "x_zabieg_historia": "wcześniejsze zabiegi (podkrzesanie, redukcja)", "x_galaz_zawieszona": "gałąź zawieszona",
    "x_wywrot": "wywrot", "x_mlode": "młode drzewo",
}


def slug(latin):
    t = re.sub(r"\(syn\..*?\)", "", latin)
    t = t.replace("'", " ").replace("×", " x ")
    return re.sub(r"[^a-z0-9]+", "_", t.lower()).strip("_")


def main():
    prof = V.load_profile()
    tags = []
    for tag, d in prof["znaczniki"].items():
        if tag.startswith("_"):
            continue
        tags.append({"tag": tag, "zone": d["strefa"], "causal_role": d["rola"], "label_pl": LABELS[tag],
                     "zal5_rule": (prof["reguly"].get(tag) or {}).get("typ", ""), "status": "accepted", "definition_pl": ""})
    V.write_tsv(os.path.join(V.VOCAB, "tags.tsv"), V.TAG_COLUMNS, tags,
                comment="Pojęcia rdzenia = znaczniki profilu zał. 5 (konwerter 1.3). Etykiety robocze [R]; definicje do uzupełnienia.")

    _, fungi = V.read_tsv(os.path.join(SRC, "grzyby_v1_1_wyciag.tsv"))
    taxa, fungus_rx = {}, []
    for f in fungi:
        latin = f["lacina_zweryfikowana"].strip()
        tid = slug(latin)
        taxa.setdefault(tid, {"taxon_id": tid, "kind": "fungus", "name_latin": re.sub(r"\s*\(syn\..*?\)", "", latin),
                              "name_pl": f["gatunek_PL"], "name_source": f"grzyby v1.1 {f['id']}: {f['zrodlo_laciny']}",
                              "note": latin if "syn." in latin else ""})
        fungus_rx.append((re.compile(V.R.fold(f["regex_korpusu"])), tid))

    fixes = {k: v for k, v in prof["poprawki_nazw_lacinskich"].items() if not k.startswith("_")}
    _, rows = V.read_tsv(os.path.join(SRC, "openvta_dictionary_v1_7.tsv"))
    entries = []
    for i, r in enumerate(rows, 1):
        e = {"entry_id": f"e{i:04d}", "shortcut": r["shortcut"], "text": r["text"], "language": r["language"],
             "role": r["role"], "type": r["type"], "tier": "core", "status": "accepted",
             "source": r["source"], "since": "0.1.0", "replaced_by": "", "note": ""}
        if r["role"] == "takson":
            written = r["text"].strip()
            latin = fixes.get(written, written)   # poprawki nazw łacińskich z profilu 1.3 (czat 1, MoDrzew sl_gatunki)
            tid = slug(latin)
            t = taxa.setdefault(tid, {"taxon_id": tid, "kind": "tree", "name_latin": latin, "name_pl": "",
                                      "name_source": "słownik v1.6 (skrót gatunku)", "note": ""})
            if latin != written:
                e["note"] = f"pisownia w słowniku: {written}; takson wg poprawki profilu: {latin}"
                spell = f"pisownia w słowniku: {written}"
                if spell not in t["note"]:
                    t["note"] = (t["note"] + " | " if t["note"] else "") + spell
            e["taxon_id"] = tid
        else:
            e["engine_tags"] = V.engine_tags(r["text"])
            e["organ"] = V.organ_of(r["text"])
            low = V.R.fold(r["text"].lower())
            hit = next((tid for rx, tid in fungus_rx if rx.search(low)), "")
            e["taxon_id"] = hit
        entries.append(e)
    V.write_tsv(os.path.join(V.VOCAB, "entries.tsv"), V.ENTRY_COLUMNS, entries,
                comment="Wpisy słownika OpenVTA. Kolumny engine_tags i organ liczy silnik (tools/validate.py sprawdza zgodność).")
    tx = sorted(taxa.values(), key=lambda t: (t["kind"], t["name_latin"]))
    V.write_tsv(os.path.join(V.VOCAB, "taxa.tsv"), V.TAXON_COLUMNS, tx,
                comment="Taksony: drzewa ze skrótów słownika, grzyby z tabeli grzybów v1.1. Klucze GBIF: tools/resolve_gbif.py.")
    print(f"wpisy: {len(entries)}, pojęcia: {len(tags)}, taksony: {len(tx)} "
          f"(drzewa {sum(t['kind'] == 'tree' for t in tx)}, grzyby {sum(t['kind'] == 'fungus' for t in tx)}); "
          f"wpisy z grzybem: {sum(1 for e in entries if e.get('taxon_id') and e['role'] != 'takson')}, "
          f"ze znacznikiem: {sum(1 for e in entries if e.get('engine_tags'))}, z organem: {sum(1 for e in entries if e.get('organ'))}")


if __name__ == "__main__":
    main()
