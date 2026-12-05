#!/usr/bin/env python3
"""Rewrite the ARIRIAB transcriptions as readable Markdown: python3 scripts/format_texts.py

Files still in the as-printed layout (front matter "plain: true") are converted in place; converted
files are left as they are. Every edition has its own conventions, so every file has its own entry in
SPECS: how its lines are joined, and which references (line labels, folio and page numbers) it
carries. Nothing is removed by a rule that is not listed for that file, apart from page comments.

Corrections found by checking the conversions against the printed pages are kept in data/, and are
applied here, so that converting the as-printed files again gives the corrected texts:
  spaces.tsv       a word space to insert (+) or to take out (-) between "left" and "right"
  corrections.tsv  other changes to the as-printed text: "old" replaced by "new" ("count" times)
  joins.tsv        words divided at a line end without a hyphen: last word of one line, first of the next
  front.tsv        front matter: "old" replaced by "new" in "key" (an empty "old" sets the whole value)
Every row must find its place, or the script stops.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import layout
import readable
from layout import BOLD, ITALIC, NOTE, OPEN, SHUT, STAR, STRIKE, plain


@dataclass
class Spec:
    mode: str = "lines"          # ms, lines, blocks, verse, or the name of a special layout
    markup: dict = field(default_factory=dict)  # source tokens and tags: token -> style
    drop: tuple = ()             # whole lines that are references (searched in the line)
    labels: tuple = ()           # line labels, removed from the start of a line
    refs: tuple = ()             # references removed from inside lines
    heads: tuple = ()            # references removed from headings; an emptied heading goes
    keep: str = ""               # lines that stand by themselves
    notes: str = ""              # lines of a second, parallel reading: they become footnotes
    continuous: bool = False     # ms: a side or folio change does not end the paragraph
    compound: bool = False       # a line-end hyphen belongs to the text
    end: str = ""                # verse: what closes a stanza, if not a double danda
    conventions: tuple = ()      # (old, new) rewordings of the front matter's conventions
    breaks: str = ""             # headings that go but must still end the paragraph
    midhyphen: bool = False      # printed line ends survive inside lines as "xx- yy"
    signs: tuple = ()            # (pattern, sign): signs the PDF's text layer gives wrongly
    marked: bool = False         # a verse mark (two trailing spaces) holds on a line that carries a reference


def spec(base: Spec | None = None, **changes) -> Spec:
    values = dict(vars(base)) if base else {}
    values.update(changes)
    return Spec(**values)


# ------------------------------------------------------------------ references

SIDES = r"^(?:recto|verso|Recto|Verso)\??:?$"
SIDES_AB = r"^(?:recto|verso|Recto\??|Verso\??|A|B):?$"
WILLE_SIDE = r"^(?:recto|verso) \(fol\.[^:]*\)$"
NUM = r"^\d{1,3}\s+"                 # "4 text"
NUM_DOT = r"^\d{1,3}\.\s*"           # "4. text"
LETTER = r"^[a-z]:?\s+(?=.*(?:///|\+|\.\.|\[))"  # "a /// text"
FOLIO = r"\(\d{1,3}\??\s?[rv]\.?\d{0,2}\)"          # (1v3) (41v) (5r.2) (221v)
SIDE = r"\([rv]\.?\d{1,2}\)"                        # (r2) (v.3)
FOLIO_AB = r"\(\d{1,3}[ab]\d{1,2}\)"                # (29a1) (1b1)
BOOKS = r"\(Gokhale, \d+[rv]→\)"
KUDO = r"‹(?:\d+\.\d+|SL\d+(?:\.\d+)?)›"
SL = r"\(SL ?\d+(?:\.\d+)?\)|\[?SL ?\d+(?:\.\d+)?\]?"

ABHI = Spec(mode="lines", markup={"**": BOLD}, refs=(FOLIO, FOLIO_AB))
HAYASHIMA = r"^\[?Hayashima, pp?\.[^\n]*\]$"
ABHI_BOOK = "text of the Abhidharmasamuccaya"


def conv(*pairs):
    return tuple((p, "") if isinstance(p, str) else p for p in pairs)


MS = Spec(mode="ms", drop=(SIDES,), labels=(NUM,))
UPADESA = spec(mode="blocks", refs=(SL, r"\(\d{1,3}[rv]\.\d{1,2}\)"))
MAHAKARMA = spec(mode="lines", refs=(r"\(\d{1,3}[rv]\.\d{1,2}\)", r"\(\d{1,3}[rv]\d{1,2}\)"))
KARASHIMA_HEADS = (
    r"(?<=SIP/10), fol\. [^)]*(?=\))",
    r"\s*\((?:Recto|Verso)(?:, (?:Recto|Verso))?\)",
    r"\s*\(KN\.[^;)]*\)", r"(?<=\()KN\.[^;)]*;\s*",
    r",? based upon D\d\. [^()]*?~(?: \(D\d\. [^)]*\))?", r"\s*\d{3}[ab]\d(?:~\d?)?$",
    r"(?<=\))\s*\d{2,3}[ab]\d(?:~(?:[ab]?\d)?)?(?:, \d{2,3}[ab]\d(?:~(?:[ab]?\d)?)?)*$", r"\s*A-\d+[a-z]\d~$",
)

SPECS: dict[str, Spec] = {}


def add(name, base=None, **changes):
    SPECS[name] = spec(base, **changes)


# --- Abhidharmasamuccaya and its commentary
add("abhidharmasamuccaya-leaves-part-xvi", ABHI, drop=(r"^Fols?\. [^:\[]{1,20}:",),
    conventions=conv("; r = recto, v = verso"))
add("abhidharmasamuccaya-leaves-part-xvii", ABHI, drop=(r"^Fols?\. [^:\[]{1,20}:",),
    conventions=conv("; bold numbers = line numbers of the manuscript as printed"))
for _n in ("fols-2v4-8v4", "fols-8v4-18r1"):
    add("abhidharmasamuccayavyakhya-" + _n, ABHI, markup={"__": BOLD}, refs=(FOLIO, FOLIO_AB, BOOKS),
        conventions=conv("; (2v5) etc. = folio and line of the manuscript" if _n.startswith("fols-2")
                         else "; (8v4) etc. = folio and line of the manuscript",
                         ("__ __ = " + ABHI_BOOK, "bold = " + ABHI_BOOK),
                         "; (Gokhale, 3r→) etc. in italics = references to Gokhale's edition"))
add("abhidharmasamuccayavyakhya-fols-40r6-46v5", ABHI, conventions=conv(" Folio/line markers e.g. (40v1)."))
for _n in ("xx", "xxi"):
    add("abhidharmasamuccayavyakhya-part-" + _n, ABHI, drop=(HAYASHIMA,),
        refs=(FOLIO, FOLIO_AB, r"\s*\[Gokhale, fol\.[^\]]*\]"),
        conventions=conv("; (18r2) etc. = folio/line"))
for _n in ("xxii", "xxiii"):
    add("abhidharmasamuccayavyakhya-part-" + _n, ABHI, drop=(HAYASHIMA, r"^<<<PAGE \d+>>>$"),
        conventions=conv("; (29v1) etc. = folio and line", " Bracketed headers give the corresponding passages in "
                         "Hayashima's edition and the Tibetan and Chinese translations."))
for _n in ("xxv", "xxvi"):
    add("abhidharmasamuccayavyakhya-part-" + _n, ABHI,
        conventions=conv("(46v5) folio/line; " if _n == "xxv" else "(51r4) folio/line; "))
for _n in ("xxvii", "xxviii", "xxix"):
    add("abhidharmasamuccayavyakhya-part-" + _n, ABHI, conventions=conv("; (57v1) etc. folio and line"))

# --- Catuḥstotravivaraṇa and other prose editions
add("catuhstotravivarana-fols-1v-5v", ABHI, refs=(FOLIO, FOLIO_AB, r"(?<=Colophon): \d+r\d–v\d", r"\s*\(end of fol\. \d+[rv]\)"), conventions=conv(" Folio/line markers e.g. (1v1)."))
add("catuhstotravivarana-part-xxvi", ABHI, mode="blocks", keep=r"^\[Commentary on[^\]]*\]$", conventions=conv("(6r1) folio/line; "),
    signs=((r"(?<!<)!", "⊙"),))  # the string hole
for _n in ("xxvii", "xxviii"):
    add("catuhstotravivarana-part-" + _n, ABHI, conventions=conv("; (13v1) etc. folio and line"))
add("sutrasamuccaya", ABHI, conventions=conv("; (77r1) etc. folio and line"))
add("astasahasrika-missing-portion", ABHI, markup={"**": BOLD, "*": ITALIC}, refs=(r"\(\d{3} (?:recto|verso) \d\)", r"\(\d{3}[rv]\d\)"),
    conventions=conv("(221 verso 4) etc. = folio, side and line of the manuscript; "))
add("trisvabhava", mode="verse", markup={"**": BOLD}, refs=(FOLIO,), end=r"\(\d+\)$|\|\|$",
    conventions=conv("(1v1) folio/line; "))
add("mahapratiharyasutra", mode="lines", refs=(FOLIO, SIDE),
    conventions=conv(" Folio/line markers in parentheses, e.g. (36r1)."))
add("samskrtasamskrtaviniscaya-cambridge-fragment", mode="lines",
    refs=(r"\[\d{1,2}[rv]\d{1,2}\]", r"\s*\[end of fol\. \d+[rv]?\]"),
    conventions=conv("; [3r1] etc. = folio and line", "; [end of fol. n]"))
add("pancavanijasata-mahavastu-prose", mode="lines", refs=(r"\s*\(Se [^)]*\)",))
add("padumavatiye-parikalpa", mode="lines")
add("sarvarthasiddhajataka", mode="lines", markup={"**": BOLD})
add("hastini-mahavastu", mode="lines", refs=(r"\(\d{3}[rv]\)",), drop=(r"^\*?Sa \d+[rv]\d?; Sen\.",))
add("sabhika-vastu-mahavastu", mode="lines")
add("viryasanti-sakyamuni-inscription", mode="lines")
add("usnisavijayadharani-yuan-enlarged", mode="lines")
add("usnisavijaya-dharani-nepal", mode="lines",
    refs=(r"\((?:Folio )?\d{1,2}[ab]\d/\d{3}\.\d\)", r"[({]\.\d[)}]"),
    conventions=conv("; (.n) line number within the folio", "; (12a1/333.1) folio, line / editor's running number and line"))
add("gilgit-bronze-inscriptions-hinuber-xii", mode="lines")
add("dhyani-buddhas-yasodeva-inscriptions", mode="stanza-blocks")
add("sakyasimhajataka-straube-xxi", mode="stanza-blocks")
add("phanigiri-rudrapurusadatta-inscription", mode="stanza-blocks", refs=(r"/\d{1,2}/",),
    conventions=conv("/n/ = beginning of line n of the inscription; "))
add("samghatasutra-group-c", mode="lines",
    refs=(r"/\(?\[?\d{1,3}[rv]\d?\]?\)?/",),
    conventions=conv("/n/ folio number of the manuscript; "))
add("samghatasutra-group-f", SPECS["samghatasutra-group-c"],
    refs=(r"(?<=satkā)/4r/ ", r"(?<=navā)/17v/ ", r"/\(?\[?\d{1,3}[rv]\d?\]?\)?/"))
add("ajitasenavyakarana-gilgit", mode="lines", refs=(r"\(\d{1,2}[rv]\d\)",),
    conventions=conv("; (nrn) = folio and line of the Gilgit manuscript"))

# --- editions set in printed paragraphs and sentences
add("karmavibhanga-ms-b-first-folios-ix", mode="lines",
    refs=(r"\(1 recto\)", r"\(\d[rv]\.\d{1,2}\)", r"\(\d[rv]\.\)?(?=$|[^\d])", KUDO),
    conventions=conv("; (1v.2) etc. = folio and line of MS[B]", "; ‹2.11› etc. = page.line of Kudo 2004 (printed in the left margin)"))
add("karmavibhanga-ms-e-part-ix", mode="lines",
    refs=(r"\(1 recto, in the middle\)", r"\(\d[rv]\.\d{1,2}\)", KUDO),
    conventions=conv("; (1v.2) etc. = folio and line of MS[E]", "; ‹2.11› etc. = page.line reference (left margin, some boxed in print)"))
add("karmavibhanga-ms-e-part-x", mode="lines", markup={"*": ITALIC}, refs=(r"\(\d{1,2}[rv]\.\d{1,2}\)", KUDO),
    conventions=conv("; (4v.2) etc. = folio and line of MS[E]",
                     "; ‹SL32.41› etc. = Lévi 1932 page.line reference (left margin, some boxed in print)"))
add("karmavibhanga-cambridge-excerpts", mode="lines", refs=(r"\(\d{2}[rv]\d\)",),
    heads=(r"fols\. \d+[rv]\d(?:–(?:\d+[rv])?\d+)?; ",),
    conventions=conv("; (36v5) etc. = folio and line"))
for _n, _f in (("xii", "(61r.3)"), ("xiii", "(62v.3)"), ("xiv", "(66r.2)"), ("xv", "(68v.1)"),
               ("xvi", "(71r.4)"), ("xvii", "(73v.4)")):
    _sl = {"xii": "SL153", "xiii": "SL155", "xiv": "SL159", "xv": "SL161.5", "xvi": "SL163.8", "xvii": "SL165.1"}[_n]
    _what = "page" if _n == "xii" else "page.line"
    add("karmavibhangopadesa-part-" + _n, UPADESA,
        conventions=conv(f"; {_f} etc. = folio/line", f"; {_sl} etc. = Lévi's {_what} in the margin"))
for _n in ("II", "III", "IV", "V"):
    add("mahakarmavibhanga-part-" + _n, MAHAKARMA, conventions=conv("; (1v.1) folio and line"))
add("mahakarmavibhanga-part-vi", MAHAKARMA, mode="mahakarma6",
    conventions=conv("; (26v.4) = folio and line of the manuscript",
                     ("visarga-like filler sign at line end or before a punch hole", "visarga-like filler sign")))

# files whose verse lines, as marked in the source or by a correction, carry references
for _n in ("karmavibhanga-ms-b-first-folios-ix", "karmavibhanga-ms-e-part-ix", "karmavibhanga-ms-e-part-x",
           "karmavibhangopadesa-part-xiii", "karmavibhangopadesa-part-xiv", "karmavibhangopadesa-part-xvii",
           "mahakarmavibhanga-part-II", "mahakarmavibhanga-part-IV", "mahakarmavibhanga-part-V",
           "abhidharmasamuccaya-leaves-part-xvii",
           "abhidharmasamuccaya-leaves-part-xvi", "mahakarmavibhanga-part-vi",
           "karmavibhanga-cambridge-excerpts", "samghatasutra-group-c", "samghatasutra-group-f"):
    SPECS[_n].marked = True

# --- verse set in printed half-lines
add("padumavatiye-jataka", mode="mahavastu")
add("pancavanijasata-mahavastu-verse", mode="mahavastu", refs=(r"^\(Se [^)]*\)$",))
add("nalakaprasna-mahavastu", mode="nalaka", markup={"*!": ITALIC})
add("maitreyavyakarana", mode="verse", refs=(r"\((?:\d)[ab]\d\)", r"\s*\[[KCG]\.[^\]]*\]"),
    conventions=conv("; (1b1) etc. = folio, side and line", "; [K.1ab] etc. = verse references in the right margin",
                     (" (and, as printed, a small mark before a folio-line number)", "")),
    end=r"(?:\|\||\|<\|>)\s*\(?\d*\)?(?:\s*\|\|)?$|\(\d+\)$")
add("maitreyavyakarana-gilgit", mode="two-editions", heads=(r"^\d{3} (?:recto|verso) \(GBM \d+\)$",), refs=(r"\(30\d[rv]\d\)",),
    conventions=conv("; (306r1) etc. = folio and line of the manuscript"))
SPECS["maitreyavyakarana-gilgit"].marked = True
add("paramitasamasa-gilgit-fol-57", mode="stanza-blocks", refs=(r"\[2[rv]\d{1,2}\]", r"\[2[rv]\d{1,2} ends\]"),
    conventions=conv("; [2r1] etc. = folio 2, recto/verso, line"))
add("jatakamala-haribhatta-gilgit-fragment", mode="jatakamala", refs=(r"\[158[67]\.\d\]",),
    conventions=conv("[1586.n] facsimile line; "))
add("buddhapalita-mulamadhyamakavrtti-part-xi", mode="commentary",
    refs=(r"^\(?\d{1,2}\??\)?[ab]\d", r"\(\d{1,2}\??\)[ab]\d", r"[▾▽]"),
    conventions=conv("; ▽ start of a manuscript line"))
add("buddhapalita-vrtti-tibet-manuscripts-part-x", mode="commentary", markup={"**": BOLD, "*": ITALIC},
    refs=(r"‹[\[(]?\d{1,2}\??[\])]?[ab]\d›", r"ᵛ"),
    conventions=conv("; ᵛ line break of the manuscript (line and folio numbers shown as ‹(5?)a1› etc. from the page margin)"))
add("mulamadhyamakakarika-tibet-manuscripts-part-x", mode="karika",
    refs=(r"‹[\[(]?\d{1,2}\??[\])]?[ab]\d›", r"ᵛ"),
    conventions=conv("; ᵛ line break of the manuscript (line and folio numbers shown as ‹(5?)a1› etc. from the page margin)"))
add("yuktisastikavrtti-folio-xvi", mode="yukti", markup={"**": BOLD, "*": ITALIC},
    labels=(r"^[rv]\d\s+",), refs=(r"▾",),
    conventions=conv("; ▾ (as printed) mark within the line", "; r1–r3, v1–v6 = recto/verso lines of the manuscript",
                     (" [rendered here as *…*]", "")))
add("yuktisastikavrtti-folio-xvii", mode="yukti", markup={"**": BOLD}, labels=(r"^[rv]\d\s+",), refs=(r"▾",),
    conventions=conv("; ▾ (as printed) mark in the text", "; r1–r6, v1–v6 = recto/verso lines"))

# --- manuscript transcriptions, line by line
add("ajitasenavyakarana", MS, markup={"**": BOLD}, continuous=True, labels=(NUM, r"(?:^|(?<= ))[rv]\d(?= )"),
    heads=(r",? folio \d+, (?:recto|verso)", r" folio \[\d+\]"))
add("arthaviniscayasutra-sackler-fragment-3", MS, drop=(r"^\d+ (?:recto|verso)$",))
add("avadanasataka-supriya-gilgit-fe3281", MS, heads=(r", (?:recto|verso), \d+ lines\.",))
add("bhadrakalpikasutra-or8212-1695", MS, markup={"_": ITALIC}, labels=(NUM_DOT,), heads=(r"^(?:Recto|Verso)$",),
    conventions=conv(("italic (_ _) = BH4-11", "italic = BH4-11")))
add("sudhanakumara-avadana-gilgit-fe3300", MS, heads=(r", (?:recto|verso), \d+ lines\.",))
add("mahapratisara-vidyarajni-gilgit-fe3119", MS, heads=(r", (?:recto|verso)",))
add("mahapratisara-pancaraksa-gilgit-fe3320", MS, markup={"**": BOLD}, labels=(NUM, LETTER),
    heads=(r" of (?:recto|verso)(?=\.)", r"\s*\(= (?:recto|verso)\)", r"\s*\[= (?:recto|verso)\]:?", r":$",
           r"(?<=left)\.$"))
add("mahaparinirvana-mahasutra-petrovsky", MS, markup={"_": ITALIC}, heads=(r"^(?:recto|verso)$", r":? Folio No\. (?:not preserved|\d+)"),
    conventions=conv(("italic ( ) = akṣaras of the London fragment", "italic = akṣaras of the London fragment")))
add("dunhuang-abhidharma-fragments-d0201-d0871", MS, drop=(r"^folio \d+$",), heads=(r"^(?:recto|verso|A|B)$",))
add("dunhuang-sanskrit-fragment-duan-peng", MS, labels=(NUM_DOT,), heads=(r": \d+-(?:recto|verso)",))
add("gilgit-saddharmapundarika-or11878bg", MS, drop=(SIDES,),
    heads=(r"\s*=\s*KN[. ].*$", r"\s*=KN .*$", r"^(?:recto|verso)$"))
add("sumagadha-avadana-gilgit-ms-a", MS, heads=(r"^Folio \d+ (?:recto|verso), ",))
add("sumagadhavadana-gilgit-xx", MS, markup={"**": BOLD, "*!": ITALIC}, labels=(NUM, LETTER),
    refs=(r"^(?:\(\d{1,3}\??\)|Z|\d{3}) (?:recto|verso),? ",),
    keep=r"Ser\. ?no|Srinagar Collection|^\[2 or 3|End of|Manuscript [BC]|^#:|Verso side|^The Sumāgadhā|folios? ")
add("hirayama-collection-sanskrit-fragments", MS, drop=(SIDES_AB, r"^Folio \d+$"), labels=(NUM, LETTER),
    keep=r"^Hir\. Skt\.")
add("karmavibhanga-schoyen-fragments", mode="schoyen-fragments", labels=(NUM, r"^[a-z]:?\s+(?=[/+.])"),
    refs=(r"\((?:\d{3}a?|uf19/1b)\.?A[a-z]?\d\)", r"\((?:255Ay5; uf19/1b\.A5|255A6; uf19/1b\.A6)\)",
          r"\((?:258a|252|176)A\d\)", r"^\(a\)(?=\(vic)", r"(?<=Bhaga\))\(b\)", r"\([246]\)(?!\))"),
    conventions=conv("; (258aA1) etc. = fragment and line in the combined folio"))
add("karmavibhanga-ms-b-notebook-ix", MS, markup={"***": "both"}, continuous=True,
    drop=(r"^p\. \d+(?: \(right page\))?$",),
    refs=(r"\b4A\]", r"\b4B\)", r"\(5A\)"),
    conventions=conv("; numbers at the left are the line numbers of the notebook page"))
add("mahadandanamadharani-sackler-fragment-2", MS, drop=(r"^\d+ (?:recto|verso)$",), labels=(r"^69 ",),
    conventions=conv("; numbers = folio number printed in the line"))
add("mannerheim-kasyapaparivarta-pancaparamitanirdesa-fragments", MS, markup={"*": ITALIC}, labels=(r"^\d{1,2}\.?\s+(?!/)",),
    heads=(r"^(?:Folio \d+ )?(?:Recto|Verso) \(Plates?: [\d, ]+\)$",), notes=r"^\(SK\)",
    conventions=conv("; line numbers as printed",
                     ("(SK) Karashima's transliteration", "(SK) Karashima's transliteration, given in the footnotes")))
add("mannerheim-pancavimsatisahasrika-pancaparamitanirdesa-fragments", MS, markup={"<s>": STRIKE},
    heads=(r"^(?:Folio \d+ )?(?:[Rr]ecto|[Vv]erso) \(Plate \d+\)$",),
    conventions=conv(("<s> </s> erased akṣara", "struck through = erased akṣara"),
                     " Line numbers are those of the manuscript lines."))
add("merv-avadana-anthology", MS, markup={"__": BOLD}, continuous=True,
    labels=(NUM, r"^(?:recto|verso) \(\?\): [a-z] "),
    heads=(r"^(?:Fol\. .*|verso(?: \(\?\))?|recto(?: \(\?\))?)$",), breaks=r"^Fol\. \([23]\)",
    conventions=conv(("__ __ (bold) = title of an avadāna", "bold = title of an avadāna")))
add("otani-sanskrit-fragments-karashima", MS, labels=(r"^\(?\d{1,2}'?\)?\s+(?=[/+<.(])",),
    heads=(r"^(?:Recto|Verso)\??$",), notes=r"^\s*Lü\.", keep=r"^(?:Cf\.|Nob\.|KN\.)",
    refs=(r"(?<=^Lü\. )(?:Recto|Verso)\*? \d+: ", r"(?<=\)\. )(?:Recto|Verso)\*? \d+: "),
    conventions=conv("; line numbers as printed",
                     ("'Lü.' lines give the reading", "the footnotes marked 'Lü.' give the reading"),
                     ))
add("pratimoksasutra-mahasamghika-fragments-part-xi", MS, markup={"~~": STRIKE},
    drop=(SIDES_AB, r"^[(\[]?[\[\]()\d]{2,7}[)\]]?\s?: Plate \d+$"),
    refs=(r"\s*: Plate \d+$",), keep=r"^A folio written|^missing$|^Blank$",
    conventions=conv("; (72) etc. = folio number", ("~~ ~~ erased akṣara(s)", "struck through = erased akṣara(s)")))
add("pratimoksasutra-mahasamghika-fragments-part-xvi", MS, markup={"~~": STRIKE},
    drop=(SIDES_AB, r"^[(\[]?[\[\]()\d]{2,7}[)\]]?\??\s?: Plate \d+$"),
    refs=(r"\s*: Plate \d+$", r"^verso (?=\()"), keep=r"^A folio written|folio|Folios|^missing$|^Blank$",
    conventions=conv("; (n), 64 : Plate 20 etc. = folio number and plate number",
                     ("~~ ~~ (struck through) erased akṣara(s)", "struck through = erased akṣara(s)")))
add("prasannapada-bodleian-fragment", MS, markup={"**": BOLD}, continuous=True,
    labels=(r"^\[X (?:recto|verso), l\. \d\]\s*",), keep=r"^\[(?:incipit|explicit)\]$",
    conventions=conv("; [X recto, l. n] = folio side and line of the fragment"))
add("ratnagunasamcayagathavyakhya-fragment", MS, continuous=True, compound=True)
add("ratnaketuparivarta-saerji-part-xi", MS, labels=(NUM_DOT,))
add("ratnaketuparivarta-saerji-part-xiii", MS, labels=(NUM_DOT,))
add("ratnaketuparivarta-saerji-part-xiv", MS, labels=(NUM_DOT, r"^- [a-z] "), drop=(SIDES, r"^folio \d+$"))
add("saddharmapundarika-british-library-fragments-wille", MS, markup={"<i>": ITALIC}, labels=(NUM, LETTER),
    drop=(SIDES_AB, WILLE_SIDE), keep=r"^\d{1,2}\) |traces$",
    conventions=conv(("italics (here <i>) in no. 6", "italics in no. 6"),
                     ("lines/sides as printed (recto, verso; letters y, z, v–z for fragments with unnumbered lines)", "")))
add("sanskrit-fragments-stein-hoernle-british-library-wille", MS, markup={"<u>": BOLD, "<i>": ITALIC},
    labels=(NUM, LETTER), drop=(SIDES_AB, WILLE_SIDE),
    keep=r"^\d{1,2}\) |^\(Fragments|^Reconstruction",
    conventions=conv(("underlined (<u></u>) = parts", "bold (underlined in print) = parts"),
                     ("italics (<i></i>) in no. 25", "italics in no. 25"),
                     " Line letters (a, b, c ...) are the editor's labels of the lines of fragments without line numbers."))
add("saddharmapundarika-mannerheim-fragment", MS)
add("saddharmapundarika-petrovsky-si-p-67-2", MS, labels=(NUM, LETTER), drop=(SIDES, r"^SI P/67\(2\) : .*Plate 2$"),
    refs=(r"\s*: Plate 1$",), keep=r"^SI P/67",
    conventions=conv("; lines of Plate 2 recto are lettered u–z as printed"))
add("saddharmapundarika-petrovsky-si-p-68", mode="restoration", labels=(NUM,), refs=(r"\([rv]\.\d\)",),
    heads=(r"^(?:recto|verso)$",),
    conventions=conv("; (r.2), (v.5) etc. mark the beginning of that line of the fragment in the restoration"))
add("saddharmapundarikasutra-sackler-fragment-1", MS, drop=(r"^\d+ (?:recto|verso)$",),
    conventions=conv("; line numbers 1–9 as printed"))
add("sambadhavakasasutra-schoyen-fragment", mode="sambadha", labels=(NUM,), drop=(SIDES,),
    refs=(r"; (?:recto|verso)$", r"(?<=\()[rv]\d(?=\D)"),
    conventions=conv("; (r1), (v2) etc. mark the beginning of that line of the folio in the Reconstruction"))
add("sardulakarnavadana", MS, continuous=False,
    heads=(r"; cf\. fol \d+, folio \d+", r", (?:recto|verso)(?:, folio .*)?$",))
add("sardulakarnavadana-animal-omens", mode="omens")
add("st-petersburg-sanskrit-fragments-karashima-vorobyova", MS, notes=r"^Rec\.",
    heads=(r"^\[?\d+\]?\d* (?:recto|verso)$", r"^\[4\]6 (?:recto|verso)$"),
    conventions=conv("; line numbers 1–7 as printed",
                     ("'Rec.' marks the editors' reconstruction of the Kāśyapaparivarta lines",
                      "the footnotes marked 'Rec.' give the editors' reconstruction of the Kāśyapaparivarta")))
add("synonym-lexicon-amarakosa-like-schoyen", MS, drop=(r"^(?:recto \(folio no\. \d\)|recto|verso)$",))
add("xinjiang-sanskrit-fragments-ye-xiii", MS, markup={"**": BOLD, "*": ITALIC}, labels=(NUM, LETTER),
    drop=(SIDES_AB,),
    keep=r"^(?:Avadānaśataka|Saddharma|Suvar|Pañca|Suvikr|Unidentified|\(line drawing|Sadāprarudita)")
add("gilgit-bronze-inscriptions-x", MS, labels=(r"^/\d{1,2}/\s*",),
    conventions=conv("/1/, /2/ … line numbers of the inscription; "))
add("hemis-avalokitesvara-ye-dharma-inscription", MS, labels=(r"^/\d/\s*",),
    conventions=conv("/n/ = beginning of line n of the inscription; "))
add("mangalahamsika-donation-inscriptions", MS, labels=(NUM_DOT,), refs=(r"/2/",), keep=r":$",
    conventions=conv("; /2/ = beginning of line 2"))
add("subandhu-second-copperplate-grant", MS, markup={"**": BOLD}, labels=(NUM_DOT,), compound=True)
add("three-brief-dated-inscriptions-hinuber", MS, labels=(NUM_DOT,), keep=r"^Inscription no\.",
    conventions=conv("; each numbered line is a line of the inscription"))
add("sirika-pedestal-inscription-mathura", mode="sirika", labels=(NUM_DOT,))
add("incense-burner-maclean-saladitya-inscription", MS, labels=(NUM_DOT,))
add("pekapharna-bronze-inscription", MS, keep=r"^(?:Corrected text:|deyadharmo)",
    conventions=conv(("the lines give the six segments of the inscription as read, followed by the corrected text",
                      "the text is given as read (six segments), followed by the corrected text")))
add("falk-gupta-style-bronze-inscription", MS, labels=())
add("prajnaparamita-gilgit-colophon", mode="lines",
    refs=(r"^308 line 10 ", r"^308-\d{2}a? (?:\([^)]*line[^)]*\):? )?"))
add("sakya-vappata-dhruvabhata-inscription", MS, labels=(), keep=r"\(figure \d\):$|^(?:right|left|front|back) side")
add("usnisavijayadharani-uyghur-brahmi-prints", MS, labels=(), drop=(r"^\[\d\d\.\d\d\]$",), keep=r"^\[Fragment",
    continuous=True, conventions=conv("[nn.mm] edition line and page-line number; "))
add("prajnaparamitaratnagunasamcayagatha-turfan-blockprint", mode="turfan",
    drop=(r"^(?:First|Next) folio \(Seki",), labels=(r"^\(\d\) ",),
    conventions=conv(("= line-break hyphen", "= line-break hyphen (joined here)")))


# ------------------------------------------------------------------ reading the source

COMMENT = re.compile(r"<!--(.*?)-->", re.S)
HEADING = re.compile(r"^(#{2,6})\s+(.*)$")
HAS_H1 = {"hastini-mahavastu", "karashima-trilingual-lotus-sutra-part-vi"}

for _n, _m in (("vi", {"**": BOLD, "~": ITALIC, "<s>": STRIKE}), ("vii", {"<sub>": ITALIC}),
               ("viii", {"<sub>": None, "<small>": ITALIC, "<u>": BOLD, "<s>": STRIKE}),
               ("ix", {"<sub>": None, "<small>": ITALIC, "<u>": BOLD})):
    add("karashima-trilingual-lotus-sutra-part-" + _n, mode="karashima", markup=_m, heads=KARASHIMA_HEADS,
        refs=(r"\(D\d\.\s?\d+[ab]\d{0,2}~?\)", r"(?<!SIP \()\(\d{1,3}[ab]\d{1,2}\)", r"\(A-\d+(?:-[ab])?(?:\.[ab])?\[?\d+\]?\)",
              r"\(A-\d+[ab]\d{1,2}\)", r"\(KN\.\s?\d+\)", r"\(Bj\.\s?\d+[ab]\d\)", r"(?<=SIP/10), fol\. [^)]*(?=\))"))
SPECS["karashima-trilingual-lotus-sutra-part-vi"].conventions = conv(
    ("; (D2.75a2), (263a1) etc. folio/line references of the manuscripts (printed as small subscripts)", ""),
    ("~...~ words printed in smaller type below the line (interlinear insertions)",
     "italics = words printed in smaller type below the line (interlinear insertions)"),
    (" Page-margin line counters (5, 10, 15 …) of the printed article are not reproduced; footnote", " Footnote"))
SPECS["karashima-trilingual-lotus-sutra-part-vii"].conventions = conv(
    ("small-print and lowered (<sub>) words as printed in the edition", "italics = small-print and lowered words"),
    "; (D2.76b7), (269a4), (18b3) etc. are folio/line references to the Tibetan Derge, MS O, MS F etc.",
    "; numbers at the start of a line are the margin line numbers of the printed page")
SPECS["karashima-trilingual-lotus-sutra-part-viii"].conventions = conv(
    ("<s> </s> erased akṣara", "struck through = erased akṣara"),
    ("Printed small letters in O and F (interlinear insertions) are given in <small></small>; folio/line references "
     "of the manuscripts and of the Tibetan Kanjur (D3.) are given in <sub></sub>; in G/N an underline (<u></u>) marks",
     "Printed small letters in O and F (interlinear insertions) are given in italics; in G/N bold (underlined in print) marks"),
    " Line numbers of the printed page margin (5, 10, ...) and footnote numbers are omitted.")
SPECS["karashima-trilingual-lotus-sutra-part-ix"].conventions = conv(
    ("interlinear insertions of O and F are given in <small></small> and manuscript folio/line references in "
     "<sub></sub>; underline in G/N (<u></u>) marks",
     "interlinear insertions of O and F are given in italics; bold (underlined in print) in G/N marks"),
    " Printed line numbers and footnote numbers are omitted.")
SPECS["karashima-trilingual-lotus-sutra-part-vii"].labels = (r"^(?:[1-3]?[05]|40)(?: |$)",)

# "xx- yy" is joined; a sandhi consonant between hyphens (-m-) keeps them and loses only the space
MIDHYPHEN = (
    r"(?<=-[^\W\d_]-)(?P<x> )(?=[^\W\d_])",
    r"(?<=[^\W\d_]-)(?P<x> )(?=[^\W\d_aāiīuūeo]-)",
    r"(?<=[^\W\d_\]\)}])(?P<x>- )(?=[^\W\d_\[({‹])",
)
MIDHYPHEN_FILES = (
    "abhidharmasamuccayavyakhya-part-xxi",
    "abhidharmasamuccayavyakhya-fols-2v4-8v4", "abhidharmasamuccayavyakhya-fols-8v4-18r1", "ajitasenavyakarana",
    "ajitasenavyakarana-gilgit", "avadanasataka-supriya-gilgit-fe3281", "bhadrakalpikasutra-or8212-1695",
    "gilgit-saddharmapundarika-or11878bg", "karashima-trilingual-lotus-sutra-part-viii",
    "karmavibhanga-schoyen-fragments", "mahaparinirvana-mahasutra-petrovsky", "merv-avadana-anthology",
    "samghatasutra-group-c", "samghatasutra-group-f", "samskrtasamskrtaviniscaya-cambridge-fragment",
    "sardulakarnavadana", "sumagadha-avadana-gilgit-ms-a",
)
for _n in MIDHYPHEN_FILES:
    SPECS[_n].midhyphen = True

TERMINAL_FREE = re.compile(r"(?:[^\W\d_]|[ऀ-ॣ̀-ͯ]|-|\{|\(|<)$")
# a line that breaks off in mid-sentence: a comma, or a restored syllable closing a word ("duḥkhe[na]")
OPEN_END = re.compile(r"(?:,|[^\W\d_]\[[^\[\]\s.]{1,6}\])$")
VIRAMA = "kṭtpmnṅṇ"


def read_markup(name: str, body: str, s: Spec, log) -> str:
    """Source markup as marks; every other sign is left as the literal character it is."""
    if name.startswith("karashima"):  # the lines that name a manuscript are headings
        body = re.sub(r"(?m)^(?=\*\*(?:G/N|Gilgit|O |SIP|Khā|F |Lü))", "### ", body)
    body = body.replace("\\*", STAR)
    body = re.sub(r"\\([#<>_])", r"\1", body)
    state: dict = {}
    for token, style in s.markup.items():
        if token.startswith("<"):
            tag = token[1:-1]
            pattern = re.compile(f"<{tag}>(.*?)</{tag}>", re.S)
            if style is None:  # subscripts that hold nothing but references
                for match in pattern.finditer(body):
                    log.remove("folio/line/page references", match[1])
                body = pattern.sub("", body)
            else:
                body = pattern.sub(lambda m: OPEN[style] + m[1] + SHUT[style], body)
    if s.markup.get("***") == "both":
        both = {}
        body = layout.toggles(body, "***", BOLD, both)
        body = re.sub("[\ue000\ue001]", lambda m: ("\ue000\ue002" if m[0] == "\ue000" else "\ue003\ue001"), body)
    if "**" in s.markup:
        if "*!" not in s.markup:  # a third asterisk beside the bold mark is a virāma after a consonant,
            after = f"(?<=[{VIRAMA}])" if "*" in s.markup else "(?<!\\*)"  # or else, where italics occur, italics
            body = re.sub(after + r"\*\*\*(?!\*)", STAR + "**", body)
        body = layout.toggles(body, "**", BOLD, state)
    if "__" in s.markup:
        body = layout.toggles(body, "__", BOLD, state)
    if "_" in s.markup:
        body = layout.toggles(body, "_", ITALIC, state)
    if "~~" in s.markup:
        body = layout.toggles(body, "~~", STRIKE, state)
    if "~" in s.markup:  # only in lines of text: headings and witness lines print ranges with ~
        lines = []
        for line in body.split("\n"):
            if not (line.startswith("#") or re.match("^[\ue000]", line)):
                line = layout.toggles(line, "~", ITALIC, state)
            lines.append(line)
        body = "\n".join(lines)
    if "*!" in s.markup:  # every remaining asterisk marks italics
        body = layout.toggles(body, "*", ITALIC, state)
    if "*" in s.markup:
        out, open_ = [], False
        for i, char in enumerate(body):
            if char != "*":
                out.append(char)
                continue
            before = body[:i].rstrip("])\ue000\ue001")[-1:]
            after = body[i + 1:i + 2]
            if not open_ and (before and before in VIRAMA) and (after in "" or not after.isalnum()):
                out.append(STAR)
            elif open_ and before in ("t", "m") and after == " " and "*" in body[i + 1:i + 60].split("\n")[0]:
                out.append(STAR)
            else:
                out.append(SHUT[ITALIC] if open_ else OPEN[ITALIC])
                open_ = not open_
        body = "".join(out)
    return body


def items_of(name: str, body: str, s: Spec, log) -> list:
    """The body as headings, lines and blank lines, with the references removed."""
    # Page comments go. Where one interrupts a sentence, the sentence closes up over it.
    def comment(match):
        log.remove("page comments", match[1])
        before = plain(body[:match.start()].rstrip())
        if before and TERMINAL_FREE.search(before):
            return "\x00"
        last = before.rsplit("\n", 1)[-1]
        if last and not last.startswith("#") and OPEN_END.search(last):
            return "\x01"
        return ""

    body = COMMENT.sub(comment, body)
    body = re.sub(r"\n\s*\x00\s*\n", "\n", body)
    body = re.sub(r"[ \t]*\n\s*\x01[ \t]*\n(?:[ \t]*\n)*", layout.CONT + "\n", body)
    body = body.replace("\x00", "").replace("\x01", "")
    raw = body.split("\n")
    raw = layout.balance(raw)
    items: list = []
    for line in raw:
        if not plain(line).strip():
            items.append(("b",))
            continue
        head = HEADING.match(line) or (re.match(r"^(#) (.*)$", line) if name in HAS_H1 else None)
        if head:
            level, text = max(len(head[1]), 2), head[2]
            if s.breaks and re.search(s.breaks, plain(text)):
                items.append(("break",))
            for pattern in s.heads:
                text = layout.delete(text, pattern, log, "references in headings")
            text = layout.tidy(re.sub(r"\(\s*\)", "", text).strip(" ,;:=") if text else "")
            if text.count("(") > text.count(")"):
                text += ")"
            items.append(("h", level, text) if text else ("soft",))
            continue
        marked = s.marked and line.endswith("  ")
        line = line.strip()
        if any(re.search(p, plain(line).strip()) for p in s.drop):
            log.remove("folio, side and location lines", line)
            items.append(("soft",))
            continue
        for pattern in s.labels:
            line = layout.delete(line, pattern, log, "line labels")
        for pattern in s.refs:
            line = layout.delete(line, pattern, log, "folio/line/page references")
        if s.midhyphen:
            for pattern in MIDHYPHEN:
                line = layout.delete(line, pattern, log, "line-end hyphen inside a line")
        if line:
            items.append(("l", line, marked))
    # Keep the source's own mark of a verse line (two trailing spaces).
    hard = {layout.tidy(l.strip()) for l in raw if l.endswith("  ")}
    items = [("l", i[1], i[2] or i[1] in hard) if i[0] == "l" else i for i in items]
    # A heading repeated only because a folio or side was named in it is printed once.
    result, last = [], {}
    for item in items:
        if item[0] == "h":
            if last.get("key") == item[1:]:
                log.remove("repeated headings", item[2])
                result.append(("soft",))
                continue
            last["key"] = item[1:]
        result.append(item)
    return result


# ------------------------------------------------------------------ layouts

def units(items):
    """The lines under each heading."""
    heading, lines = None, []
    for item in items:
        if item[0] == "h":
            yield heading, lines
            heading, lines = item, []
        else:
            lines.append(item)
    yield heading, lines


def blocks_of(lines):
    """Lines between blank lines."""
    block = []
    for item in lines:
        if item[0] == "l":
            block.append(item)
        elif block:
            yield block
            block = []
    if block:
        yield block


def lay_ms(items, s: Spec, log, notes: list) -> list:
    """Manuscript lines joined into paragraphs."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        text, parallel, in_parallel = [], [], False

        def flush():
            nonlocal text, parallel
            joined = layout.join(text, log, s.compound)
            pieces = layout.paragraphs(joined) if joined else []
            if parallel:
                # "Rec." goes from the later lines before they are joined, so that a word divided between
                # them is made whole; the other labels go afterwards, where the hyphen joins them
                if re.match(r"Rec\.", plain(parallel[0]).lstrip()):
                    parallel = parallel[:1] + [t for t in (layout.delete(
                        line, r"^Rec\. ?", log, "repeated reading labels") for line in parallel[1:]) if t]
                note = layout.join(parallel, log, s.compound, count=False)
                first = re.match(r"\((?:SK)\)|Lü\.", plain(note))
                if first:
                    label = first[0]
                    head, tail = note[:note.find(label) + len(label)], note[note.find(label) + len(label):]
                    tail = layout.delete(tail, re.escape(label) + " ?", log, "repeated reading labels") or ""
                    note = layout.tidy(f"{head} {tail}")
                notes.append(note)
                mark = f"{NOTE}{len(notes)}{NOTE}"
                if pieces:
                    pieces[-1] += mark
                else:
                    pieces = [mark]
                log.counts["parallel readings moved to footnotes"] += 1
            out.extend(layout.para(p) for p in pieces)
            text, parallel = [], []

        for item in lines:
            if item[0] == "b":
                in_parallel = False
            elif item[0] == "break":
                flush()
            elif item[0] == "soft":
                if not s.continuous and text and not layout.ends_divided(text[-1]):
                    flush()
            elif item[0] == "l":
                line = item[1]
                p = plain(line)
                if s.notes and (re.search(s.notes, p) or (in_parallel and "SK" in s.notes)):
                    parallel.append(line)
                    in_parallel = True
                elif s.keep and re.search(s.keep, p):
                    flush()
                    out.append(layout.para(line))
                else:
                    if "Reu." in p and text and any("Reu." in plain(t) for t in text):
                        line = layout.delete(line, r"\(Reu\.\)", log, "repeated reading labels")
                    text.append(line)
        flush()
    return out


