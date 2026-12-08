#!/usr/bin/env python3
"""Zbiórka i decyzje na syntetycznym zwrocie, na kopii repozytorium (prawdziwe vocabulary/ nietknięte).

Zwrot: 5 opisów drzew, 6 skrótów z terenu (dwóch wykonawców), 1 zmieniona podpowiedź. Sprawdza klasy
kandydatów, licznik użyć, decyzje (rdzeń, propozycja, nakładka, odrzucenie), walidację po decyzjach
i to, że drugie zastosowanie decyzji nic nie dopisuje.
  python3 tests/test_harvest.py
"""
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
checks = []


def check(name, ok, info=""):
    checks.append((name, bool(ok), info))


def run(repo, *args):
    r = subprocess.run([PY, *args], cwd=repo, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as tmp:
    repo = os.path.join(tmp, "repo")
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", "harvest"))
    g = os.path.join(tmp, "dane.gpkg")
    con = sqlite3.connect(g)
    con.execute("create table trees (fid integer primary key, tree_uuid text, circ_130_cm text, description text)")
    for i, d in enumerate(["• kora z licznymi naroślami, (czyreń sosnowy)", "• ubytki powierzchniowe u podstawy",
                           "• kora z licznymi naroślami", "• korona górą luźna, przerzedzona", "Acer ginnala"]):
        con.execute("insert into trees (tree_uuid, circ_130_cm, description) values (?, '100', ?)", (f"u{i}", d))
    con.execute("create table openvta_dictionary (fid integer primary key, shortcut text, text text, language text, role text,"
                " type text, status text, source text, created_at text, operator_id text, dictionary_version text)")
    rows = [("czso", "(czyreń sosnowy)", "A"), ("cs2", "(czyreń sosnowy)", "A"),
            ("upup", "• ubytki powierzchniowe u podstawy", "A"), ("up40", "• ubytek powierzchniowy 40% obwodu", "B"),
            ("kzn", "• kora z licznymi naroślami", "A"), ("kzn", "• kora z licznymi naroślami", "B"), ("acg", "Acer ginnala", "B")]
    for s, t, op in rows:
        con.execute("insert into openvta_dictionary (shortcut, text, status, source, operator_id) values (?, ?, 'new', 'teren', ?)",
                    (s, t, op))
    con.execute("create table openvta_suggestions (fid integer primary key, tree_uuid text, rule text, suggestion text, level text,"
                " decision text, final_text text, source text, reason text, context_json text, engine_version text,"
                " dictionary_version text, created_at text, operator_id text)")
    con.execute("insert into openvta_suggestions (suggestion, decision, final_text, operator_id) values "
                "('• korona górą luźna', 'modified', '• korona górą luźna, przerzedzona', 'A')")
    con.commit()
    con.close()

    code, out = run(repo, "tools/harvest.py", g, "--out", "harvest/test")
    check("harvest działa", code == 0, out)
    sys.path.insert(0, os.path.join(repo, "tools"))
    import vocab as V  # noqa: E402
    _, c = V.read_tsv(os.path.join(repo, "harvest", "test", "candidates.tsv"))
    by = {x["text"] + "|" + x["shortcut"]: x for x in c}
    def cls(text, short):
        return by.get(text + "|" + short, {}).get("class")
    check("jest: czso", cls("(czyreń sosnowy)", "czso") == "jest", c)
    check("alias: cs2 → e0001", cls("(czyreń sosnowy)", "cs2") == "alias" and by["(czyreń sosnowy)|cs2"]["match_entry"] == "e0001")
    check("wariant: ubytki powierzchniowe u podstawy", cls("• ubytki powierzchniowe u podstawy", "upup") == "wariant",
          by.get("• ubytki powierzchniowe u podstawy|upup"))
    check("nowa_forma: 40% obwodu", cls("• ubytek powierzchniowy 40% obwodu", "up40") == "nowa_forma")
    check("opisowe: narośle, dwóch wykonawców razem", cls("• kora z licznymi naroślami", "kzn") == "opisowe"
          and by["• kora z licznymi naroślami|kzn"]["operators"] == "2")
    check("opisowe: licznik użyć 2", by["• kora z licznymi naroślami|kzn"]["uses"] == "2", by["• kora z licznymi naroślami|kzn"])
    check("takson: Acer ginnala", cls("Acer ginnala", "acg") == "takson")
    check("zmieniona podpowiedź bez skrótu", cls("• korona górą luźna, przerzedzona", "") in ("nowa_forma", "wariant"),
          by.get("• korona górą luźna, przerzedzona|"))
    md = open(os.path.join(repo, "harvest", "test", "candidates.md"), encoding="utf-8").read()
    check("candidates.md pełny", "## Opisowe" in md and "## Pytania do oceny znaczenia" in md and "e0001" in md, md[:600])

    dec = {"• kora z licznymi naroślami|kzn": ("accept_core", ""), "(czyreń sosnowy)|cs2": ("accept_local:zespol_a", ""),
           "• ubytek powierzchniowy 40% obwodu|up40": ("propose_core", ""), "Acer ginnala|acg": ("reject", ""),
           "• korona górą luźna, przerzedzona|": ("accept_core", "skrót: kglp")}
    for x in c:
        k = x["text"] + "|" + x["shortcut"]
        if k in dec:
            x["decision"], x["decision_note"] = dec[k]
    from harvest import CAND_COLUMNS  # noqa: E402
    V.write_tsv(os.path.join(repo, "harvest", "test", "candidates.tsv"), CAND_COLUMNS, c)
    n0 = len(V.read_tsv(os.path.join(repo, "vocabulary", "entries.tsv"))[1])
    code, out = run(repo, "tools/apply_decisions.py", "harvest/test/candidates.tsv", "--version", "0.2.0")
    check("decyzje zastosowane", code == 0 and out.count("dodany ") == 4, out)
    e = V.read_tsv(os.path.join(repo, "vocabulary", "entries.tsv"))[1]
    check("rdzeń +3 (2 accepted, 1 proposed)", len(e) == n0 + 3
          and sum(1 for x in e if x["since"] == "0.2.0" and x["status"] == "proposed") == 1, out)
    ov = os.path.join(repo, "overlays", "zespol_a", "entries.tsv")
    check("nakładka zespol_a z aliasem", os.path.exists(ov) and V.read_tsv(ov)[1][0]["tier"] == "local")
    code, out = run(repo, "tools/validate.py", "--overlay", "overlays/zespol_a/entries.tsv")
    check("walidacja po decyzjach", code == 0, out)
    code, out = run(repo, "tools/apply_decisions.py", "harvest/test/candidates.tsv", "--version", "0.2.0")
    check("drugie zastosowanie nic nie dopisuje", "dodany " not in out and "nic do zapisania" in out, out)
    code, out = run(repo, "tools/build_outputs.py", "--out", "dist", "--overlay", "overlays/zespol_a/entries.tsv")
    check("słownik z nakładką: 703 + 3 + 1", code == 0 and "707 wpisów" in out, out)
    code, out = run(repo, "tests/test_roundtrip.py")
    check("v1.7 nadal w całości", code == 0, out)

for n, ok, i in checks:
    print(("ok   " if ok else "BŁĄD ") + n + ("" if ok else f"  ← {str(i)[:700]}"))
print(f"kontrole: {len(checks)}, niespełnione: {sum(1 for c in checks if not c[1])}")
sys.exit(0 if all(c[1] for c in checks) else 1)
