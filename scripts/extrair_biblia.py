#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extrai trechos da Bíblia do PDF local e gera data/versiculos-do-dia.json.

Fonte: ~/Downloads/Biblia.pdf (Almeida Revista e Corrigida, edição 2015),
convertido com `pdftohtml -xml` (poppler, já instalado no sistema).

Por que pdftohtml e não pdftotext?
  O XML separa os elementos por fonte/tamanho:
  - texto principal dos versículos: tamanho >= 16
  - notas de rodapé:               tamanho 12
  - marcadores de nota (a, b, c):  tamanho 9
  - cabeçalho corrido/página:      tamanho 15
  Filtrando por tamanho, saem notas e marcadores na fonte, sem heurística
  frágil sobre o texto. Os resumos de capítulo são as únicas linhas 100%
  em itálico, o que os distingue do versículo 1.

Dependências: apenas a biblioteca padrão do Python 3 e o binário
`pdftohtml` (poppler). Nada é instalado automaticamente por este script;
se o pdftohtml não existir, ele apenas avisa e sai.

Uso:
    python3 scripts/extrair_biblia.py [--pdf CAMINHO] [--out CAMINHO]
                                     [--ingles ARQUIVO_USFX]

Com --ingles, cada versículo do pool ganha o campo "textoEn" a partir de um
arquivo USFX da World English Bible (domínio público). Se algum versículo
do pool não tiver correspondente no arquivo, o script para com erro antes
de gravar qualquer coisa.
"""

import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

# --------------------------------------------------------------------------
# Constantes da edição
# --------------------------------------------------------------------------

CANON = [
    "Gênesis", "Êxodo", "Levítico", "Números", "Deuteronômio", "Josué",
    "Juízes", "Rute", "1 Samuel", "2 Samuel", "1 Reis", "2 Reis",
    "1 Crônicas", "2 Crônicas", "Esdras", "Neemias", "Ester", "Jó",
    "Salmos", "Provérbios", "Eclesiastes", "Cantares de Salomão", "Isaías",
    "Jeremias", "Lamentações", "Ezequiel", "Daniel", "Oseias", "Joel",
    "Amós", "Obadias", "Jonas", "Miqueias", "Naum", "Habacuque", "Sofonias",
    "Ageu", "Zacarias", "Malaquias", "Mateus", "Marcos", "Lucas", "João",
    "Atos dos Apóstolos", "Romanos", "1 Coríntios", "2 Coríntios", "Gálatas",
    "Efésios", "Filipenses", "Colossenses", "1 Tessalonicenses",
    "2 Tessalonicenses", "1 Timóteo", "2 Timóteo", "Tito", "Filemom",
    "Hebreus", "Tiago", "1 Pedro", "2 Pedro", "1 João", "2 João", "3 João",
    "Judas", "Apocalipse",
]

TITLE_VARIANTS = {
    "CANTAR DE SALOMÃO": "Cantares de Salomão",
    "O CANTAR DE SALOMÃO": "Cantares de Salomão",
    "ATOS": "Atos dos Apóstolos",
    "REVELAÇÃO": "Apocalipse",
    "OS PROVÉRBIOS": "Provérbios",
}

IGNORE_TITLES = {
    "O VELHO TESTAMENTO", "VELHO TESTAMENTO",
    "O NOVO TESTAMENTO", "NOVO TESTAMENTO",
    "BÍBLIA SAGRADA", "A BÍBLIA SAGRADA",
}

CATEGORY = {}
for _b in ["Mateus", "Marcos", "Lucas", "João"]:
    CATEGORY[_b] = "Evangelho"
CATEGORY["Salmos"] = "Salmo"
CATEGORY["Provérbios"] = "Provérbio"
CATEGORY["Atos dos Apóstolos"] = "Atos dos Apóstolos"
CATEGORY["Apocalipse"] = "Apocalipse"
for _b in ["Romanos", "1 Coríntios", "2 Coríntios", "Gálatas", "Efésios",
           "Filipenses", "Colossenses", "1 Tessalonicenses",
           "2 Tessalonicenses", "1 Timóteo", "2 Timóteo", "Tito", "Filemom",
           "Hebreus", "Tiago", "1 Pedro", "2 Pedro", "1 João", "2 João",
           "3 João", "Judas"]:
    CATEGORY[_b] = "Epístola"
for _b in CANON:
    CATEGORY.setdefault(_b, "Velho Testamento")

LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl",
             "ﬅ": "st", "ﬆ": "st"}

SEED = 20261206  # embaralhamento fixo e reproduzível do pool diário

# Códigos de livro do USFX (World English Bible) -> nome canônico em português
USFX_BOOK_CODES = {
    "GEN": "Gênesis", "EXO": "Êxodo", "LEV": "Levítico", "NUM": "Números",
    "DEU": "Deuteronômio", "JOS": "Josué", "JDG": "Juízes", "RUT": "Rute",
    "1SA": "1 Samuel", "2SA": "2 Samuel", "1KI": "1 Reis", "2KI": "2 Reis",
    "1CH": "1 Crônicas", "2CH": "2 Crônicas", "EZR": "Esdras",
    "NEH": "Neemias", "EST": "Ester", "JOB": "Jó", "PSA": "Salmos",
    "PRO": "Provérbios", "ECC": "Eclesiastes", "SNG": "Cantares de Salomão",
    "ISA": "Isaías", "JER": "Jeremias", "LAM": "Lamentações",
    "EZK": "Ezequiel", "DAN": "Daniel", "HOS": "Oseias", "JOL": "Joel",
    "AMO": "Amós", "OBA": "Obadias", "JON": "Jonas", "MIC": "Miqueias",
    "NAM": "Naum", "HAB": "Habacuque", "ZEP": "Sofonias", "HAG": "Ageu",
    "ZEC": "Zacarias", "MAL": "Malaquias", "MAT": "Mateus", "MRK": "Marcos",
    "LUK": "Lucas", "JHN": "João", "ACT": "Atos dos Apóstolos",
    "ROM": "Romanos", "1CO": "1 Coríntios", "2CO": "2 Coríntios",
    "GAL": "Gálatas", "EPH": "Efésios", "PHP": "Filipenses",
    "COL": "Colossenses", "1TH": "1 Tessalonicenses",
    "2TH": "2 Tessalonicenses", "1TI": "1 Timóteo", "2TI": "2 Timóteo",
    "TIT": "Tito", "PHM": "Filemom", "HEB": "Hebreus", "JAS": "Tiago",
    "1PE": "1 Pedro", "2PE": "2 Pedro", "1JN": "1 João", "2JN": "2 João",
    "3JN": "3 João", "JUD": "Judas", "REV": "Apocalipse",
}


# --------------------------------------------------------------------------
# Linhas do PDF (geometria + fonte)
# --------------------------------------------------------------------------

class Line:
    __slots__ = ("text", "col", "top", "left", "all_italic", "maxfont",
                 "page", "indent")

    def __init__(self, text, col, top, left, all_italic, maxfont, page):
        self.text = text
        self.col = col
        self.top = top
        self.left = left
        self.all_italic = all_italic
        self.maxfont = maxfont
        self.page = page
        self.indent = 0


def _norm_chars(s):
    for k, v in LIGATURES.items():
        s = s.replace(k, v)
    return s.replace("\xa0", " ").replace("\u202f", " ")


def extract_lines(xml_path):
    """Percorre o XML do pdftohtml e devolve as linhas do texto principal
    (fontes de tamanho >= 16) em ordem de leitura."""
    lines_all = []
    fonts = {}          # ids de fonte são globais no documento completo
    page_elems = []
    in_page = False

    for event, elem in ET.iterparse(xml_path, events=("start", "end")):
        if event == "start" and elem.tag == "page":
            in_page = True
            page_elems = []
        elif event == "end" and elem.tag == "fontspec":
            try:
                fonts[elem.get("id")] = int(elem.get("size"))
            except (TypeError, ValueError):
                pass
        elif event == "end" and elem.tag == "text" and in_page:
            size = fonts.get(elem.get("font"), 0)
            if size >= 16:
                txt = _norm_chars("".join(elem.itertext()))
                is_i = elem.find(".//i") is not None
                try:
                    top = int(elem.get("top"))
                    left = int(elem.get("left"))
                    width = int(elem.get("width") or 0)
                except (TypeError, ValueError):
                    top = left = width = 0
                page_elems.append((top, left, width, size, is_i, txt))
            elem.clear()
        elif event == "end" and elem.tag == "page":
            in_page = False
            try:
                page_no = int(elem.get("number") or 0)
            except ValueError:
                page_no = 0
            lines_all.extend(_page_to_lines(page_elems, page_no))
            page_elems = []
            elem.clear()
    return lines_all


def _page_to_lines(page_elems, page_no):
    # Coluna: -1 = faixa larga (títulos de livro, centrados), 0/1 = colunas.
    items = []
    for top, left, width, size, is_i, txt in page_elems:
        if left < 271 and left + width > 310:
            col = -1
        elif left < 271:
            col = 0
        else:
            col = 1
        items.append((col, top, left, size, is_i, txt))
    items.sort(key=lambda x: (x[0], x[1], x[2]))

    # Agrupa elementos na mesma linha física (tolerância p/ drop caps).
    grouped = []
    for col, top, left, size, is_i, txt in items:
        if grouped and grouped[-1]["col"] == col and abs(top - grouped[-1]["top"]) <= 12:
            grouped[-1]["els"].append((left, size, is_i, txt))
        else:
            grouped.append({"col": col, "top": top,
                            "els": [(left, size, is_i, txt)]})

    out = []
    for ln in grouped:
        els = sorted(ln["els"], key=lambda x: x[0])
        text = re.sub(r"\s+", " ", "".join(t for _, _, _, t in els)).strip()
        if not text:
            continue
        nonempty = [e for e in els if e[3].strip()]
        alli = all(e[2] for e in nonempty) if nonempty else True
        out.append(Line(text, ln["col"], ln["top"],
                        min(e[0] for e in els), alli,
                        max(e[1] for e in els), page_no))

    # Ordem de leitura com títulos de livro no meio da página:
    # segmentos antes/depois da faixa do título, colunas dentro de cada um.
    seps = sorted((l for l in out if l.col == -1), key=lambda l: l.top)
    normal = [l for l in out if l.col != -1]
    if seps:
        clusters = [[seps[0]]]
        for l in seps[1:]:
            if l.top - clusters[-1][-1].top <= 90:
                clusters[-1].append(l)
            else:
                clusters.append([l])
        result = []
        prev_end = -10 ** 9
        for cl in clusters:
            bstart = min(l.top for l in cl)
            bend = max(l.top for l in cl)
            seg = [l for l in normal if prev_end < l.top < bstart - 2]
            result.extend(sorted(seg, key=lambda l: (l.col, l.top)))
            result.extend(sorted(cl, key=lambda l: l.top))
            prev_end = bend
        result.extend(sorted((l for l in normal if l.top > prev_end + 2),
                             key=lambda l: (l.col, l.top)))
        out = result
    else:
        out = sorted(normal, key=lambda l: (l.col, l.top))

    # Recuo do número do versículo em relação à margem da coluna nesta página
    # (a margem-modal varia entre páginas; numerados ficam ~9px à frente).
    for col in (0, 1):
        lefts = Counter(l.left for l in out if l.col == col)
        if lefts:
            maxcnt = max(lefts.values())
            base = min(left for left, cnt in lefts.items() if cnt == maxcnt)
            for l in out:
                if l.col == col:
                    l.indent = l.left - base
    return out


# --------------------------------------------------------------------------
# Máquina de estados: linhas -> versículos
# --------------------------------------------------------------------------

def _load_dict_words():
    for p in ("/usr/share/dict/brazilian", "/usr/share/dict/portuguese"):
        try:
            with open(p, encoding="utf-8", errors="ignore") as f:
                return {w.strip().lower() for w in f if w.strip()}
        except OSError:
            continue
    return set()


def _join_parts(parts, dict_words):
    res = ""
    for t in parts:
        t = re.sub(r"\s+", " ", t).strip()
        if not t:
            continue
        m = re.search(r"([A-Za-zÀ-ÿ]{2,})-$", res) if res.endswith("-") else None
        m2 = re.match(r"([A-Za-zÀ-ÿ]{2,})", t)
        if m and m2 and res[-2].isalpha():
            # Hifenização no fim da linha: decide com/sem hífen pelo dicionário.
            # Mantém o hífen se a forma hifenizada existe ("bem-aventurado")
            # ou se o fragmento inicial já é palavra completa e o restante é
            # outra palavra ou um clítico ("guia-" + "me"), desde que a forma
            # sem hífen não seja ela mesma uma palavra ("maldito", "amor").
            left = m.group(1).lower()
            right = m2.group(1).lower()
            hy = left + "-" + right
            no = left + right
            clitics = {"me", "te", "se", "lhe", "lhes", "nos", "vos",
                       "o", "a", "os", "as", "lo", "la", "los", "las"}

            def word_like(w):
                # "embebedou" (pretérito de embebedar) e "renovos" (plural
                # de renovo) não estão no dicionário, mas são palavras:
                # testa variantes morfológicas simples antes de culpar o hífen.
                if w in dict_words:
                    return True
                if w.endswith("s") and w[:-1] in dict_words:
                    return True
                if w.endswith("ou") and w[:-2] + "ar" in dict_words:
                    return True
                return False

            keep = hy in dict_words or (
                left in dict_words and not word_like(no)
                and (right in dict_words or right in clitics))
            # "embebe-" + "dou-se": o fragmento seguinte já continua com
            # outro hífen (clítico da forma verbal completa), logo este
            # hífen é quebra de sílaba interna. Exceção: mesóclise
            # ("perdê-" + "la-á"), em que o fragmento seguinte é o clítico.
            rest = t[len(m2.group(1)):]
            if rest.startswith("-") and right not in clitics and hy not in dict_words:
                keep = False
            res = res + t if keep else res[:-1] + t
        else:
            res = (res + " " + t) if res else t
    res = re.sub(r"\s+([,.;:!?])", r"\1", res)
    return re.sub(r"\s+", " ", res).strip()


def _sentence_case_first(text):
    """'NO princípio' / 'BEM-AVENTURADO o homem' -> 'No princípio' /
    'Bem-aventurado o homem'. Mantém SENHOR e siglas curtas."""
    m = re.match(r"^([^\w]*)([A-ZÀ-Þ]{2,}(?:-[A-ZÀ-Þ]+)*)(.*)$", text, re.S)
    if not m:
        return text
    prefix, token, rest = m.groups()
    if token == "SENHOR" or "-" not in token and len(token) <= 3 and token.isupper():
        # 'NO'/'EU' têm 2 letras e devem ser normalizados; só proteja SENHOR.
        if token == "SENHOR":
            return text
    parts = token.split("-")
    cased = parts[0].capitalize() + "".join(
        "-" + p.lower() for p in parts[1:])
    return prefix + cased + rest


def parse_verses(lines):
    dict_words = _load_dict_words()
    raw = {}
    warnings = []
    book = chap = verse = None
    seek_v1 = False
    ordinal_hint = None
    cur_parts = None

    def start_verse(n, first_text):
        nonlocal verse, cur_parts, seek_v1
        verse = n
        seek_v1 = False
        key = (book, chap, n)
        if key in raw:
            warnings.append(f"versículo duplicado {key}")
        cur_parts = []
        raw[key] = cur_parts
        if first_text:
            cur_parts.append(first_text)

    def is_verse_start(m, indent):
        return bool(m) and (4 <= indent <= 16 or
                            (indent < 4 and m.group(2)[:1].isupper()))

    for idx, ln in enumerate(lines):
        text = ln.text.strip()

        # --- Bloco de título de livro -----------------------------------
        alpha = [c for c in text if c.isalpha()]
        is_allcaps = bool(alpha) and all(c.isupper() for c in alpha)
        is_title_cand = (ln.maxfont >= 32 and is_allcaps and
                         2 <= len(text) <= 40 and len(text.split()) <= 6)
        if ln.col == -1 or is_title_cand:
            up = re.sub(r"\s+", " ", text).upper()
            if ln.col == -1 and ("EPÍSTOLA" in up or "LIVRO" in up):
                if "PRIMEIR" in up:
                    ordinal_hint = 1
                elif "SEGUND" in up:
                    ordinal_hint = 2
                elif "TERCEIR" in up:
                    ordinal_hint = 3
            if is_title_cand:
                if up in IGNORE_TITLES:
                    book = chap = verse = None
                    seek_v1 = False
                    cur_parts = None
                    continue
                cand_exact = [b for b in CANON if b.upper() == up]
                cand_surname = [b for b in CANON
                                if b.upper().endswith(" " + up)
                                or up.endswith(" " + b.upper())]
                cand_variant = ([TITLE_VARIANTS[up]]
                                if up in TITLE_VARIANTS else [])
                cands = []
                for c in cand_exact + cand_surname + cand_variant:
                    if c not in cands:
                        cands.append(c)
                resolved = None
                if cands and book in CANON:
                    i = CANON.index(book)
                    nxt = CANON[i + 1] if i + 1 < len(CANON) else None
                    if nxt in cands:
                        resolved = nxt
                if not resolved and ordinal_hint and cands:
                    for c in cands:
                        if c[:1] == str(ordinal_hint) and c[2:].upper() == up:
                            resolved = c
                            break
                if not resolved and cand_exact:
                    resolved = cand_exact[0]
                if not resolved and cands:
                    resolved = cands[0]
                if resolved:
                    book = resolved
                    chap = 1
                    verse = None
                    seek_v1 = True
                    cur_parts = None
                    ordinal_hint = None
                elif not any(k in up for k in ("APÓSTOLO", "EVANGELHO",
                                                "LIVRO", "EPÍSTOLA")):
                    warnings.append(
                        f"título não reconhecido (linha {idx}, pág. {ln.page}): {text!r}")
            continue

        # --- Cabeçalhos de capítulo/salmo --------------------------------
        m = re.match(r"^SALMO (\d{1,3})$", text)
        if m and book == "Salmos":
            chap = int(m.group(1)); verse = None
            seek_v1 = True; cur_parts = None
            continue
        m = re.match(r"^CAPÍTULO (\d{1,3})$", text)
        if m and book is not None and book != "Salmos":
            chap = int(m.group(1)); verse = None
            seek_v1 = True; cur_parts = None
            continue

        if book is None or chap is None:
            continue

        # --- Primeiro versículo (após o resumo em itálico) ---------------
        if seek_v1:
            if ln.all_italic:
                continue
            m1 = re.match(r"^(\d{1,3})\s+(.+)$", text)
            if m1 and int(m1.group(1)) == 1 and is_verse_start(m1, ln.indent):
                start_verse(1, m1.group(2))
                continue
            if m1 and int(m1.group(1)) != 1 and is_verse_start(m1, ln.indent):
                warnings.append(
                    f"versículo 1 não localizado em {book} {chap} (pág. {ln.page}): {text[:60]!r}")
                start_verse(int(m1.group(1)), m1.group(2))
                continue
            start_verse(1, text)
            continue

        # --- Versículos seguintes ----------------------------------------
        m1 = re.match(r"^(\d{1,3})\s+(.+)$", text)
        if m1 and is_verse_start(m1, ln.indent):
            n = int(m1.group(1))
            if book == "Apocalipse" and chap == 22 and verse == 21:
                break  # fim do texto bíblico; o resto é material de estudo
            expected = (verse + 1) if verse else 1
            if n != expected:
                warnings.append(
                    f"salto de versículo em {book} {chap}: esperado {expected}, "
                    f"veio {n} (pág. {ln.page}): {text[:70]!r}")
            start_verse(n, m1.group(2))
            continue

        if cur_parts is not None:
            cur_parts.append(text)

    verses = {}
    for key, parts in raw.items():
        joined = _join_parts(parts, dict_words)
        verses[key] = _sentence_case_first(joined)
    return verses, warnings


# --------------------------------------------------------------------------
# Texto em inglês (USFX da World English Bible)
# --------------------------------------------------------------------------

def parse_usfx_ingles(path):
    """Lê um USFX da WEB e devolve {(livro_pt, capítulo, versículo): texto}.

    No USFX da eBible, o texto do versículo são os irmãos seguintes ao
    elemento <v> dentro do parágrafo (palavras <w>, notas <f> etc.), até o
    próximo <v>/<ve>. Notas de rodapé (<f>/<note>) são excluídas.
    """
    root = ET.parse(path).getroot()
    out = {}
    state = {"book": None, "chap": None, "keys": None, "buf": []}

    def flush():
        if state["keys"]:
            text = re.sub(r"\s+", " ", "".join(state["buf"])).strip()
            text = re.sub(r"\s+([,.;:!?])", r"\1", text)
            if text:
                for k in state["keys"]:
                    out[k] = text
        state["keys"] = None
        state["buf"] = []

    def add_text(s):
        if s and state["keys"]:
            state["buf"].append(s)

    def walk(elem):
        tag = elem.tag
        if tag == "book":
            flush()
            code = elem.get("id") or elem.get("code")
            state["book"] = USFX_BOOK_CODES.get(code)
            state["chap"] = None
            for child in elem:
                walk(child)
            flush()
            state["book"] = None
            return
        if tag in ("f", "note"):
            return  # nota de rodapé: o tail é recolhido pelo elemento pai
        if tag == "c":
            flush()
            try:
                state["chap"] = int(elem.get("id") or elem.get("number"))
            except (TypeError, ValueError):
                pass
            return
        if tag == "v":
            flush()
            keys = []
            bcv = elem.get("bcv")
            if bcv:
                parts = bcv.split(".")
                if len(parts) == 3 and parts[0] in USFX_BOOK_CODES:
                    try:
                        keys = [(USFX_BOOK_CODES[parts[0]],
                                 int(parts[1]), int(parts[2]))]
                    except ValueError:
                        keys = []
            if not keys and state["book"] and state["chap"]:
                m = re.match(r"(\d+)(?:-(\d+))?$", elem.get("id") or "")
                if m:
                    v1 = int(m.group(1))
                    v2 = int(m.group(2)) if m.group(2) else v1
                    keys = [(state["book"], state["chap"], v)
                            for v in range(v1, v2 + 1)]
            state["keys"] = keys or None
            state["buf"] = []
            return
        if tag == "ve":
            flush()
            return
        add_text(elem.text)
        for child in elem:
            walk(child)
            add_text(child.tail)

    walk(root)
    flush()
    return out


def enrich_pool_ingles(pool, en_by_key):
    """Adiciona textoEn a cada versículo do pool. Falha antes de gravar
    qualquer arquivo se algum versículo necessário não existir no USFX."""
    missing = []
    seen = set()
    total = 0
    for entry in pool:
        for v in entry["versiculos"]:
            key = (entry["livro"], v["capitulo"], v["versiculo"])
            text = en_by_key.get(key)
            if not text:
                missing.append(key)
                continue
            v["textoEn"] = text
            total += 1
            seen.add(key)
    if missing:
        sample = "; ".join(f"{b} {c}:{n}" for b, c, n in missing[:10])
        raise SystemExit(
            f"USFX incompleto: {len(missing)} versículo(s) do pool sem texto "
            f"em inglês (ex.: {sample}). Nada foi gravado.")
    return len(seen), total


# --------------------------------------------------------------------------
# Geração do pool de trechos diários
# --------------------------------------------------------------------------

def _spaced_bad(text):
    toks = text.split()
    if not toks:
        return True
    single = sum(1 for t in toks if len(t.strip(",.;:!?")) == 1)
    # Linhas realmente espaçadas letra a letra têm ~85% de tokens de 1 letra;
    # versículos normais em português ficam abaixo de ~35% (a/e/o).
    return single / len(toks) > 0.5


def _verse_ok(text):
    return bool(text) and len(text) >= 2 and not _spaced_bad(text) \
        and not re.search(r"\bGEE\b|\bHEB\b", text)


def _range_verses(verses, book, ch1, v1, ch2, v2):
    """Lista [(cap, ver, texto)] do intervalo, ou None se faltar algum."""
    out = []
    for ch in range(ch1, ch2 + 1):
        start = v1 if ch == ch1 else 1
        end = v2 if ch == ch2 else None
        keys = sorted(v for (b, c, v) in verses if b == book and c == ch)
        if not keys:
            return None
        if end is None:
            end = keys[-1]
        for v in range(start, end + 1):
            txt = verses.get((book, ch, v))
            if not txt or not _verse_ok(txt):
                return None
            out.append((ch, v, txt))
    return out


def _label(book, items):
    ch1, v1 = items[0][0], items[0][1]
    ch2, v2 = items[-1][0], items[-1][1]
    name = f"Salmo {ch1}" if book == "Salmos" else book
    if book == "Salmos":
        base = f"Salmo {ch1}"
        return f"{base}:{v1}" if v1 == v2 else f"{base}:{v1}–{v2}"
    if ch1 == ch2:
        return f"{name} {ch1}:{v1}" if v1 == v2 else f"{name} {ch1}:{v1}–{v2}"
    return f"{name} {ch1}:{v1}–{ch2}:{v2}"


def make_entry(verses, book, ch1, v1, ch2, v2):
    items = _range_verses(verses, book, ch1, v1, ch2, v2)
    if not items:
        return None
    total = sum(len(t) for _, _, t in items)
    if total > 1400 or len(items) > 40:
        return None
    return {
        "referencia": _label(book, items),
        "categoria": CATEGORY.get(book, "Bíblia"),
        "livro": book,
        "versiculos": [
            {"capitulo": c, "versiculo": v, "texto": t} for c, v, t in items
        ],
    }


def _flat_book(verses, book, chapters=None):
    out = []
    for (b, c, v) in sorted(verses, key=lambda k: (k[1], k[2])):
        if b != book:
            continue
        if chapters is not None and c not in chapters:
            continue
        txt = verses[(b, c, v)]
        if _verse_ok(txt):
            out.append((c, v, txt))
    return out


def _chunk_passages(flat, max_verses=3, max_chars=650):
    """Agrupa versículos sequenciais em trechos curtos. Lacunas de numeração
    (versículo que o parser não isolou) encerram o trecho."""
    passages, cur = [], []
    cur_chars = 0
    prev = None
    for item in flat:
        gap = prev is not None and (item[0], item[1]) != prev
        if cur and (gap or len(cur) >= max_verses or
                    cur_chars + len(item[2]) > max_chars):
            passages.append(cur)
            cur, cur_chars = [], 0
        cur.append(item)
        cur_chars += len(item[2])
        # Próximo versículo esperado: mesmo capítulo, número seguinte.
        # Troca de capítulo ou lacuna na numeração encerram o trecho.
        prev = (item[0], item[1] + 1)
    if cur:
        passages.append(cur)
    return passages


def _entry_from_items(book, items):
    e = {
        "referencia": _label(book, items),
        "categoria": CATEGORY.get(book, "Bíblia"),
        "livro": book,
        "versiculos": [
            {"capitulo": c, "versiculo": v, "texto": t} for c, v, t in items
        ],
    }
    return e


def _stride(items, n):
    if len(items) <= n:
        return list(items)
    return [items[int(i * len(items) / n)] for i in range(n)]


MUST_INCLUDE = [
    ("Gênesis", 1, 1, 1, 3), ("Gênesis", 1, 26, 1, 28),
    ("Salmos", 23, 1, 23, 6), ("Salmos", 46, 1, 46, 1),
    ("Salmos", 46, 10, 46, 10), ("Salmos", 91, 1, 91, 2),
    ("Salmos", 91, 11, 91, 13), ("Salmos", 121, 1, 121, 8),
    ("Salmos", 119, 105, 119, 105), ("Salmos", 139, 13, 139, 14),
    ("Provérbios", 3, 5, 3, 6), ("Provérbios", 16, 3, 16, 3),
    ("Eclesiastes", 3, 1, 3, 8),
    ("Josué", 1, 9, 1, 9), ("Rute", 1, 16, 1, 17),
    ("Isaías", 40, 28, 40, 31), ("Isaías", 41, 10, 41, 10),
    ("Jeremias", 29, 11, 29, 11), ("Miqueias", 6, 8, 6, 8),
    ("Habacuque", 3, 17, 3, 19), ("Sofonias", 3, 17, 3, 17),
    ("Mateus", 5, 14, 5, 16), ("Mateus", 6, 33, 6, 33),
    ("Mateus", 11, 28, 11, 30), ("Marcos", 10, 27, 10, 27),
    ("Lucas", 15, 18, 15, 20), ("João", 1, 1, 1, 5),
    ("João", 3, 16, 3, 16), ("João", 10, 10, 10, 10),
    ("João", 14, 6, 14, 6), ("João", 15, 5, 15, 5),
    ("Atos dos Apóstolos", 1, 8, 1, 8),
    ("Romanos", 8, 28, 8, 28), ("Romanos", 12, 2, 12, 2),
    ("Romanos", 15, 13, 15, 13), ("1 Coríntios", 13, 4, 13, 8),
    ("2 Coríntios", 5, 17, 5, 17), ("Gálatas", 5, 22, 5, 23),
    ("Efésios", 2, 8, 2, 10), ("Filipenses", 4, 13, 4, 13),
    ("Filipenses", 4, 19, 4, 19), ("Colossenses", 3, 23, 3, 23),
    ("Hebreus", 11, 1, 11, 1), ("Hebreus", 11, 6, 11, 6),
    ("Tiago", 1, 5, 1, 5), ("1 Pedro", 5, 7, 5, 7),
    ("1 João", 4, 7, 4, 8), ("Apocalipse", 21, 3, 21, 4),
]


def build_pool(verses):
    pool = []
    seen = set()

    def add(entry):
        if not entry:
            return False
        vs = entry["versiculos"]
        key = (entry["livro"], vs[0]["capitulo"], vs[0]["versiculo"],
               vs[-1]["capitulo"], vs[-1]["versiculo"])
        if key in seen:
            return False
        seen.add(key)
        pool.append(entry)
        return True

    # 1) Trechos famosos obrigatórios (falha explícita se algum faltar)
    missing = []
    for book, ch1, v1, ch2, v2 in MUST_INCLUDE:
        if not add(make_entry(verses, book, ch1, v1, ch2, v2)):
            missing.append(f"{book} {ch1}:{v1}–{ch2}:{v2}")
    if missing:
        raise SystemExit("Referências obrigatórias não extraídas: "
                         + "; ".join(missing))

    # 2) Salmos: um trecho por salmo (inteiro se curto; senão vv. 1–6)
    for ch in range(1, 151):
        keys = sorted(v for (b, c, v) in verses if b == "Salmos" and c == ch)
        if not keys:
            continue
        end = keys[-1] if len(keys) <= 8 else 6
        add(make_entry(verses, "Salmos", ch, 1, ch, end))

    # 3) Provérbios: trechos de até 3 versículos, amostra uniforme de 60
    prov = []
    for items in _chunk_passages(_flat_book(verses, "Provérbios")):
        prov.append(_entry_from_items("Provérbios", items))
    for e in _stride(prov, 60):
        add(e)

    # 4) Evangelhos: 30 trechos por livro
    for book in ("Mateus", "Marcos", "Lucas", "João"):
        cand = [_entry_from_items(book, items)
                for items in _chunk_passages(_flat_book(verses, book))]
        for e in _stride(cand, 30):
            add(e)

    # 5) Epístolas + Atos + Apocalipse (caps. 1–3): amostra de 50
    epi = []
    for book in ("Atos dos Apóstolos", "Romanos", "1 Coríntios", "2 Coríntios",
                 "Gálatas", "Efésios", "Filipenses", "Colossenses", "Hebreus",
                 "Tiago", "1 Pedro", "2 Pedro", "1 João", "Apocalipse"):
        chapters = {1, 2, 3} if book == "Apocalipse" else None
        for items in _chunk_passages(_flat_book(verses, book, chapters)):
            epi.append(_entry_from_items(book, items))
    for e in _stride(epi, 50):
        add(e)

    # 6) Outros trechos do Velho Testamento: amostra de 40
    vt = []
    vt_specs = [("Gênesis", None), ("Êxodo", {20}), ("Josué", {1}),
                ("Jó", {38}), ("Isaías", {40, 41}), ("Jeremias", {29}),
                ("Miqueias", {6}), ("Sofonias", {3}), ("Ageu", None),
                ("Zacarias", {8}), ("Malaquias", {3})]
    for book, chapters in vt_specs:
        for items in _chunk_passages(_flat_book(verses, book, chapters)):
            vt.append(_entry_from_items(book, items))
    for e in _stride(vt, 40):
        add(e)

    random.Random(SEED).shuffle(pool)
    return pool


# --------------------------------------------------------------------------
# Principal
# --------------------------------------------------------------------------

def main(argv=None):
    root = Path(__file__).resolve().parent.parent
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", default="~/Downloads/Biblia.pdf",
                    help="caminho do PDF da Bíblia (padrão: ~/Downloads/Biblia.pdf)")
    ap.add_argument("--out", default=None,
                    help="JSON de saída (padrão: data/versiculos-do-dia.json)")
    ap.add_argument("--ingles", default=None,
                    help="arquivo USFX da World English Bible para gerar "
                         "o campo textoEn de cada versículo do pool")
    args = ap.parse_args(argv)

    pdf = Path(args.pdf).expanduser()
    out = Path(args.out) if args.out else root / "data" / "versiculos-do-dia.json"

    if not pdf.exists():
        raise SystemExit(f"PDF não encontrado: {pdf}")
    if shutil.which("pdftohtml") is None:
        raise SystemExit(
            "pdftohtml não encontrado no sistema. Este script não instala "
            "nada automaticamente — aprove a instalação do poppler "
            "(pacote poppler-utils) antes de rodar de novo.")

    with tempfile.TemporaryDirectory(prefix="biblia-") as td:
        xml_path = Path(td) / "biblia.xml"
        proc = subprocess.run(
            ["pdftohtml", "-xml", "-i", str(pdf), str(xml_path)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if proc.returncode != 0 or not xml_path.exists():
            raise SystemExit("Falha ao converter o PDF com pdftohtml.")
        lines = extract_lines(xml_path)

    verses, warnings = parse_verses(lines)
    print(f"Linhas do texto principal: {len(lines)}")
    print(f"Versículos extraídos:      {len(verses)}")
    print(f"Avisos do parser:          {len(warnings)}")
    for w in warnings:
        print(f"  AVISO: {w}")

    pool = build_pool(verses)

    fonte_ingles = None
    if args.ingles:
        usfx_path = Path(args.ingles).expanduser()
        if not usfx_path.exists():
            raise SystemExit(f"USFX não encontrado: {usfx_path}")
        en_by_key = parse_usfx_ingles(usfx_path)
        distinct_en, total_en = enrich_pool_ingles(pool, en_by_key)
        fonte_ingles = ("Passagens em inglês: World English Bible Updated "
                        "(WEB), domínio público, via arquivo USFX "
                        "(eBible.org, engwebu).")
        print(f"Versículos em inglês:      {distinct_en} distintos "
              f"({total_en} no pool), de {len(en_by_key)} no USFX")

    counts = Counter(e["categoria"] for e in pool)
    print(f"Trechos no pool diário:    {len(pool)}")
    for cat, n in sorted(counts.items()):
        print(f"  {cat}: {n}")

    data = {
        "fonte": ("Texto extraído de Biblia.pdf — Bíblia Sagrada, "
                  "Almeida Revista e Corrigida (revisão de 2015). "
                  "Notas de estudo e referências cruzadas da edição "
                  "não são reproduzidas."),
        "totalVersiculosExtraidos": len(verses),
        "trechos": pool,
    }
    if fonte_ingles:
        data["fonteIngles"] = fonte_ingles
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"JSON gravado em:           {out} ({out.stat().st_size/1024:.0f} KiB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