def is_verse(lines: list[str]) -> bool:
    """A block that is verse beyond doubt: half-lines of like length closed by dandas and a double danda."""
    if len(lines) not in (2, 4):
        return False
    texts = [re.sub(r"[○◯◎\s]+$", "", plain(l)) for l in lines]
    if not all(18 <= len(t) <= 80 for t in texts):
        return False
    double = r"(?:\|\||//|॥|ǀǀ|<\|\|>)(?:\s*\(?\d*\)?\s*(?:\|\||//)?)?\**$"
    single = r"(?:\||/|ǀ|\|>|\|\)|\|\])\**$"
    if not re.search(double, texts[-1]):
        return False
    if len(lines) == 2:
        return bool(re.search(single, texts[0])) and not re.search(double, texts[0])
    return (bool(re.search(single, texts[1])) and not re.search(single, texts[0])
            and not re.search(single, texts[2]))


def half_verses(lines: list[str]) -> bool:
    """Two half-verses of like length among other lines: a danda, then a double danda."""
    a, b = (len(plain(l)) for l in lines)
    return is_verse(lines) and min(a, b) >= 35 and min(a, b) >= 0.75 * max(a, b)


def lay_lines(items, s: Spec, log, notes) -> list:
    """One paragraph to a source line; verse keeps its lines."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        for block in blocks_of(lines):
            texts = [i[1] for i in block]
            hard = [i[2] for i in block]
            if is_verse(texts):
                out.append(layout.verse(texts))
                continue
            group, i = [], 0
            while i < len(texts):
                if hard[i] or (group and hard[i - 1]):
                    # verse as the source marks it
                    group.append(texts[i])
                    if not hard[i]:
                        out.append(layout.verse(group))
                        group = []
                    i += 1
                    continue
                if i + 1 < len(texts) and not hard[i + 1] and half_verses(texts[i:i + 2]):
                    out.append(layout.verse(texts[i:i + 2]))
                    i += 2
                    continue
                j = i
                run = [texts[i]]
                while j + 1 < len(texts) and not hard[j + 1] \
                        and (TERMINAL_FREE.search(plain(texts[j]).rstrip()) or layout.CONT in texts[j]) \
                        and not re.match(r"(?:\d{1,3}[A-Za-z]?\.|[a-z]\)|‹|\[Commentary)", plain(texts[j + 1])):
                    j += 1
                    run.append(texts[j])
                joined = layout.join(run, log, s.compound)
                out.extend(layout.para(p) for p in layout.paragraphs(joined))
                i = j + 1
            if group:
                out.append(layout.verse(group))
    return merge_divided(out, log, s)


def merge_divided(blocks, log, s):
    """A paragraph that ends inside a hyphenated word takes the next one."""
    out = []
    for block in blocks:
        if out and block[0] == "p" and out[-1][0] == "p" and layout.ends_divided(out[-1][1]):
            out[-1] = layout.para(layout.join_two(out[-1][1], block[1], log, s.compound))
        else:
            out.append(block)
    return out


def lay_blocks(items, s: Spec, log, notes) -> list:
    """Paragraphs whose printed lines are separated by blank lines."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        for block in blocks_of(lines):
            texts = [i[1] for i in block]
            if is_verse(texts) or (len(block) > 1 and all(i[2] for i in block[:-1])):  # verse as marked
                out.append(layout.verse(texts))
                continue
            group = []
            for text in texts + [None]:
                alone = text is not None and s.keep and re.search(s.keep, plain(text))
                if text is None or alone:
                    if group:
                        out.extend(layout.para(p) for p in layout.paragraphs(layout.join(group, log, s.compound)))
                    group = []
                    if alone:
                        out.append(layout.para(text))
                else:
                    group.append(text)
    return merge_divided(out, log, s)


