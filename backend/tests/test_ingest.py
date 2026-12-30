import json
from types import SimpleNamespace

import jsonschema
import pytest
from sqlalchemy import func, select, text

from app.config import REPO_ROOT, get_settings
from app.db.models import Chunk, CurriculumItem, Question, Unit
from app.services import embeddings
from app.services.embeddings import Embedded, VoyageEmbedder
from app.services.japanese import tokenize
from ingest import run
from ingest.chunks import build_chunks
from ingest.content import ContentError, load_content
from ingest.store import embed_missing, store_content

ITEM = {"type": "vocab", "kana": "", "meaning_en": "m", "jlpt_level": "N5", "public_ok": "Y"}
UNIT = {
    "id": "U01",
    "unit": 1,
    "level": "N5",
    "title_en": "Pets",
    "grammar": [
        {
            "item_id": "G1",
            "pattern": "〜が",
            "meaning_en": "subject",
            "example_ja": "ねこがいます。",
            "example_en": "There is a cat.",
        }
    ],
}
QUESTION = {
    "id": "Q1",
    "level": "N5",
    "unit": 1,
    "item_id": "G1",
    "section": "grammar",
    "format": "grammar_form",
    "stem": "ねこ（　）います。",
    "options": ["が", "を", "で", "へ"],
    "answer_index": 0,
    "explanation": "が marks what exists.",
}


@pytest.fixture
def data_dir(tmp_path):
    write(tmp_path, "units/units.json", [UNIT])
    write(
        tmp_path,
        "curriculum/public_subset.json",
        [
            ITEM | {"id": "G1", "type": "grammar", "written": "old", "jlpt_level": "N4"},
            ITEM | {"id": "V1", "written": "猫", "kana": "ねこ"},
            ITEM | {"id": "V2", "written": "難語", "jlpt_level": "", "level_estimated": "N1+"},
        ],
    )
    write(tmp_path, "questions/a.questions.json", [QUESTION, QUESTION | {"id": "Q2"}])
    return tmp_path


def write(root, name, rows):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")


def ingest(session, data_dir):
    content = load_content(data_dir)
    return store_content(session, content, build_chunks(content))


class FakeEmbedder:
    model = "fake-1"

    def __init__(self):
        self.seen: list[str] = []

    def embed_documents(self, texts):
        self.seen += texts
        return Embedded([[float(len(t))] * 512 for t in texts], tokens=len(texts))


def test_unit_file_overrides_curriculum_for_shared_grammar(data_dir):
    items = {i["id"]: i for i in load_content(data_dir).items}
    assert (items["G1"]["written"], items["G1"]["level"], items["G1"]["unit"]) == ("〜が", "N5", 1)
    assert items["V1"]["unit"] is None


def test_estimated_level_is_flagged(data_dir):
    items = {i["id"]: i for i in load_content(data_dir).items}
    assert (items["V2"]["level"], items["V2"]["level_estimated"]) == ("N1", True)


def test_all_content_problems_are_reported_together(data_dir):
    bad = [QUESTION, QUESTION, QUESTION | {"id": "Q3", "item_id": "G404", "level": "N4"}]
    write(data_dir, "questions/a.questions.json", bad)
    with pytest.raises(ContentError) as e:
        load_content(data_dir)
    assert "duplicate question id: Q1" in str(e.value)
    assert "Q3: unknown item_id G404" in str(e.value)
    assert "Q3: level N4 but unit 1 is N5" in str(e.value)


def test_rerun_updates_rows_without_duplicating(session, data_dir):
    ingest(session, data_dir)
    write(data_dir, "questions/a.questions.json", [QUESTION | {"explanation": "A new reason."}])
    removed = ingest(session, data_dir)
    assert session.get(Question, "Q1").explanation == "A new reason."
    assert session.scalar(select(func.count()).select_from(Question)) == 2
    assert removed.questions == ["Q2"]
    assert ingest(session, data_dir).questions == []  # reported once, not on every run


