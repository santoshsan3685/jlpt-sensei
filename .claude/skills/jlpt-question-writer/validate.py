#!/usr/bin/env python3
"""Validate a JSON file of JLPT question items.

Usage: python validate.py items.json [--private-dir data/private/extracted]

Checks: schema shape, 4 distinct options, answer index, explanation, section/format match,
kanji level, banned textbook names, near-duplicate items, and (optionally) n-gram overlap with private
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
# Kanji by level: unofficial, from github.com/davidluzgouveia/kanji-data (MIT), plus 分 in N5.
N5_KANJI = (
    "一二九七人入八十三上下大女山川土千子小中五六円天日月木水火出右四左本白万今午友父"
    "北半外母休先名年気百男見車毎行西何来学金雨国東長前南後食校時高間話電聞語読生書分"
)
N4_KANJI = (
    "力口工夕手文犬正田目立元公切少心方牛止兄冬古台広用世主代写去字早町花赤足不仕会同"
    "多考肉自色体作図売弟社言走近空青音地安有死京夜妹姉店明歩画知室思海茶以夏家紙通強"
    "教理週魚鳥黒住医究者研場朝答買道楽事使始服物屋度待持界発送重起院終習転運開集飲業"
    "漢歌親病別注洋特意味勉旅員動悪族着野風新問銀題館駅料映私帰春昼秋計建英飯曜品急真"
    "堂試借験質貸"
)
ALLOWED_KANJI = {"N5": set(N5_KANJI), "N4": set(N5_KANJI + N4_KANJI)}
# Kept by the owner (2027-01-01): these N5_A items predate this rule, and 上手 is an N5 word.
# Add an id only when the owner approves it.
KANJI_RULE_EXEMPT = {
    *(f"N5_A-{n:03}" for n in (4, 8, 22, 24, 25, 26, 30, 31, 34, 36, 39, 45, 46, 50, 53, 59, 60, 62)),
    "N5_B-007",
}
OVERLAP_N = 8          # character n-gram length for source-copy check
OVERLAP_MAX = 0.35     # max share of an item's n-grams found in private sources
DUP_MAX = 0.8          # max Jaccard similarity between two items' stems


def ngrams(text: str, n: int) -> set[str]:
    t = "".join(text.split())
    return {t[i : i + n] for i in range(max(0, len(t) - n + 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a and b else 0.0


def check_kanji(p: str, item: dict) -> list[str]:
    """Learners must be able to read everything. Only wrong spellings in orthography may go higher."""
    allowed = ALLOWED_KANJI.get(item["level"])
    if allowed is None or item.get("id") in KANJI_RULE_EXEMPT:
        return []
    text = item["stem"] + item.get("passage", "")
    for i, option in enumerate(item["options"]):
        if item["format"] != "orthography" or i == item["answer_index"]:
            text += option
    above = sorted({c for c in text if "一" <= c <= "鿿"} - allowed)
    return [f"{p}: kanji above {item['level']}: {' '.join(above)} (write in hiragana)"] if above else []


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
    errs += check_kanji(p, item)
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
