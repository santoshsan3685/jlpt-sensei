"""Load the open content into the database.

    uv run python -m ingest.run [--skip-embeddings]

Safe to re-run whenever content files change: rows are upserted by id, and only new or changed
chunks are sent to Voyage.
"""

import argparse
import sys
from collections import Counter
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.config import REPO_ROOT, get_settings
from app.db.session import get_engine
from app.services.embeddings import USD_PER_MILLION_TOKENS, VoyageEmbedder
from ingest.chunks import build_chunks
from ingest.content import ContentError, load_content
from ingest.store import embed_missing, store_content


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Load the open content into the database.")
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data/open")
    parser.add_argument(
        "--skip-embeddings", action="store_true", help="load everything except the Voyage vectors"
    )
    args = parser.parse_args(argv)

    key = get_settings().voyage_api_key
    if not args.skip_embeddings and not (key and key.get_secret_value()):
        print("VOYAGE_API_KEY is not set. Set it, or pass --skip-embeddings.", file=sys.stderr)
        return 2
    try:
        content = load_content(args.data_dir)
    except (ContentError, ValidationError) as e:
        print(f"Content problems, nothing was written:\n{e}", file=sys.stderr)
        return 1

    chunks = build_chunks(content)
    with Session(get_engine()) as session:
        removed = store_content(session, content, chunks)
        by_type = ", ".join(
            f"{n} {t}" for t, n in sorted(Counter(c["type"] for c in chunks).items())
        )
        mock = sum(q["is_mock"] for q in content.questions)
        print(f"units       {len(content.units)}")
        print(f"items       {len(content.items)}")
        print(f"questions   {len(content.questions)} ({mock} mock)")
        print(f"chunks      {len(chunks)} ({by_type})")
        if removed.questions:
            print(f"retired     {', '.join(removed.questions)} (no longer in the files)")
        if removed.grammar:
            print(f"unlinked    {', '.join(removed.grammar)} (no longer in the files)")
        if args.skip_embeddings:
            print("embeddings  skipped")
        else:
            count, tokens = embed_missing(session, VoyageEmbedder(key.get_secret_value()))
            cost = tokens / 1_000_000 * USD_PER_MILLION_TOKENS
            print(f"embeddings  {count} new or changed, {tokens} tokens")
            print(f"cost        ${cost:.4f} at list price, before the free allowance")
    return 0


if __name__ == "__main__":
    sys.exit(main())