def test_new_question_files_are_picked_up(session, data_dir):
    write(data_dir, "questions/b.questions.json", [QUESTION | {"id": "Q9"}])
    ingest(session, data_dir)
    assert session.get(Question, "Q9")


def test_one_chunk_per_item_unit_and_question_within_n5_n4(session, data_dir):
    ingest(session, data_dir)
    assert set(session.scalars(select(Chunk.id))) == {
        "grammar:G1",
        "word:V1",
        "unit:1",
        "question:Q1",
        "question:Q2",
    }


def test_question_reserved_for_mock_loses_its_chunk(session, data_dir):
    ingest(session, data_dir)
    write(data_dir, "questions/a.questions.json", [QUESTION | {"is_mock": True}])
    ingest(session, data_dir)
    assert session.scalars(select(Chunk).where(Chunk.type == "explanation")).all() == []


def test_embeds_only_new_or_changed_chunks(session, data_dir):
    ingest(session, data_dir)
    assert embed_missing(session, FakeEmbedder())[0] == 5

    ingest(session, data_dir)
    unchanged = FakeEmbedder()
    assert embed_missing(session, unchanged) == (0, 0)

    changed = QUESTION | {"explanation": "A new reason."}
    write(data_dir, "questions/a.questions.json", [changed, QUESTION | {"id": "Q2"}])
    ingest(session, data_dir)
    after_edit = FakeEmbedder()
    embed_missing(session, after_edit)
    assert len(after_edit.seen) == 1 and "A new reason." in after_edit.seen[0]


def test_changing_the_model_reembeds_everything(session, data_dir):
    ingest(session, data_dir)
    embed_missing(session, FakeEmbedder())
    other = FakeEmbedder()
    other.model = "fake-2"
    assert embed_missing(session, other)[0] == 5


def test_full_text_search_matches_kanji_from_kana_and_inflections(session, data_dir):
    ingest(session, data_dir)
    stored = text("SELECT id FROM chunks WHERE tokens @@ cast(:q AS tsquery)")
    for query in ("猫", "ねこ"):
        q = " | ".join(f"'{t}'" for t in tokenize(query))
        assert "word:V1" in session.scalars(stored, {"q": q}).all()
    assert tokenize("食べました")[0] == tokenize("食べる")[0]


def test_voyage_request_shape(monkeypatch):
    calls = []

    class Client:
        def __init__(self, **kw): ...

        def contextualized_embed(self, **kw):
            calls.append(kw)
            results = [SimpleNamespace(index=i, embeddings=[[float(i)]]) for i in (1, 0)]
            return SimpleNamespace(results=results, total_tokens=7)

    monkeypatch.setattr(embeddings.voyageai, "Client", Client)
    out = VoyageEmbedder("test-key").embed_documents(["a", "b"])
    assert (out.vectors, out.tokens) == ([[0.0], [1.0]], 7)
    assert calls[0]["inputs"] == [["a"], ["b"]]
    assert (calls[0]["input_type"], calls[0]["output_dimension"]) == ("document", 512)


def test_cli_refuses_to_run_without_a_key(monkeypatch, capsys):
    monkeypatch.delenv("VOYAGE_API_KEY", raising=False)
    get_settings.cache_clear()
    assert run.main([]) == 2
    assert "--skip-embeddings" in capsys.readouterr().err


def test_committed_content_loads_and_matches_schema_json(session):
    data = REPO_ROOT / "data/open"
    schema = json.loads(
        (REPO_ROOT / ".claude/skills/jlpt-question-writer/schema.json").read_text(encoding="utf-8")
    )
    for path in (data / "questions").glob("*.questions.json"):
        for q in json.loads(path.read_text(encoding="utf-8")):
            jsonschema.validate(q, schema)
    ingest(session, data)
    assert session.scalar(select(func.count()).select_from(Unit)) == 50
    placed = (
        select(func.count()).select_from(CurriculumItem).where(CurriculumItem.unit.is_not(None))
    )
    assert session.scalar(placed) == 152
