"""Tests for the clean-tree guard (scripts/provenance.py)."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from provenance import require_clean, tree_state  # noqa: E402


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo,
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name)
        git(self.repo, "init", "-q")
        (self.repo / "scripts").mkdir()
        (self.repo / "scripts" / "harness.py").write_text("x = 1\n")
        (self.repo / "README.md").write_text("doc\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "init")

    def tearDown(self):
        self.tmp.cleanup()

    def state(self, allow: str = "0"):
        with mock.patch.dict(os.environ, {"ALLOW_DIRTY": allow}):
            return tree_state(self.repo)

    def test_clean_tree_runs(self):
        state = self.state()
        self.assertTrue(state["instrument_clean"])
        self.assertIsNone(require_clean(state, "t"))

    def test_doc_edits_do_not_block(self):
        (self.repo / "README.md").write_text("changed\n")
        (self.repo / "notes.txt").write_text("new\n")
        self.assertIsNone(require_clean(self.state(), "t"))

    def test_modified_script_blocks(self):
        before = self.state()["instrument_sha256"]
        (self.repo / "scripts" / "harness.py").write_text("x = 2\n")
        state = self.state()
        self.assertFalse(state["instrument_clean"])
        self.assertIn("harness.py", require_clean(state, "t"))
        self.assertNotEqual(before, state["instrument_sha256"])

    def test_untracked_script_blocks(self):
        (self.repo / "scripts" / "extra.py").write_text("pass\n")
        self.assertIsNotNone(require_clean(self.state(), "t"))

    def test_allow_dirty_overrides(self):
        (self.repo / "scripts" / "harness.py").write_text("x = 2\n")
        state = self.state("1")
        self.assertFalse(state["instrument_clean"])
        self.assertIsNone(require_clean(state, "t"))


if __name__ == "__main__":
    unittest.main()
