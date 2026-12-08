"""Wspólne funkcje narzędzi słownictwa OpenVTA: odczyt i zapis tabel, sygnatura znaczeniowa wpisu.

Sygnatura = to, co z tekstu wpisu wyczytuje silnik konwertera 1.3 (engine/openvta_rdzen.py + profil):
znaczniki x_*, ich modyfikatory, zaprzeczenie i parametry (strony, %, metry…). Dwa brzmienia o tej samej
sygnaturze znaczą dla konwertera to samo — to mechaniczny test synonimii, zanim oceni człowiek albo AI.
"""
import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))
import openvta_rdzen as R  # noqa: E402

VOCAB = os.path.join(ROOT, "vocabulary")
PROFILE = os.path.join(ROOT, "mappings", "profil_warszawa_688_v1_3.json")

ENTRY_COLUMNS = ["entry_id", "shortcut", "text", "language", "role", "type", "tier", "status",
                 "engine_tags", "organ", "taxon_id", "core_link", "contexts", "replaced_by", "source", "since", "note"]
TAG_COLUMNS = ["tag", "zone", "causal_role", "letter_v1", "vm_axis", "label_pl", "zal5_rule", "status", "definition_pl"]
CONTEXT_COLUMNS = ["context_id", "label_pl", "phase", "origin", "management", "landform",
                   "processes_bio", "processes_anthro", "tier", "status", "note"]
LINK_RELATIONS = ("exact", "narrower", "broader", "related")
# Litera A–K → oś OpenVTAgramu: V = E + F + 2G + J, M = H + I + D (OpenVTAgram_V_M_etap5_v0)
LETTER_AXIS = {"E": "V", "F": "V", "G": "V", "J": "V", "H": "M", "I": "M", "D": "M", "B": "", "C": "", "A": "", "K": ""}
TAXON_COLUMNS = ["taxon_id", "kind", "name_latin", "name_pl", "gbif_key", "gbif_name", "gbif_rank",
                 "gbif_status", "gbif_accepted", "gbif_match", "gbif_confidence", "name_source", "note"]

TIERS = ("core", "local", "private")
STATUSES = ("proposed", "accepted", "deprecated")
ROLES = ("otwiera", "dopina", "kilka_fraz", "takson")
ZONES = {"S": "korzenie i stanowisko", "P": "pień", "K": "korona", "B": "całe drzewo — biotyczne",
         "W": "całe drzewo — ocena"}
CAUSAL_ROLES = ("stressor_input", "structural_mediator", "endogenous_response", "vitality_state",
                "management", "status")

# Organ, od którego zaczyna się fraza (reguła punktora: „• <organ> …”). Kolejność: dłuższe najpierw.
ORGANS = [
    ("strefa korzeniowa", r"strefa korzeniow"), ("korzenie", r"korzen|nabieg"),
    ("odziomek", r"odziom"), ("podstawa", r"podstaw|nasad"), ("pień", r"\bpie[nń]\b|\bpni[ae]\b|\bpniu\b|\bpniem\b"),
    ("przewodnik", r"przewodnik"), ("rozwidlenie", r"rozwidl|widlast"), ("konar", r"konar"),
    ("gałąź", r"gał[ąę]z|gałęz|galez"), ("korona", r"koron"),
]


def read_tsv(path):
    with open(path, encoding="utf-8", newline="") as f:
        rows = [r for r in csv.reader(f, delimiter="\t")]
    rows = [r for r in rows if r and not r[0].startswith("#")]
    head = rows[0]
    return head, [dict(zip(head, r + [""] * (len(head) - len(r)))) for r in rows[1:]]


def write_tsv(path, columns, rows, comment=None):
    with open(path, "w", encoding="utf-8", newline="") as f:
        if comment:
            for line in comment.splitlines():
                f.write("# " + line + "\n")
        w = csv.writer(f, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writerow(columns)
        for r in rows:
            w.writerow([str(r.get(c, "") if r.get(c) is not None else "") for c in columns])


def load_profile():
    with open(PROFILE, encoding="utf-8") as f:
        return json.load(f)


_LEX = None


def lexicon():
    global _LEX
    if _LEX is None:
        _LEX = R.Lexicon(R.fold_profile_regexes(load_profile()))
    return _LEX


def features(text):
    out, _, _ = R.parse_description(text, lexicon())
    return [h for frag in out for h in frag["cechy"]]


def signature(text):
    """Krotka porównywalna: (znacznik, zaprzeczenie, modyfikatory, parametry bez fragmentów tekstu)."""
    sig = []
    for h in features(text):
        params = tuple(sorted((k, str(v)) for k, v in h["params"].items() if not k.endswith(("_tekst", "_po"))))
        sig.append((h["tag"], h["negated"], tuple(sorted(h["mods"])), params))
    return tuple(sorted(sig))


def engine_tags(text):
    return "|".join(sorted({h["tag"] for h in features(text)} | {m for h in features(text) for m in h["mods"]}))


def organ_of(text):
    t = R.fold(text.lower())
    t = re.sub(r"^[\s•\-–]+", "", t)
    head = " ".join(t.split()[:3])
    for name, rx in ORGANS:
        if re.search(R.fold(rx), head):
            return name
    return ""


def norm(text):
    """Porównanie brzmień: bez punktora, wielkości liter, polskich znaków i końcowej interpunkcji."""
    t = R.fold(text.lower()).replace(" ", " ")
    t = re.sub(r"^[\s•\-–]+", "", t)
    t = re.sub(r"[\s,.;:]+$", "", t)
    return re.sub(r"\s+", " ", t)


def load_entries():
    return read_tsv(os.path.join(VOCAB, "entries.tsv"))[1]


def load_tags():
    return read_tsv(os.path.join(VOCAB, "tags.tsv"))[1]


def load_taxa():
    return read_tsv(os.path.join(VOCAB, "taxa.tsv"))[1]


def load_contexts(extra=()):
    rows = read_tsv(os.path.join(VOCAB, "contexts.tsv"))[1]
    for p in extra:
        if os.path.exists(p):
            rows += read_tsv(p)[1]
    return rows


ENTRIES_COMMENT = "Wpisy słownika OpenVTA. Kolumny engine_tags i organ liczy silnik (tools/validate.py sprawdza zgodność)."


def parse_links(value):
    """„narrower:x_rozklad_pct|exact:e0123” → [(relacja, cel)]."""
    out = []
    for part in filter(None, (value or "").split("|")):
        rel, _, target = part.partition(":")
        out.append((rel, target))
    return out