def lay_stanza_blocks(items, s: Spec, log, notes) -> list:
    """Verse already set line by line, a blank line between stanzas."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        for block in blocks_of(lines):
            texts = [i[1] for i in block]
            if len(texts) == 1:
                out.append(layout.para(texts[0]))
            else:
                out.append(layout.verse(texts))
    return out


def lay_verse(items, s: Spec, log, notes) -> list:
    """Verse lines, a stanza closed by its number or double danda; long lines are prose."""
    end = re.compile(s.end) if s.end else readable.STANZA_END
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        stanza = []

        def flush():
            nonlocal stanza
            if stanza:
                out.append(layout.verse(stanza) if len(stanza) > 1 else layout.para(stanza[0]))
            stanza = []

        for item in lines:
            if item[0] != "l":
                continue
            line = item[1]
            if len(plain(line)) > 110:
                flush()
                out.append(layout.para(line))
                continue
            stanza.append(line)
            if end.search(plain(line).rstrip()):
                flush()
        flush()
    return out


HALF_END = re.compile(r"(?:ǀ|[”\"?.])\s*(?:\(\?\))?$|ǀ[”\"’]?\s*(?:\(\?\))?$")
SPEAKER = re.compile(r"^(?:Verses, Mv|.*(?:āha|āhansuḥ|āhaṃsuḥ|āhu)$|.*(?:samāptaṃ|samāptā|samāpto)$|Padumāvatīye jātakaṃ$)")


def lay_mahavastu(items, s: Spec, log, notes) -> list:
    """Verse printed in short wrapped lines: rejoined to one line a danda, a stanza to a double danda."""
    out = []
    stanza, line = [], []

    def close_line():
        nonlocal line
        if line:
            stanza.append(layout.join(line, log, s.compound))
        line = []

    def close_stanza():
        nonlocal stanza
        close_line()
        if stanza:
            out.append(layout.verse(stanza) if len(stanza) > 1 else layout.para(stanza[0]))
        stanza = []

    for item in items:
        if item[0] == "h":
            close_stanza()
            out.append(item)
        elif item[0] == "b":
            if line and re.search(r"[”\"?.]$", plain(line[-1])):
                close_line()
        elif item[0] == "l":
            text = item[1]
            p = plain(text).strip()
            if SPEAKER.search(p):
                close_stanza()
                out.append(layout.para(text))
                continue
            if re.match(r"^ǀǀ", p) and not line and stanza:
                stanza[-1] = f"{stanza[-1]} {text}"
                close_stanza()
                continue
            line.append(text)
            if HALF_END.search(p):
                close_line()
                if re.search(r"ǀǀ[”\"’]?\s*(?:\(\?\))?$", p):
                    close_stanza()
    close_stanza()
    return out


def lay_nalaka(items, s, log, notes) -> list:
    """Verse lines end in dandas; the prose between them and the verse headings stand alone."""
    out, stanza = [], []

    def flush():
        nonlocal stanza
        if stanza:
            out.append(layout.verse(stanza))
        stanza = []

    for item in items:
        if item[0] == "h":
            flush()
            out.append(item)
        elif item[0] == "l":
            p = plain(item[1]).strip()
            if re.search(r"ǀ[\s”\"]*$", p):
                stanza.append(item[1])
                if re.search(r"ǀǀ[\s”\"]*$", p):
                    flush()
            else:
                flush()
                out.append(layout.para(item[1]))
    flush()
    return out


def verses_by_number(texts: list[str], end: re.Pattern, log, compound=False) -> list:
    """Commentary with verses: the short lines that run up to a verse number are verse."""
    out, prose, short = [], [], []

    def flush_prose():
        nonlocal prose
        if prose:
            out.extend(layout.para(p) for p in layout.paragraphs(layout.join(prose, log, compound)))
        prose = []

    for text in texts:
        p = plain(text).strip()
        if end.search(p) and len(p) <= 75:
            take = short[-3:]
            prose.extend(short[:-3])
            flush_prose()
            out.append(layout.verse(take + [text]) if take else layout.para(text))
            short = []
        elif len(p) <= 60 and not re.search(r"\|\|[\s*○]*$", p):
            short.append(text)
        else:
            prose.extend(short + [text])
            short = []
    prose.extend(short)
    flush_prose()
    return out


ROMAN_END = re.compile(r"(?:\(\s*)?\b[IVXL]+\.\s?\d+[a-d]*(?:\s*\))?[\s*○◎|‹›·⟩]*$")


def lay_commentary(items, s: Spec, log, notes) -> list:
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        for block in blocks_of(lines):
            out.extend(verses_by_number([i[1] for i in block], ROMAN_END, log, s.compound))
    return merge_divided(out, log, s)


def lay_karika(items, s: Spec, log, notes) -> list:
    """The kārikās line by line, a stanza to its number; chapter colophons and remarks apart."""
    out, stanza = [], []

    def flush():
        nonlocal stanza
        if stanza:
            out.append(layout.verse(stanza))
        stanza = []

    for item in items:
        if item[0] == "h":
            flush()
            out.append(item)
        elif item[0] == "l":
            p = plain(item[1])
            if re.search(r"folios? (?:is|are|from)|parīkṣā|to be continued|\(the end\)", p):
                if "parīkṣā" in p and stanza and not ROMAN_END.search(plain(stanza[-1])) \
                        and not stanza[-1].rstrip().endswith(("·", "‹·›")):
                    stanza.append(item[1])
                    continue
                flush()
                out.append(layout.para(item[1]))
                continue
            stanza.append(item[1])
            if ROMAN_END.search(p):
                flush()
        elif item[0] == "b":
            flush()
    flush()
    return out


def lay_yukti(items, s: Spec, log, notes) -> list:
    """Manuscript lines of prose joined; the verse, printed in bold line by line, kept as verse."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        blocks = []
        for block in blocks_of(lines):  # a verse named by its metre ends with the name
            cut = next((k + 1 for k, i in enumerate(block) if plain(i[1]).strip() == "(Vaṃśastha)"), 0)
            blocks.extend(b for b in (block[:cut], block[cut:]) if b)
        for block in blocks:
            texts = [i[1] for i in block]
            meter = texts and plain(texts[-1]).strip() == "(Vaṃśastha)"
            bold = len(texts) in (2, 3, 4) and all(
                t.startswith(OPEN[BOLD]) and t.endswith(SHUT[BOLD]) and len(plain(t)) < 70 for t in texts)
            if meter:
                out.append(layout.verse(texts))
            elif bold:
                out.append(layout.verse(texts))
            else:
                out.extend(layout.para(p) for p in layout.paragraphs(layout.join(texts, log, s.compound)))
    return merge_divided(out, log, s)


