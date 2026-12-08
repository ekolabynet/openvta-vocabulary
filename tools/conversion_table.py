#!/usr/bin/env python3
"""Tablica konwersji i systematyzacji słownika zespołu → OpenVTA (etap 1), redundancja i kandydaci (etap 2).

Zespół niczego nie zmienia: podaje swój słownik (plik Gboard albo TSV shortcut/text) i, jeśli ma, opisy drzew.
Dla każdego brzmienia tablica mówi, co OpenVTA z niego odczytuje:
  pojęcie (znaczniki x_*, parametry) → litera A–K i oś V/M (OpenVTAgram) → strefa i rola w łańcuchu (szkielet)
  → takson (GBIF) → odpowiednik w rdzeniu (ten sam wpis, to samo brzmienie, ta sama sygnatura).
Przypisanie jest mechaniczne (silnik konwertera 1.3, taksony z vocabulary/taxa.tsv); brzmienia bez pojęcia
zostają jako kandydaci do oceny (AI + kurator) — nic nie jest zgadywane.

Wynik w --out: konwersja.tsv (wiersz = brzmienie), kandydaci.tsv (format tools/apply_decisions.py),
systematyka.md (pokrycie, profil szkieletu, OpenVTAgram, redundancja, kandydaci).
  python3 tools/conversion_table.py --team <nazwa> --dict dictionary.txt [--corpus opisy.csv --column Opis] --out teams/<nazwa>
"""
import argparse
import csv
import os
import re
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vocab as V  # noqa: E402
from harvest import CAND_COLUMNS, LATIN  # noqa: E402

CONV_COLUMNS = ["row", "shortcut", "text", "template", "group", "engine_tags", "params", "letters", "vm_axis",
                "zones", "causal_roles", "organ", "taxon_id", "gbif_key", "gbif_name", "core_entry", "core_relation",
                "assigned_by", "uses", "redundancy"]
ROLE_ORDER = ["stressor_input", "structural_mediator", "endogenous_response", "vitality_state", "management", "status"]


def read_team_dict(path):
    rows = []
    with open(path, encoding="utf-8") as fh:
        first = fh.readline()
        fh.seek(0)
        if first.startswith("# Gboard") or "\t" in first and not first.lower().startswith("shortcut"):
            for line in fh:
                if line.startswith("#") or not line.strip():
                    continue
                p = line.rstrip("\n").split("\t")
                if len(p) >= 2:
                    rows.append({"shortcut": p[0], "text": p[1]})
        else:
            for r in csv.DictReader(fh, delimiter="\t"):
                rows.append({"shortcut": r.get("shortcut", ""), "text": r.get("text", "")})
    return rows


