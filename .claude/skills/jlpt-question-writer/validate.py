#!/usr/bin/env python3
"""Validate a JSON file of JLPT question items.

Usage: python validate.py items.json [--private-dir data/private/extracted]

Checks: schema shape, 4 distinct options, answer index, explanation, section/format match,
banned textbook names, near-duplicate items, and (optionally) n-gram overlap with private
source text so generated items never copy the textbook.
Exit code 0 = pass, 1 = errors found.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LEVELS = {"N5", "N4", "N3", "N2"}
SECTION_FORMATS = {
    "vocabulary": {"context_vocab", "paraphrase"},
    "kanji": {"kanji_reading", "orthography"},
    "grammar": {"grammar_form", "sentence_order"},
    "reading": {"reading_short"},
}
REQUIRED = ["level", "section", "format", "stem", "options", "answer_index", "explanation"]
# Recurring textbook cast/companies — generated content must invent its own.
BANNED_NAMES = ["ミラー", "サントス", "マリア", "ワット", "カリナ", "シュミット", "IMC", "パワー電気", "アップル銀行"]
OVERLAP_N = 8          # character n-gram length for source-copy check
OVERLAP_MAX = 0.35     # max share of an item's n-grams found in private sources
DUP_MAX = 0.8          # max Jaccard similarity between two items' stems


def ngrams(text: str, n: int) -> set[str]:
    t = "".join(text.split())
    return {t[i : i + n] for i in range(max(0, len(t) - n + 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def check_item(i: int, item: dict) -> list[str]:
    errs = []
    p = f"item[{i}]"
    for k in REQUIRED:
        if k not in item:
            errs.append(f"{p}: missing '{k}'")
    if errs:
        return errs
    if item["level"] not in LEVELS:
        errs.append(f"{p}: bad level {item['level']}")
    fmts = SECTION_FORMATS.get(item["section"])
    if fmts is None:
        errs.append(f"{p}: bad section {item['section']}")
    elif item["format"] not in fmts:
        errs.append(f"{p}: format '{item['format']}' not valid for section '{item['section']}'")
    opts = item["options"]
    if not isinstance(opts, list) or len(opts) != 4:
        errs.append(f"{p}: need exactly 4 options")
    elif len({o.strip() for o in opts}) != 4:
        errs.append(f"{p}: options are not distinct")
    if not isinstance(item["answer_index"], int) or not 0 <= item["answer_index"] <= 3:
        errs.append(f"{p}: answer_index must be 0-3")
    if len(item["explanation"].strip()) < 10:
        errs.append(f"{p}: explanation too short")
    if item["format"] == "reading_short" and not item.get("passage"):
        errs.append(f"{p}: reading_short needs a passage")
    blob = json.dumps(item, ensure_ascii=False)
    for name in BANNED_NAMES:
        if name in blob:
            errs.append(f"{p}: contains textbook name '{name}' — invent original names")
    return errs


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--private-dir", default=None,
                    help="folder of extracted private source .txt files for copy detection")
    args = ap.parse_args()

    items = json.loads(Path(args.file).read_text(encoding="utf-8"))
    if isinstance(items, dict):
        items = [items]
    errors: list[str] = []
    for i, it in enumerate(items):
        errors += check_item(i, it)

    stems = [ngrams(it.get("passage", "") + it.get("stem", ""), 3) for it in items]
    for a in range(len(items)):
        for b in range(a + 1, len(items)):
            if jaccard(stems[a], stems[b]) > DUP_MAX:
                errors.append(f"item[{a}] and item[{b}] look like near-duplicates")

    if args.private_dir and Path(args.private_dir).exists():
        source = set()
        for f in Path(args.private_dir).glob("*.txt"):
            source |= ngrams(f.read_text(encoding="utf-8", errors="ignore"), OVERLAP_N)
        for i, it in enumerate(items):
            g = ngrams(it.get("passage", "") + it.get("stem", ""), OVERLAP_N)
            if g and len(g & source) / len(g) > OVERLAP_MAX:
                errors.append(f"item[{i}]: too similar to private source text — rewrite")

    if errors:
        print("\n".join(errors))
        print(f"\nFAIL: {len(errors)} problem(s) in {len(items)} item(s)")
        return 1
    print(f"PASS: {len(items)} item(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