def lay_karashima(items, s: Spec, log, notes, name="") -> list:
    """Parallel witnesses under their headings: prose as paragraphs, verse a half-line to a line."""
    number = re.compile(r"(?:\(=\s*\d+\)|(?<![\d.])\d{1,2}(?:<\d>)?|\(\d{1,2}\))\s*(?://|/|•|·|:)?\s*(?://)?$")
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        texts = [i[1] for i in lines if i[0] == "l"]
        wrapped = name.endswith("-vii")
        ends = sum(1 for t in texts if number.search(plain(t)))
        in_verse = ends >= 2 or (ends and all(len(plain(t)) < 130 for t in texts))
        if wrapped:  # the printed page broke long lines: take up the remainders
            joined = []
            for t in texts:
                p = plain(t)
                if joined and len(p) < (30 if in_verse else 0) and not number.search(plain(joined[-1])):
                    joined[-1] = layout.join_two(joined[-1], t, log)
                else:
                    joined.append(t)
            texts = joined
        if not in_verse:
            if wrapped and texts:
                out.extend(layout.para(p) for p in layout.paragraphs(layout.join(texts, log)))
            else:
                for block in blocks_of(lines):
                    out.extend(layout.para(i[1]) for i in block)
            continue
        stanza = []
        for t in texts:
            p = plain(t)
            if len(p) > 160:
                if stanza:
                    out.append(layout.verse(stanza))
                    stanza = []
                out.append(layout.para(t))
                continue
            stanza.append(t)
            if number.search(p):
                out.append(layout.verse(stanza))
                stanza = []
        if stanza:
            out.append(layout.verse(stanza))
    return out


