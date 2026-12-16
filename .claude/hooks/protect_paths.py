#!/usr/bin/env python3
"""PreToolUse hook: block edits/commands that would expose secrets or private source material.

Reads the hook JSON from stdin. Exit code 2 blocks the tool call and shows stderr to Claude.

Protected:
  - `.env` and `.env.*` files anywhere (`.env.example` is allowed)
  - anything under `data/private/`

Edit/Write/MultiEdit are checked on `file_path`. Bash is checked on the whole command
string, so any command that mentions a protected path is blocked (cat, head, grep, cp, ...).
"""

import json
import re
import sys

# `.env` as a path component, optionally followed by `.something`, but not `.env.example`.
# Not preceded by a word char, `.` or `-` (so `python-dotenv`, `foo.env` don't match);
# not followed by a word char or `-` (so `.envrc`, `.environment` don't match).
ENV_FILE = r"(?:^|[^\w.-])\.env(?!\.example(?![\w.-]))(?![\w-])"
PRIVATE_DIR = r"(?:^|[^\w.-])data/private(?:/|(?![\w.-]))"

PROTECTED = [ENV_FILE, PRIVATE_DIR]
RISKY_BASH = [
    *PROTECTED,
    r"git\s+add\s+(-f|--force)",
]

try:
    payload = json.load(sys.stdin)
except Exception:
    sys.exit(0)

tool = payload.get("tool_name", "")
inp = payload.get("tool_input", {}) or {}

if tool in ("Edit", "Write", "MultiEdit"):
    path = inp.get("file_path", "")
    for pat in PROTECTED:
        if re.search(pat, path):
            print(
                f"Blocked: '{path}' is a protected path (secrets or private source). "
                "Edit it manually if you really need to.",
                file=sys.stderr,
            )
            sys.exit(2)

if tool == "Bash":
    cmd = inp.get("command", "")
    for pat in RISKY_BASH:
        if re.search(pat, cmd):
            print(
                "Blocked command: it references a protected path (.env / .env.* other than "
                ".env.example, or data/private/) or force-adds files. "
                "Run it manually if you really need to.",
                file=sys.stderr,
            )
            sys.exit(2)

sys.exit(0)
