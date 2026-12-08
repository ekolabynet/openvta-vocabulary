#!/usr/bin/env python3
"""WYCIĄG do testu zgodności silnika JS: funkcje 1:1 z openvta_rdzen 1.3 (konwerter, projekt
openvta/konwerter_v1_3/openvta_rdzen.py) — tylko część tekstowa (normalizacja, frazy, cechy,
obwody). Odczyt/zapis GPKG, XLSX i CSV pominięte. Nie zastępuje pliku z repozytorium."""
import re
import unicodedata

FOLD = str.maketrans("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", "acelnoszzACELNOSZZ")


def fold(s):
    """Usunięcie polskich znaków z zachowaniem długości (pozycje dopasowań się nie zmieniają)."""
    return s.translate(FOLD)


def fold_profile_regexes(prof):
    """Wzorce profilu w wersji bez polskich znaków (dopasowanie na tekście bez ogonków)."""
    for d in prof["znaczniki"].values():
        if isinstance(d, dict):
            d["synonimy"] = [fold(x) for x in d["synonimy"]]
    prof["modyfikatory"]["prefiksy"] = [fold(x) for x in prof["modyfikatory"]["prefiksy"]]

    def walk(o):
        if isinstance(o, str):
            return fold(o)
        if isinstance(o, dict):
            return {k: walk(v) for k, v in o.items()}
        return o
    prof["parametry"] = walk(prof["parametry"])
    for r in prof["reguly"].values():
        if isinstance(r, dict) and "warunek" in r:
            r["warunek"] = fold(r["warunek"])
    for g in prof["grzyby"]["grupy_grzybow"].values():
        g["wzor"] = fold(g["wzor"])
    prof["podpowiedzi"]["wynik_ogledzin"] = [[fold(a), b] for a, b in prof["podpowiedzi"]["wynik_ogledzin"]]
    return prof


ABBR = ["ok", "ca", "poj", "np", "tj", "ew", "wys", "obw", "szt", "ok", "pn", "pd", "wsch", "zach", "m", "cm", "gł", "śr"]


def split_bullets(s):
    s = re.sub(r"•(\s*•)+", "•", s)
    out, depth = [], 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch != "•":
            out.append(ch)
            continue
        prev = "".join(out).rstrip(" \t ")
        out.append(";" if depth == 0 and (not prev or prev[-1] in ",;:.\n") else " ")
    return "".join(out)


def norm_text(s, expand=None):
    s = unicodedata.normalize("NFKC", str(s or ""))
    s = split_bullets(s).replace("–", "-").replace("—", "-").replace("\u00a0", " ")  # w oryginale znak niełamliwej spacji (odczyt projektu nie rozróżnia)
    s = re.sub(r"(?<=\d),(?=\d)", ".", s)
    s = s.lower()
    if expand:
        for sc, full in expand.items():
            s = re.sub(r"(?<![\w])" + re.escape(sc) + r"(?![\w])", full.lower(), s)
    return re.sub(r"[ \t]+", " ", s).strip()


def split_fragments(s):
    for a in ABBR:
        s = re.sub(r"(?<![\w])" + re.escape(a) + r"\.", a + "\x00", s)
    parts = re.split(r"[;\n]+|(?<!\d)\.(?=\s|$)", s)
    return [p.replace("\x00", ".").strip(" ,.-:") for p in parts if p and p.strip(" ,.-:")]


def num(x):
    try:
        return float(str(x).replace(",", "."))
    except (TypeError, ValueError):
        return None


def parse_circ(raw):
    if raw is None:
        return [], False, "brak"
    s = str(raw).strip()
    if not s or s.lower() in ("nan", "none", "-"):
        return [], False, "brak"
    if re.search(r"m2|m²", s):
        return [], False, "pole krzewu (m²) — to nie obwód"
    cens = bool(re.search(r"[<>]", s))
    if re.fullmatch(r"[<>]?\s*\d+,\d", s):
        return [float(re.sub(r"[<>\s]", "", s).replace(",", "."))], cens, ""
    vals = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", s)]
    return vals, cens, ("" if vals else "nieczytelny")


