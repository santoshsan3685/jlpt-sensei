#!/usr/bin/env python3
"""Keep secrets and private source material out of edits, commands and commits.

Two uses, one set of rules:
  - PreToolUse hook: reads the hook JSON from stdin. Exit code 2 blocks the tool call and
    shows stderr to Claude. Edit/Write/MultiEdit are checked on `file_path`, Bash on the
    whole command, so any command that mentions a protected path is blocked.
  - CI: `git ls-files | protect_paths.py --check-paths` exits 1 and lists files that must
    not be committed.

Protected, ignoring upper/lower case:
  - env files: `.env`, `.env.local`, `prod.env`, ... (names ending in `.example` are allowed)
  - anything under `data/private/`
  - PDFs (CI only)

Tests: python3 .claude/hooks/test_protect_paths.py
"""

import json
import re
import sys

# A file name containing `.env` as a whole part, so `.environment` and `python-dotenv` don't match.
ENV_NAME = re.compile(r"[\w.-]*\.env(?![a-z0-9_])[\w.-]*", re.IGNORECASE)
PRIVATE_DIR = re.compile(r"(?:^|[^\w.-])data/private(?:/|(?![\w.-]))", re.IGNORECASE)
FORCE_ADD = re.compile(r"git\s+add\s+(-f|--force)")
# JavaScript that reads a setting, e.g. `process.env.API_URL`. Only allowed inside commands.
JS_ENV = re.compile(r"(process|import\.meta)\.env(\.[A-Z][A-Z0-9_]*)?")


def names_env_file(text: str, *, allow_js: bool = False) -> bool:
    for match in ENV_NAME.finditer(text):
        name = match.group().rstrip(".")
        if name.lower().endswith(".example"):
            continue
        if allow_js and JS_ENV.fullmatch(name):
            continue
        return True
    return False


def is_protected(path: str) -> bool:
    return names_env_file(path) or bool(PRIVATE_DIR.search(path))


def is_risky_command(command: str) -> bool:
    return (
        names_env_file(command, allow_js=True)
        or bool(PRIVATE_DIR.search(command))
        or bool(FORCE_ADD.search(command))
    )


def check_paths() -> int:
    # git puts quotes around names with non-ASCII characters.
    paths = [line.strip().strip('"') for line in sys.stdin if line.strip()]
    if not paths:
        print("No file names received, so nothing was checked.")
        return 1
    bad = [path for path in paths if is_protected(path) or path.lower().endswith(".pdf")]
    for path in bad:
        print(f"Must not be committed: {path}")
    return 1 if bad else 0


def run_hook() -> int:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0

    tool = payload.get("tool_name", "")
    tool_input = payload.get("tool_input", {}) or {}

    if tool in ("Edit", "Write", "MultiEdit"):
        path = tool_input.get("file_path", "")
        if is_protected(path):
            print(
                f"Blocked: '{path}' is a protected path (secrets or private source). "
                "Edit it manually if you really need to.",
                file=sys.stderr,
            )
            return 2

    if tool == "Bash" and is_risky_command(tool_input.get("command", "")):
        print(
            "Blocked command: it references a protected path (an env file such as .env or "
            "prod.env, other than .env.example, or data/private/) or force-adds files. "
            "Run it manually if you really need to.",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    sys.exit(check_paths() if "--check-paths" in sys.argv[1:] else run_hook())
