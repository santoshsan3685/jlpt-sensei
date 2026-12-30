"""Turn content into search chunks: one per grammar point, word, unit note and explanation."""

import hashlib
from collections import defaultdict
from typing import Any

from app.services.japanese import tokenize
from ingest.content import Content

CHUNK_LEVELS = {"N5", "N4"}  # v1 scope; retrieval never looks above the learner's level

SOURCES = [
    {"id": "curriculum", "title": "JLPT Sensei curriculum", "license": None, "url": None},
    {"id": "units", "title": "JLPT Sensei unit notes", "license": None, "url": None},
    {"id": "questions", "title": "JLPT Sensei question bank", "license": None, "url": None},
]


def _chunk(id: str, type: str, source_id: str, title: str, text: str, **meta: Any) -> dict:
    return {
        "id": id,
        "type": type,
        "source_id": source_id,
        "title": title,
        "text": text,
        "content_hash": hashlib.sha256(f"{title}\n{text}".encode()).hexdigest(),
        "tokens": tokenize(text),
        "visibility": "public",
        "item_id": None,
        "question_id": None,
        "unit": None,
    } | meta


def _item_text(item: dict[str, Any]) -> str:
    readings = [r for r in (item["kana"], item["romaji"]) if r and r != item["written"]]
    reading = f"（{', '.join(readings)}）" if readings else ""
    lines = [f"{item['written']}{reading}: {item['meaning_en']}"]
    if item["example_ja"]:
        lines.append(f"Example: {item['example_ja']} {item['example_en'] or ''}".rstrip())
    if item["note"]:
        lines.append(item["note"])
    return "\n".join(lines)


def build_chunks(content: Content) -> list[dict[str, Any]]:
    chunks = []
    grammar_by_unit: dict[int, list[dict]] = defaultdict(list)
    for item in content.items:
        if item["level"] not in CHUNK_LEVELS:
            continue
        kind = "grammar" if item["type"] == "grammar" else "word"
        meta = {"item_id": item["id"], "unit": item["unit"], "level": item["level"]}
        source = "units" if item["unit"] else "curriculum"
        chunks.append(
            _chunk(f"{kind}:{item['id']}", kind, source, item["written"], _item_text(item), **meta)
        )
        if item["unit"]:
            grammar_by_unit[item["unit"]].append(item)

    for unit in content.units:
        points = sorted(grammar_by_unit[unit["unit"]], key=lambda i: i["unit_position"])
        lines = [f"Unit {unit['unit']} ({unit['level']}): {unit['title_en']}"]
        if unit["note"]:
            lines.append(unit["note"])
        lines += [f"{p['written']}: {p['meaning_en']}" for p in points]
        title = f"Unit {unit['unit']}: {unit['title_en']}"
        meta = {"unit": unit["unit"], "level": unit["level"]}
        chunks.append(
            _chunk(f"unit:{unit['unit']}", "unit_note", "units", title, "\n".join(lines), **meta)
        )

    for q in content.questions:
        if q["is_mock"]:
            continue  # the tutor must never be able to quote a reserved mock-test question
        text = "\n".join(
            [
                *([q["passage"]] if q["passage"] else []),
                q["stem"],
                f"Answer: {q['options'][q['answer_index']]}",
                q["explanation"],
            ]
        )
        meta = {k: q[k] for k in ("item_id", "unit", "level")} | {"question_id": q["id"]}
        chunks.append(
            _chunk(
                f"question:{q['id']}",
                "explanation",
                "questions",
                f"Question {q['id']}",
                text,
                **meta,
            )
        )
    return chunks