def template(text):
    t = re.sub(r"\d+(?:[.,]\d+)?", "§", text)
    t = re.sub(r"§(\s*[-–]\s*§)+", "§", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--team", required=True)
    ap.add_argument("--dict", required=True, help="słownik zespołu: Gboard (.txt) albo TSV z kolumnami shortcut, text")
    ap.add_argument("--corpus", help="opisy drzew zespołu (CSV)")
    ap.add_argument("--column", default="Opis")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()

    team = read_team_dict(a.dict)
    tags = {t["tag"]: t for t in V.load_tags()}
    taxa = V.load_taxa()
    by_latin = {V.norm(t["name_latin"]): t for t in taxa}
    taxa_by_id = {t["taxon_id"]: t for t in taxa}
    prof = V.load_profile()
    for wrong, good in prof["poprawki_nazw_lacinskich"].items():
        if not wrong.startswith("_") and V.norm(good) in by_latin:
            by_latin.setdefault(V.norm(wrong), by_latin[V.norm(good)])
    core = [e for e in V.load_entries() if e["status"] != "deprecated"]
    for e in V.load_entries():           # wpisy wycofane też rozpoznajemy (stara pisownia → takson)
        if e["status"] == "deprecated" and e["taxon_id"]:
            by_latin.setdefault(V.norm(e["text"]), next((t for t in taxa if t["taxon_id"] == e["taxon_id"]), None))
    core_pair = {(e["shortcut"], e["text"]): e for e in core}
    core_norm = {V.norm(e["text"]): e for e in core}
    core_sig = {}
    for e in core:
        if e["role"] != "takson":
            s = V.signature(e["text"])
            if s:
                core_sig.setdefault(s, e)

    descs, raw_descs = [], []
    if a.corpus:
        with open(a.corpus, encoding="utf-8-sig", newline="") as fh:
            raw_descs = [r.get(a.column) or "" for r in csv.DictReader(fh)]
        descs = [V.norm(x) for x in raw_descs]

    rows = []
    for i, d in enumerate(team, 1):
        text = d["text"]
        r = {c: "" for c in CONV_COLUMNS}
        r.update({"row": f"r{i:04d}", "shortcut": d["shortcut"], "text": text, "template": template(text)})
        hosts = V.features(text)
        tg = sorted({h["tag"] for h in hosts})
        r["engine_tags"] = "|".join(tg)
        r["params"] = "; ".join(f"{h['tag']}: " + ", ".join(f"{k}={v}" for k, v in sorted(h["params"].items())
                                                           if not k.endswith(("_tekst", "_po")))
                                for h in hosts if h["params"])
        r["letters"] = "".join(sorted({tags[t]["letter_v1"] for t in tg if t in tags and tags[t]["letter_v1"]}))
        r["vm_axis"] = "".join(sorted({tags[t]["vm_axis"] for t in tg if t in tags and tags[t]["vm_axis"]}))
        r["zones"] = "".join(sorted({tags[t]["zone"] for t in tg if t in tags}))
        r["causal_roles"] = "|".join(x for x in ROLE_ORDER if any(tags.get(t, {}).get("causal_role") == x for t in tg))
        r["organ"] = V.organ_of(text)
        ce = core_pair.get((d["shortcut"], text)) or core_norm.get(V.norm(text)) or \
            next((e for e in V.load_entries() if e["text"] == text and e["taxon_id"]), None)
        tx = taxa_by_id.get(ce["taxon_id"]) if ce and ce["taxon_id"] else None
        if tx is None and (LATIN.match(text.strip()) or V.norm(text) in by_latin):
            tx = by_latin.get(V.norm(text))
        if tx is None:
            low = V.R.fold(text.lower())
            for t in taxa:
                if t["kind"] == "fungus" and t["name_pl"] and V.R.fold(t["name_pl"]) in low:
                    tx = t
                    break
        if tx:
            r["taxon_id"], r["gbif_key"], r["gbif_name"] = tx["taxon_id"], tx["gbif_key"], tx["gbif_name"]
        if (d["shortcut"], text) in core_pair:
            r["core_entry"], r["core_relation"] = core_pair[(d["shortcut"], text)]["entry_id"], "ten sam wpis"
        elif V.norm(text) in core_norm:
            r["core_entry"], r["core_relation"] = core_norm[V.norm(text)]["entry_id"], "to samo brzmienie"
        elif tg and V.signature(text) in core_sig:
            r["core_entry"], r["core_relation"] = core_sig[V.signature(text)]["entry_id"], "ta sama sygnatura"
        r["assigned_by"] = "silnik" if tg else ("taksony" if tx else "")
        if tg:
            r["group"] = "pojęcie: " + "+".join(tg)
        elif tx:
            r["group"] = f"takson: {tx['kind']}"
        elif LATIN.match(text.strip()):
            r["group"] = "takson: nierozpoznany"
        else:
            r["group"] = "bez pojęcia: " + (r["organ"] or "organ nie podany")
        nt = V.norm(text)
        r["uses"] = str(sum(1 for x in descs if nt and nt in x)) if descs else ""
        rows.append(r)

    # redundancja wewnątrz słownika zespołu
    sig_groups, norm_groups, short_groups, gbif_groups = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        norm_groups[V.norm(r["text"])].append(r)
        short_groups[r["shortcut"]].append(r)
        if r["engine_tags"]:
            sig_groups[(V.signature(r["text"]), r["taxon_id"])].append(r)
        if r["taxon_id"] and r["group"].startswith("takson"):
            gbif_groups[r["taxon_id"]].append(r)
    notes = defaultdict(list)
    for g in norm_groups.values():
        if len({r["shortcut"] for r in g}) > 1:
            for r in g:
                notes[r["row"]].append("alias: " + "/".join(sorted({x["shortcut"] for x in g})))
    for g in short_groups.values():
        if len({V.norm(r["text"]) for r in g}) > 1:
            for r in g:
                notes[r["row"]].append(f"skrót {r['shortcut']} ma {len(g)} rozwinięcia")
    for g in sig_groups.values():
        if len({V.norm(r["text"]) for r in g}) > 1:
            for r in g:
                notes[r["row"]].append("silnik nie rozróżnia (ta sama sygnatura): " + " ‖ ".join(x["row"] for x in g if x is not r))
    for g in gbif_groups.values():
        if len({V.norm(r["text"]) for r in g}) > 1:
            for r in g:
                notes[r["row"]].append("ten sam takson, inny zapis: " + " ‖ ".join(f"„{x['text']}”" for x in g if x is not r))
    for r in rows:
        r["redundancy"] = "; ".join(notes.get(r["row"], []))

    os.makedirs(a.out, exist_ok=True)
    V.write_tsv(os.path.join(a.out, "konwersja.tsv"), CONV_COLUMNS, rows,
                comment=f"Tablica konwersji słownika zespołu „{a.team}” → OpenVTA (słownictwo {core_version()}). "
                        f"Źródło: {os.path.basename(a.dict)}. Litery bez krotności (reguły v1).")

    # kandydaci: brzmienia bez pojęcia i bez taksonu, bez odpowiednika w rdzeniu
    cands = []
    bullets = sum(1 for r in rows if r["text"].lstrip().startswith("•")) >= 0.2 * len(rows)
    for r in rows:
        if r["engine_tags"] or r["taxon_id"]:
            continue
        cands.append({"cand_id": "c" + r["row"][1:], "class": candidate_class(r, bullets),
                      "shortcut": r["shortcut"], "text": r["text"], "engine_tags": "", "organ": r["organ"],
                      "match_entry": r["core_entry"], "match_text": r["core_relation"], "uses": r["uses"],
                      "operators": "", "origin": f"słownik zespołu {a.team}", "shortcut_clash": "", "nearest": "",
                      "gbif": "", "decision": "", "decision_note": ""})
    V.write_tsv(os.path.join(a.out, "kandydaci.tsv"), CAND_COLUMNS, cands,
                comment=f"Brzmienia zespołu „{a.team}” bez pojęcia OpenVTA i bez taksonu — do oceny znaczenia.")
    corpus = corpus_pieces(raw_descs, rows, a.out) if raw_descs else None
    write_report(a, rows, cands, tags, descs, corpus)


PIECE_SPLIT = re.compile(r"[•;\n]|(?<!\d)[.,](?!\d)")   # jak vta_slownik_kalibracja 0.1


def corpus_pieces(raw_descs, rows, out):
    """Frazy opisów (kawałki między punktorami, średnikami, przecinkami i kropkami) a słownik zespołu i silnik.
    Kawałek jest pokryty, gdy jest brzmieniem ze słownika albo silnik znajduje w nim pojęcie."""
    team = {V.norm(r["text"]) for r in rows}
    for r in rows:                                   # wpisy z kilkoma frazami („• regularna, • gęsta”) — także po kawałku
        team |= {V.norm(x) for x in PIECE_SPLIT.split(r["text"]) if V.norm(x)}
    prefixes = sorted((t for t in team if len(t) >= 6), key=len, reverse=True)
    total = by_dict = by_engine = by_param = 0
    miss, example = Counter(), {}
    for d in raw_descs:
        for piece in PIECE_SPLIT.split(str(d)):
            n = V.norm(piece)
            if not n or n in ("brak uwag", "brak"):
                continue
            total += 1
            if n in team:
                by_dict += 1
            elif any(n.startswith(t + " ") or n.startswith(t) and n[len(t):len(t) + 1].isdigit() for t in prefixes):
                by_param += 1                        # brzmienie słownika z dopisanym parametrem („asymetryczna 2m S”)
            elif V.features(piece):
                by_engine += 1
            else:
                t = template(n)
                miss[t] += 1
                example.setdefault(t, piece.strip())
    rows_out = [{"template": t, "n": str(k), "share_of_uncovered": f"{k / max(1, sum(miss.values())):.4f}",
                 "example": example[t]} for t, k in miss.most_common()]
    V.write_tsv(os.path.join(out, "frazy_spoza_slownika.tsv"), ["template", "n", "share_of_uncovered", "example"], rows_out,
                comment="Frazy z opisów zespołu, których nie ma w słowniku i w których silnik nie znajduje pojęcia (liczby → §).")
    return {"total": total, "by_dict": by_dict, "by_param": by_param, "by_engine": by_engine, "miss": miss, "example": example}


ORGAN_WORDS = {V.norm(o) for o, _ in V.ORGANS} | {"pien", "pnie", "odziomek", "podstawa", "konary", "galezie"}


def candidate_class(r, bullets=True):
    """Systematyka brzmień bez pojęcia: organ (otwiera frazę), modyfikator (dopina, krótki), opisowe.
    Modyfikator rozpoznaje się po braku punktora — tylko w słowniku, który punktorów używa."""
    if r["group"] == "takson: nierozpoznany":
        return "takson"
    n = V.norm(r["text"])
    if n in ORGAN_WORDS:
        return "organ"
    if bullets and len(n.split()) <= 3 and not r["text"].lstrip().startswith("•"):
        return "modyfikator"
    return "opisowe"


def core_version():
    with open(os.path.join(V.ROOT, "CHANGELOG.md"), encoding="utf-8") as fh:
        m = re.search(r"^## (\d+\.\d+\.\d+)", fh.read(), re.M)
    return m.group(1) if m else "?"


def write_report(a, rows, cands, tags, descs, corpus=None):
    n = len(rows)
    phr = [r for r in rows if not r["group"].startswith("takson")]
    tax = [r for r in rows if r["group"].startswith("takson")]
    with_tag = [r for r in phr if r["engine_tags"]]
    pct = lambda k, m: f"{k} z {m} ({100 * k / m:.0f}%)" if m else "0"  # noqa: E731
    L = [f"# Tablica konwersji — zespół „{a.team}”", "",
         f"Słownik: `{os.path.basename(a.dict)}`, {n} brzmień; słownictwo OpenVTA {core_version()}"
         + (f"; opisów drzew: {len(descs)}" if descs else "; bez korpusu opisów (liczby użyć puste)") + ".", "",
         "Wszystkie przypisania poniżej są mechaniczne (silnik konwertera 1.3 i tabela taksonów). "
         "Brzmienia bez pojęcia to materiał do oceny, nie błąd.", "",
         "## 1. Pokrycie", "",
         "| | |", "|---|---|",
         f"| frazy z pojęciem OpenVTA | {pct(len(with_tag), len(phr))} |",
         f"| frazy z literą A–K (OpenVTAgram) | {pct(sum(1 for r in phr if r['letters']), len(phr))} |",
         f"| taksony rozpoznane (GBIF) | {pct(sum(1 for r in tax if r['gbif_key']), len(tax))} |",
         f"| odpowiednik w rdzeniu | {pct(sum(1 for r in rows if r['core_entry']), n)} |"]
    if corpus:
        c = corpus
        L += [f"| frazy w opisach: brzmienie ze słownika | {pct(c['by_dict'], c['total'])} |",
              f"| frazy w opisach: brzmienie ze słownika z dopisanym parametrem | {pct(c['by_param'], c['total'])} |",
              f"| frazy w opisach: pojęcie rozpoznane przez silnik (spoza słownika) | {pct(c['by_engine'], c['total'])} |",
              f"| frazy w opisach: bez słownika i bez pojęcia | {pct(c['total'] - c['by_dict'] - c['by_param'] - c['by_engine'], c['total'])} |"]
    L += [""]
    # profil szkieletu
    L += ["## 2. Profil szkieletu: strefa × rola w łańcuchu (liczba fraz)", "",
          "| strefa | " + " | ".join(ROLE_ORDER) + " |", "|---|" + "---|" * len(ROLE_ORDER)]
    for z, zl in V.ZONES.items():
        cnt = [sum(1 for r in with_tag if z in r["zones"] and ro in r["causal_roles"].split("|")) for ro in ROLE_ORDER]
        L.append(f"| {z} {zl} | " + " | ".join(str(c) if c else "·" for c in cnt) + " |")
    used = Counter(t for r in with_tag for t in r["engine_tags"].split("|"))
    unused = [t for t in tags if t not in used]
    L += ["", f"Pojęcia rdzenia nieużywane w tym słowniku: {len(unused)} z {len(tags)}"
          + (": " + ", ".join(unused) if unused else "") + ".", ""]
    # OpenVTAgram
    lc = Counter(ch for r in phr for ch in r["letters"])
    L += ["## 3. OpenVTAgram: frazy według litery i osi", "",
          "| litera | oś | frazy |", "|---|---|---|"]
    for ch in "BCDEFGHIJ":
        if lc[ch]:
            L.append(f"| {ch} | {V.LETTER_AXIS.get(ch) or '—'} | {lc[ch]} |")
    L += ["", f"Frazy z pojęciem, ale bez litery (kontekst, zabiegi, pojęcia bez reguły liter v1): "
          f"{sum(1 for r in with_tag if not r['letters'])}.", ""]
    # redundancja
    red = Counter()
    for r in rows:
        for x in filter(None, r["redundancy"].split("; ")):
            red[x.split(":")[0].split(" ma ")[0] if not x.startswith("skrót") else "skrót z kilkoma rozwinięciami"] += 1
    L += ["## 4. Redundancja (wiersze)", "", "| rodzaj | wiersze |", "|---|---|"]
    for k, v in red.most_common():
        L.append(f"| {k} | {v} |")
    syn = defaultdict(list)
    for r in rows:
        if r["redundancy"] and "silnik nie rozróżnia" in r["redundancy"]:
            syn[(V.signature(r["text"]), r["taxon_id"])].append(r)
    if syn:
        L += ["", f"Grupy, których silnik nie rozróżnia ({len(syn)}): albo synonimy (do scalenia), albo pojęcie rdzenia "
              "za szerokie (do rozdzielenia), albo zbyt szeroki wzorzec (fałszywe dopasowanie). Największe:", ""]
        for g in sorted(syn.values(), key=len, reverse=True)[:15]:
            L.append("- " + " ‖ ".join(f"`{x['shortcut']}` {x['text']}" for x in g))
    gb = defaultdict(list)
    for r in rows:
        if "ten sam takson, inny zapis" in r["redundancy"]:
            gb[r["taxon_id"]].append(r)
    if gb:
        L += ["", "Ten sam takson, różny zapis:", ""]
        for g in gb.values():
            L.append(f"- {g[0]['taxon_id']}: " + " ‖ ".join(f"`{x['shortcut']}` {x['text']}" for x in g))
    # kandydaci
    cls = Counter(c["class"] for c in cands)
    L += ["", f"## 5. Kandydaci do oceny ({len(cands)})", "",
          "Brzmienia, w których silnik nie znajduje pojęcia, w systematyce: **organ** (otwiera frazę, sam nie niesie "
          "znaczenia), **modyfikator** (krótkie dopięcie: kierunek, nasilenie, „na wysokości”), **opisowe** (właściwi "
          "kandydaci: objaw, kontekst stanowiska, konkurencja, zabieg), **takson** (nierozpoznany).", "",
          "| klasa | brzmienia |", "|---|---|"]
    for k, v in cls.most_common():
        L.append(f"| {k} | {v} |")
    desc_c = [c for c in cands if c["class"] == "opisowe"]
    top = sorted(desc_c, key=lambda c: -int(c["uses"] or 0))[:40] if descs else desc_c[:40]
    L += ["", "Opisowe — pierwsze " + str(len(top)) + (" według liczby użyć:" if descs else " (bez korpusu — kolejność słownika):"), ""]
    for c in top:
        L.append(f"- `{c['shortcut']}` {c['text']}" + (f" — {c['uses']} użyć" if descs else ""))
    if corpus:
        m = corpus["miss"]
        tot = sum(m.values())
        cum, k = 0, 0
        for _, v in m.most_common():
            cum += v
            k += 1
            if cum >= 0.5 * tot:
                break
        L += ["", f"## 5a. Frazy z opisów spoza słownika ({len(m)} szablonów, {tot} wystąpień)", "",
              f"Pisane ręcznie albo ze słownika innej wersji. Połowę wystąpień daje {k} najczęstszych szablonów "
              f"(pełna lista: `frazy_spoza_slownika.tsv`).", "", "| n | szablon | przykład |", "|---|---|---|"]
        for t, v in m.most_common(30):
            L.append(f"| {v} | {t} | {corpus['example'][t]} |")
    L += ["", "## 6. Pytania do oceny (AI + kurator)", "",
          "Dla każdego kandydata: kontekst (faza, zagospodarowanie, teren) czy objaw? Jeśli objaw — które pojęcie rdzenia "
          "(węższe, szersze, pokrewne), a jeśli żadne — strefa, rola w łańcuchu, sprawca, litera A–K. Decyzja w "
          "`kandydaci.tsv` (kolumny decision, decision_note), zapis: `tools/apply_decisions.py`."]
    with open(os.path.join(a.out, "systematyka.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")
    print(f"brzmienia: {n}; frazy z pojęciem: {len(with_tag)}/{len(phr)}; taksony z GBIF: "
          f"{sum(1 for r in tax if r['gbif_key'])}/{len(tax)}; kandydaci: {len(cands)}; zapisano {a.out}/")


if __name__ == "__main__":
    main()