def lay_two_editions(items, s: Spec, log, notes) -> list:
    """A critical edition in verse, then the diplomatic text of the manuscript."""
    cut = next(i for i, item in enumerate(items) if item[0] == "h" and "iplomatic" in item[2])
    head, tail = items[:cut], items[cut:]
    tail = [("l", layout.delete(i[1], NUM_DOT, log, "line labels"), i[2]) if i[0] == "l" else i for i in tail]
    return lay_lines(head, s, log, notes) + lay_ms(tail, spec(s, continuous=True), log, notes)


def lay_jatakamala(items, s: Spec, log, notes) -> list:
    """The manuscript's lines joined, then the critical text: prose, and stanzas closed by their numbers."""
    cut = next(i for i, item in enumerate(items) if item[0] == "h" and "Haribha" in item[2])
    out = lay_ms(items[:cut], spec(s, continuous=True), log, notes)
    out.append(items[cut])
    lines = []
    for item in items[cut + 1:]:
        if item[0] != "l":
            continue
        p = plain(item[1]).strip()
        if lines and (p.startswith("||") or re.search(r"\|\|\s*\d+$", plain(lines[-1]))
                      or re.match(r"^\d+\.\d+ \|\|$", p)):
            lines[-1] = f"{lines[-1]} {item[1]}"
        else:
            lines.append(item[1])
    group = []
    for line in lines:
        group.append(line)
        if re.search(r"\|\|\s*\d*(?:\.\d+)?\s*(?:\|\|)?$", plain(line)):
            prose, stanza = group[:-4], group[-4:]  # four quarters; what precedes them is prose
            if prose:
                out.extend(layout.para(p) for p in layout.paragraphs(layout.join(prose, log)))
            out.append(layout.verse(stanza))
            group = []
    if group:
        out.append(layout.para(layout.join(group, log)))
    return out


