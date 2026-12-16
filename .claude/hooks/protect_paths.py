#!/usr/bin/env python3
"""PreToolUse hook: block edits/commands that would expose secrets or private source material.

Reads the hook JSON from stdin. Exit code 2 blocks the tool call and shows stderr to Claude.
"""
import json
import re
import sys

PROTECTED = [r"(^|/)\.env($|\.)(?!example)", r"(^|/)data/private/"]
RISKY_BASH = [
    r"git\s+add\s+.*data/private",
    r"git\s+add\s+(-f|--force)",
    r"git\s+add\s+.*\.env(?!\.example)",
    r"cat\s+.*\.env(?!\.example)",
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
            print(f"Blocked: '{path}' is a protected path (secrets or private source). "
                  "Edit it manually if you really need to.", file=sys.stderr)
            sys.exit(2)

if tool == "Bash":
    cmd = inp.get("command", "")
    for pat in RISKY_BASH:
        if re.search(pat, cmd):
            print(f"Blocked command: matches protected pattern '{pat}'. "
                  "Never stage secrets or data/private/.", file=sys.stderr)
            sys.exit(2)

sys.exit(0)