class Lexicon:
    def __init__(self, prof):
        self.tags = []
        for tag, d in prof["znaczniki"].items():
            if tag.startswith("_"):
                continue
            for syn in d["synonimy"]:
                self.tags.append((tag, re.compile(syn)))
        self.meta = {t: d for t, d in prof["znaczniki"].items() if not t.startswith("_")}
        m = prof["modyfikatory"]
        self.prefixes = [re.compile(p) for p in m["prefiksy"]]
        self.absorb = m["pochlaniane_zawsze"]
        P = prof["parametry"]
        self.P = P
        self.rx = {k: re.compile(v) for k, v in P.items() if isinstance(v, str)}

    def match_fragment(self, frag):
        hits = []
        for tag, rx in self.tags:
            for m in rx.finditer(frag):
                if m.end() > m.start():
                    hits.append((m.start(), m.end(), tag))
        hits.sort(key=lambda h: (-(h[1] - h[0]), h[0]))
        used = [False] * len(frag)
        kept = []
        for a, b, tag in hits:
            if any(used[a:b]):
                continue
            for i in range(a, b):
                used[i] = True
            kept.append((a, b, tag))
        kept.sort()
        return kept

    def features(self, frag):
        kept = self.match_fragment(frag)
        negated = bool(self.rx["zaprzeczenie_frazy"].search(frag))
        hosts = []
        for a, b, tag in kept:
            before = frag[:a]
            host = hosts[-1] if hosts else None
            is_mod = False
            if host is not None:
                tail = before[-30:]
                if any(p.search(tail) for p in self.prefixes):
                    is_mod = True
                if tag in self.absorb.get(host["tag"], []):
                    is_mod = True
            if is_mod:
                host["mods"].append(tag)
                continue
            hosts.append({"tag": tag, "start": a, "match": frag[a:b], "mods": [], "negated": negated})
        for i, h in enumerate(hosts):
            prev_end = hosts[i - 1]["start"] + len(hosts[i - 1]["match"]) if i else 0
            h["lead_start"] = max(prev_end, frag.rfind(",", 0, h["start"]) + 1)
        for i, h in enumerate(hosts):
            end = hosts[i + 1]["lead_start"] if i + 1 < len(hosts) else len(frag)
            end = max(end, h["start"] + len(h["match"]))
            h["segment"] = frag[h["start"]:end].strip(" ,")
            h["lead"] = frag[h["lead_start"]:h["start"]]
            h["params"] = self.params(h["lead"] + h["segment"], frag)
        return hosts

    def params(self, seg, frag):
        P, rx = self.P, self.rx
        out = {}
        m = rx["procent"].search(seg)
        if m:
            lo, hi = num(m.group(1)), num(m.group(2)) if m.group(2) else None
            out["pct"] = hi if hi is not None else lo
            out["pct_tekst"] = m.group(0).strip()
            out["pct_po"] = seg[m.end():m.end() + 30]
        m = rx["metry_zakres"].search(seg) if "metry_zakres" in rx else None
        if m:
            out["m"] = f"{fmt(num(m.group(1)))}–{fmt(num(m.group(2)))} m"
        else:
            m = rx["metry"].search(seg)
            if m:
                out["m"] = m.group(0).strip()
        m = rx["cm"].search(seg)
        if m:
            out["cm"] = num(m.group(1))
        m = rx["kat"].search(seg)
        if m:
            out["kat"] = num(m.group(1))
        m = re.search(P["kierunek"], seg.upper())
        if m and ("kat" in out or re.search(r"pochyl|odchyl|stron", seg)):
            out["kier"] = m.group(1)
        for k, pat in P["strony"].items():
            if re.search(pat, seg):
                out["strony"] = int(k)
        if re.search(P["plytkie"], seg):
            out["plytkie"] = True
        if re.search(P["aktywny_rozklad_nie"], seg):
            out["aktywny_rozklad"] = False
        elif re.search(P["aktywny_rozklad_tak"], seg):
            out["aktywny_rozklad"] = True
        for k, pat in P["metoda"].items():
            if re.search(pat, seg):
                out["metoda"] = k
                break
        for k in ("niezarastajace", "zarastajace"):
            if re.search(P["zarastanie"][k], seg):
                out["zarastanie"] = k
                break
        if re.search(P["rozklad_w_ranie"], seg):
            out["rozklad_w_ranie"] = True
        for k, pat in P["przyczyna_ubytku"].items():
            if re.search(pat, seg):
                out["przyczyna"] = k
                break
        if re.search(P["strefa_korzenie"], seg):
            out["strefa"] = 0
        elif re.search(P["strefa_korona"], seg):
            out["strefa"] = 2
        if re.search(P["liczne"], seg):
            out["liczne"] = True
        if re.search(r"barani\w* rog\w*|tkank\w* przyrann\w*", seg):
            out["barani_rogi"] = True
        return out


def parse_description(text, lex, expand=None):
    s = norm_text(text, expand)
    frags = split_fragments(s) if s else []
    out = []
    for f in frags:
        hosts = lex.features(fold(f))
        for h in hosts:
            a = h["lead_start"]
            h["raw"] = f[a:h["start"] + len(h["segment"])].strip(" ,")
        out.append({"fraza": f, "cechy": hosts})
    matched = sum(1 for x in out if x["cechy"])
    return out, (matched / len(out) if out else None), s


def fmt(v):
    if v is None:
        return ""
    return str(int(v)) if float(v).is_integer() else str(v).replace(".", ",")
