"""Run: python3 .claude/hooks/test_protect_paths.py

Runs the hook the way Claude Code and CI run it, so these tests cover the real behaviour.
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("protect_paths.py")

SECRET_FILES = [
    ".env",
    ".env.local",
    ".env.production.local",
    ".env-prod",
    "prod.env",
    "backend/prod.env",
    "config/my-app.env",
    "prod.env.local",
    "backend/.env",
    ".ENV",  # the same file as .env on a Mac
    "data/private/book.txt",
    "Data/Private/book.txt",
]
SAFE_FILES = [
    ".env.example",
    "backend/.env.example",
    "prod.env.example",
    ".environment",
    "docs/environment.md",
    "backend/app/config.py",
    "python-dotenv.txt",
    "data/open/units/units.json",
    "data/private-notes.md",
]
SAFE_COMMANDS = [
    "uv add python-dotenv",
    "grep -rn 'process.env.NEXT_PUBLIC_API_URL' frontend/lib",
    "grep -rn 'import.meta.env' frontend",
    "cat .env.example",
    "git add backend",
]


def run(payload: dict) -> int:
    done = subprocess.run(
        [sys.executable, HOOK], input=json.dumps(payload), text=True, capture_output=True
    )
    return done.returncode


def tool_blocked(tool: str, **tool_input: str) -> bool:
    return run({"tool_name": tool, "tool_input": tool_input}) == 2


class HookTest(unittest.TestCase):
    def test_secret_files_cannot_be_written(self):
        for path in SECRET_FILES:
            with self.subTest(path=path):
                self.assertTrue(tool_blocked("Write", file_path=f"/repo/{path}"))

    def test_commands_that_name_secret_files_are_blocked(self):
        for path in SECRET_FILES:
            for command in (f"cat {path}", f"git add {path}", f'cp "{path}" /tmp/x', f"wc<{path}"):
                with self.subTest(command=command):
                    self.assertTrue(tool_blocked("Bash", command=command))

    def test_force_add_is_blocked(self):
        self.assertTrue(tool_blocked("Bash", command="git add -f notes.txt"))

    def test_safe_files_and_commands_are_allowed(self):
        for path in SAFE_FILES:
            with self.subTest(path=path):
                self.assertFalse(tool_blocked("Write", file_path=f"/repo/{path}"))
                self.assertFalse(tool_blocked("Bash", command=f"cat {path}"))
        for command in SAFE_COMMANDS:
            with self.subTest(command=command):
                self.assertFalse(tool_blocked("Bash", command=command))


class CommittedFilesTest(unittest.TestCase):
    """The CI side: `git ls-files | protect_paths.py --check-paths`."""

    def check(self, *paths: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, HOOK, "--check-paths"],
            input="\n".join(paths),
            text=True,
            capture_output=True,
        )

    def test_each_secret_file_fails_and_is_named(self):
        for path in [*SECRET_FILES, "docs/textbook.pdf"]:
            with self.subTest(path=path):
                result = self.check("README.md", path)
                self.assertEqual(result.returncode, 1)
                self.assertIn(path, result.stdout)

    def test_safe_files_pass(self):
        self.assertEqual(self.check(*SAFE_FILES).returncode, 0)

    def test_pdf_with_a_japanese_name_fails(self):
        # How `git ls-files` prints such a name: quoted and escaped.
        self.assertEqual(self.check(r'"docs/\346\234\254.pdf"').returncode, 1)

    def test_an_empty_list_fails(self):
        # Otherwise a broken `git ls-files` would look like a pass.
        self.assertEqual(self.check().returncode, 1)


if __name__ == "__main__":
    unittest.main()