def lay_mahakarma6(items, s: Spec, log, notes) -> list:
    """As the other instalments; of the closing extra folio the columns keep their lines, the other side
    is given line by line in the manuscript."""
    cut = next(i for i, item in enumerate(items) if item[0] == "h" and "Brief Communication" in item[2])
    tail = [("l", layout.delete(i[1], r"^\d\s+", log, "line labels"), i[2]) if i[0] == "l" else i
            for i in items[cut:]]
    out = lay_lines(items[:cut], s, log, notes)
    for heading, lines in units(tail):
        if heading and heading[2].startswith("Column"):
            out.extend([heading, layout.verse([i[1] for i in lines if i[0] == "l"])])
        else:
            out.extend(lay_ms(([heading] if heading else []) + lines, s, log, notes))
    return out


def split_at(items, title):
    cut = next(i for i, item in enumerate(items) if item[0] == "h" and title in item[2])
    return items[:cut], items[cut:]


def lay_schoyen_fragments(items, s, log, notes) -> list:
    """Fragments line by line, then the reconstructed text, which is set in its own lines."""
    out, buffer = [], []

    def flush():
        nonlocal buffer
        if buffer:
            out.extend(layout.para(p) for p in layout.paragraphs(layout.join(buffer, log, s.compound)))
        buffer = []

    for item in items:
        if item[0] == "l":
            p = plain(item[1])
            if re.match(r"^(?:SC 2382|Text:)", p):
                flush()
                out.append(layout.para(item[1]))
                continue
            if re.match(r"^SC § ", p):
                flush()
            buffer.append(item[1])
        elif item[0] == "b":  # a blank line ends a fragment or a section of the reconstruction
            flush()
    flush()
    return out


