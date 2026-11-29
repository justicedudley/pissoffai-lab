"""The training pipelines the benchmark replicates. Each pipeline = one extractor + the filter stack a public
dataset runs after it. Library versions are printed by bench.py into the results file.

Stacks (exact settings, and where they are approximations, are listed in lab/README.md):
  fineweb   trafilatura (favor_precision, deduplicate) -> fastText lid.176 en>=0.65 -> Gopher repetition ->
            Gopher quality -> C4 quality (no terminal-punct rule) -> FineWeb quality         (FineWeb, datatrove)
  dclm      resiliparse main_content -> fastText en>=0.65 -> Gopher repetition -> Gopher quality ->
            C4 quality (no terminal-punct rule)                       (DCLM/RefinedWeb-style heuristics, approx.)
  c4        whole-page text (resiliparse main_content=False, like CC WET) -> langdetect en>=0.99 ->
            C4 quality (with terminal-punct rule) -> C4 bad words                             (C4, approx.)
  pilecc    jusText (English stoplist) -> fastText en>=0.65                                    (Pile-CC, approx.)
  nemotron  jusText -> fastText en>=0.65 -> the FineWeb heuristic stack     (Nemotron-CC-style, no classifiers)
  trafilatura-default / trafilatura-recall  trafilatura at default settings / favor_recall (RefinedWeb-style and recall-
            oriented pipelines), then the FineWeb heuristic stack
  reader    readability-lxml (Mozilla Readability port) -> markdownify, no filters  (LLM "reader"/agent path)
  markdown  markdownify of the whole <body>, scripts/styles removed, no filters     (raw HTML-to-markdown path)
  markdown+filters  the same markdown, then fastText + the FineWeb heuristic stack
"""

import os
import re
import warnings

warnings.filterwarnings("ignore")

import fasttext
import justext
import trafilatura
from datatrove.data import Document
from datatrove.pipeline.filters import (
    C4BadWordsFilter,
    C4QualityFilter,
    FineWebQualityFilter,
    GopherQualityFilter,
    GopherRepetitionFilter,
)
from markdownify import markdownify
from readability import Document as ReadabilityDoc
from resiliparse.extract.html2text import extract_plain_text
from resiliparse.parse.html import HTMLTree
from trafilatura.meta import reset_caches

LID_PATH = os.environ.get("PA_LID", "D:/tmp/pissoffai-lab/models/lid.176.bin")
_lid = None


def lang_en_langdetect(text):
    """C4 used langdetect with a 0.99 threshold."""
    from langdetect import DetectorFactory, detect_langs

    DetectorFactory.seed = 0
    try:
        return max((l.prob for l in detect_langs(text[:20000]) if l.lang == "en"), default=0.0)
    except Exception:
        return 0.0


def lang_en(text):
    global _lid
    if _lid is None:
        _lid = fasttext.load_model(LID_PATH)
    labels, scores = _lid.predict(text.replace("\n", " ")[:20000], k=1)
    return float(scores[0]) if labels and labels[0] == "__label__en" else 0.0


# ---- extractors ---------------------------------------------------------------------------------------------


def ex_trafilatura(html):
    reset_caches()  # FineWeb runs each document independently; the dedup cache would leak between pages
    return trafilatura.extract(html, favor_precision=True, include_comments=False, deduplicate=True) or ""


def ex_trafilatura_default(html):
    reset_caches()
    return trafilatura.extract(html, include_comments=False) or ""


def ex_trafilatura_recall(html):
    reset_caches()
    return trafilatura.extract(html, favor_recall=True, include_comments=False) or ""


def ex_resiliparse(html, main=True):
    try:
        return extract_plain_text(HTMLTree.parse(html), main_content=main) or ""
    except Exception:
        return ""


def ex_justext(html):
    try:
        paras = justext.justext(html.encode("utf-8", "replace"), justext.get_stoplist("English"), encoding="utf-8")
    except Exception:
        return ""
    return "\n".join(p.text for p in paras if not p.is_boilerplate)


_STRIP = re.compile(r"<(script|style|noscript|template|svg)\b[\s\S]*?</\1>", re.I)


def ex_readability(html):
    try:
        summary = ReadabilityDoc(html).summary(html_partial=True)
    except Exception:
        return ""
    return _md(summary)


def _md(html):
    text = markdownify(_STRIP.sub(" ", html), heading_style="ATX", strip=["img", "a"])
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def ex_markdown(html):
    m = re.search(r"<body\b[\s\S]*", html, re.I)
    return _md(m.group(0) if m else html)


# ---- filter stacks ------------------------------------------------------------------------------------------

_F = {
    "Gopher repetition": GopherRepetitionFilter(),
    "Gopher quality": GopherQualityFilter(),
    "C4 quality (FineWeb)": C4QualityFilter(filter_no_terminal_punct=False),
    "C4 quality (C4)": C4QualityFilter(),
    "C4 bad words": C4BadWordsFilter(default_language="en"),
    "FineWeb quality": FineWebQualityFilter(),
}


def _apply(name, text):
    """Returns (kept, text_after). C4 quality also rewrites the text (drops lines), like in datatrove."""
    doc = Document(text=text, id="x", metadata={})
    try:
        out = _F[name].filter(doc)
    except Exception as e:  # never hide a crashing filter: count it as a pass and record it
        return True, doc.text, f"error {e}"
    ok = out if isinstance(out, bool) else bool(out[0]) if isinstance(out, tuple) else bool(out)
    reason = out[1] if isinstance(out, tuple) and len(out) > 1 else ""
    return ok, doc.text, reason


PIPELINES = {
    "fineweb": (ex_trafilatura, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)", "FineWeb quality"]),
    "trafilatura-default": (ex_trafilatura_default, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)", "FineWeb quality"]),
    "trafilatura-recall": (ex_trafilatura_recall, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)", "FineWeb quality"]),
    "dclm": (ex_resiliparse, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)"]),
    "c4": (lambda h: ex_resiliparse(h, main=False), ("langdetect", 0.99), ["C4 quality (C4)", "C4 bad words"]),
    "pilecc": (ex_justext, 0.65, []),
    "nemotron": (ex_justext, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)", "FineWeb quality"]),
    "reader": (ex_readability, None, []),
    "markdown": (ex_markdown, None, []),
    "markdown+filters": (ex_markdown, 0.65, ["Gopher repetition", "Gopher quality", "C4 quality (FineWeb)", "FineWeb quality"]),
}


def run_pipeline(name, html):
    """-> dict(text=extracted text, final=text that would enter training ('' if dropped), drop=reason or '')."""
    extract, lang_min, filters = PIPELINES[name]
    text = extract(html).strip()
    res = {"extracted": text, "final": "", "drop": ""}
    if not text:
        res["drop"] = "no text extracted"
        return res
    if lang_min is not None:
        if isinstance(lang_min, tuple):
            score, lang_min = lang_en_langdetect(text), lang_min[1]
        else:
            score = lang_en(text)
        if score < lang_min:
            res["drop"] = f"language ({score:.2f})"
            return res
    cur = text
    for f in filters:
        ok, cur, reason = _apply(f, cur)
        if not ok:
            res["drop"] = f"{f}: {reason}"
            return res
    res["final"] = cur
    return res