def lay_restoration(items, s, log, notes) -> list:
    """The transliteration line by line, then the restored verses."""
    head, tail = split_at(items, "Restoration")
    out = lay_ms(head, s, log, notes)
    out.append(tail[0])
    stanza = []
    for item in tail[1:]:
        if item[0] != "l":
            continue
        stanza.append(item[1])
        if re.search(r"(?<![.\d])\d{1,2}\s*•?$|\(\d{1,2}$", plain(item[1]).rstrip()):
            out.append(layout.verse(stanza))
            stanza = []
    if stanza:
        out.append(layout.verse(stanza))
    return out


def lay_turfan(items, s, log, notes) -> list:
    """The folio lines joined ("=" divides a word), then the reconstructed verses."""
    head, tail = split_at(items, "Reconstructed")
    head = [("l", i[1][:-1] + "-", i[2]) if i[0] == "l" and i[1].endswith("=") else i for i in head]
    for item in head:
        if item[0] == "l" and item[1].endswith("-"):
            log.add("= read as a line-end hyphen", "")
    out = lay_ms(head, s, log, notes)
    out.append(tail[0])
    return out + lay_verse([i for i in tail[1:]], spec(s, end=r"//\s*\d+\s*//$"), log, notes)


def lay_sambadha(items, s, log, notes) -> list:
    head, tail = split_at(items, "Reconstruction")
    return lay_ms(head, s, log, notes) + lay_lines(tail, s, log, notes)


def lay_sirika(items, s, log, notes) -> list:
    cut = next(i for i, item in enumerate(items) if item[0] == "l" and "Reconstructed verses" in item[1])
    more = next(i for i, item in enumerate(items) if item[0] == "l" and item[1].startswith("Kauśāmbī"))
    return (lay_ms(items[:cut], spec(s, keep=r":$"), log, notes) + [layout.para(items[cut][1])]
            + lay_stanza_blocks(items[cut + 1:more], s, log, notes)
            + lay_ms(items[more:], spec(s, keep=r":$"), log, notes))


def lay_omens(items, s, log, notes) -> list:
    """Verses closed by their numbers; the numbered prose items each a paragraph."""
    out = []
    for heading, lines in units(items):
        if heading:
            out.append(heading)
        group = []

        def flush():
            nonlocal group
            if group:
                numbered = re.match(r"^\d{1,3}\. ", plain(group[0]))
                if numbered:
                    joined = []
                    for t in group:
                        if joined and not re.search(r"(?:/|\d\.|…)\s*$", plain(joined[-1])):
                            joined[-1] = layout.join_two(joined[-1], t, log)
                        else:
                            joined.append(t)
                    group = joined
                out.append(layout.verse(group) if len(group) > 1 else layout.para(group[0]))
            group = []

        for item in lines:
            if item[0] != "l":
                continue
            if re.match(r"^\d{1,3}\. ", plain(item[1])):
                flush()
            group.append(item[1])
            if re.search(r"//\s*\d*$", plain(item[1]).rstrip()):
                flush()
        flush()
    return out


LAYOUTS = {
    "ms": lay_ms, "lines": lay_lines, "blocks": lay_blocks, "stanza-blocks": lay_stanza_blocks,
    "verse": lay_verse, "mahavastu": lay_mahavastu, "nalaka": lay_nalaka, "commentary": lay_commentary,
    "karika": lay_karika, "yukti": lay_yukti, "two-editions": lay_two_editions,
    "jatakamala": lay_jatakamala, "mahakarma6": lay_mahakarma6, "schoyen-fragments": lay_schoyen_fragments,
    "restoration": lay_restoration, "turfan": lay_turfan, "sambadha": lay_sambadha, "sirika": lay_sirika,
    "omens": lay_omens,
}


# ------------------------------------------------------------------ files

def manuscript_headings(body: str, log) -> str:
    """Mahākarmavibhaṅga VI prints two manuscripts in turn, named only in the page comments."""
    state = {"ms": None}

    def comment(match):
        text = match[1]
        extra = re.search(r"Brief Communication: (.*?)\s*(?=$)", text.strip())
        if extra:
            log.remove("page comments", text.replace(extra[0], ""))
            return f"\n## Brief Communication: {extra[1]}\n"
        ms = re.search(r"MS\[[AB]\]: No\. [\d–]+", text)
        if ms and ms[0] != state["ms"]:
            state["ms"] = ms[0]
            log.remove("page comments", text.replace(ms[0], ""))
            return f"\n## {ms[0]}\n"
        return match[0]

    return COMMENT.sub(comment, body)


# ------------------------------------------------------------------ corrections

DATA = Path(__file__).resolve().parent.parent / "data"


def table(name: str) -> dict:
    """The rows of data/<name>.tsv under their file names."""
    rows: dict = {}
    for line in (DATA / f"{name}.tsv").read_text(encoding="utf-8").split("\n")[1:]:
        if line:
            first, *rest = line.split("\t")
            rows.setdefault(first, []).append(rest)
    return rows


SPACES, CORRECTIONS, JOINS, FRONT = (table(n) for n in ("spaces", "corrections", "joins", "front"))


def unescape(text: str) -> str:
    return re.sub(r"\\([\\n])", lambda m: "\n" if m[1] == "n" else "\\", text)


def correct(name: str, body: str) -> str:
    """The as-printed text with the spaces and corrections of data/."""
    places = []
    for op, left, right, occurrence in SPACES.get(name, ()):
        found = [m.start() for m in re.finditer(f"(?={re.escape(left + (' ' if op == '-' else '') + right)})", body)]
        if not found or (len(found) > 1 and not occurrence):
            raise SystemExit(f"{name}: data/spaces.tsv: {left!r} {right!r} found {len(found)} times")
        places.append((found[int(occurrence or 1) - 1] + len(left), op))
    for at, op in sorted(places, reverse=True):
        body = body[:at] + (" " + body[at:] if op == "+" else body[at + 1:])
    for old, new, count in CORRECTIONS.get(name, ()):
        old, new = unescape(old), unescape(new)
        if body.count(old) != int(count):
            raise SystemExit(f"{name}: data/corrections.tsv: {old!r} found {body.count(old)} times, not {count}")
        body = body.replace(old, new)
    return body


def convert(path, front, body, log) -> str:
    name = path.stem
    if name not in SPECS:
        raise SystemExit(f"{name}: add an entry to SPECS for this file")
    s = SPECS[name]
    body = correct(name, body)
    for pattern, sign in s.signs:
        body = re.sub(pattern, sign, body)
    layout.GLUED = {tuple(row) for row in JOINS.get(name, ())}
    if name == "mahakarmavibhanga-part-vi":
        body = manuscript_headings(body, log)
    body = body.strip("\n")
    own_title = None
    if name == "hastini-mahavastu":
        own, body = body.split("\n", 1)
        own_title = own[2:]
    body = read_markup(name, body, s, log)
    items = items_of(name, body, s, log)
    notes: list = []
    lay = LAYOUTS.get(s.mode)
    if s.mode == "karashima":
        blocks = lay_karashima(items, s, log, notes, name)
    else:
        blocks = lay(items, s, log, notes)
    blocks = [(b[0], b[1], b[2].replace(STAR, "*")) if b[0] == "h" else
              (b[0], [l.replace(STAR, "*") for l in b[1]]) if b[0] == "v" else
              (b[0], b[1].replace(STAR, "*")) for b in blocks]
    notes = [n.replace(STAR, "*") for n in notes]
    unused = layout.GLUED - {tuple(t.split(" | ")) for rule, t in log.added if rule == "words joined across a line end"}
    if unused:
        raise SystemExit(f"{name}: data/joins.tsv: not found: {sorted(unused)}")
    front_matter(front, s, name)
    title = readable.escape(own_title or front.get("title"))
    return layout.document(front, title, blocks, notes)


def front_matter(front, s: Spec, name: str):
    front.remove("plain")
    front.rename("edition", "source_edition")
    if front.get("language") is None:
        front.set("language", "sa", after="script")
    if front.get("buddhist") is None and name not in (
            "synonym-lexicon-amarakosa-like-schoyen", "three-brief-dated-inscriptions-hinuber"):
        front.set("buddhist", True, after="language")
    if s.conventions:
        value = front.get("conventions")
        for old, new in s.conventions:
            if old not in value:
                raise ValueError(f"conventions of {front.get('title')}: {old!r} not found")
            value = value.replace(old, new, 1)
        value = re.sub(r"(?:;\s*){2,}", "; ", value)
        value = re.sub(r"\.\s*;\s*", ". ", value)
        front.set("conventions", re.sub(r" {2,}", " ", value).strip(" ;"))
    for key, old, new in FRONT.get(name, ()):
        if old:
            front.replace(key, old, new)
        else:
            front.set(key, new)


def catalogue():
    """CATALOG.md from the files' front matter, in the order it lists them."""
    path = DATA.parent / "CATALOG.md"
    lines = path.read_text(encoding="utf-8").split("\n")
    for i, line in enumerate(lines):
        found = re.search(r"\| \[[^\]]+\]\((texts/[^)]+)\) \|$", line)
        if found:
            front, _ = layout.split_file((DATA.parent / found[1]).read_text(encoding="utf-8"))
            cells = [front.get(k).replace("|", "\\|") for k in ("title", "editor", "source_edition")]
            lines[i] = "| " + " | ".join(cells) + f" | [{Path(found[1]).name}]({found[1]}) |"
    path.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    layout.run(convert, lambda front, body: front.get("plain") == "true")
    catalogue()
