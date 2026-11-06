"""Provenance of the measuring instrument: which code and inputs a run used.

The solver binaries are identified by Nix store paths, but the harness (parsing,
classification, verification) and its inputs are part of the instrument too.
They run from the checkout, so an uncommitted edit would change results without
changing any store path. This module records the exact state and lets the
harness refuse to measure with uncommitted instrument changes.
See specs/features/005-clean-tree-guard.md.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

# Paths whose content can change what a run measures or how it is classified.
# Edits elsewhere (docs, slides, data/runs/) do not block a run.
INSTRUMENT_PATHS = ["scripts", "tests", "flake.nix", "flake.lock", "data/raw", "data/expected", "data/processed"]
ALLOW_DIRTY_VARIABLE = "ALLOW_DIRTY"


def _git(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", *args], cwd=root, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def instrument_sha256(root: Path) -> str:
    """Hash of every file under INSTRUMENT_PATHS (relative path + content), sorted."""
    digest = hashlib.sha256()
    for entry in INSTRUMENT_PATHS:
        base = root / entry
        files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file()) if base.exists() else []
        for path in files:
            if "__pycache__" in path.parts:
                continue
            digest.update(str(path.relative_to(root)).encode() + b"\0")
            digest.update(path.read_bytes())
            digest.update(b"\0")
    return digest.hexdigest()


def tree_state(root: Path) -> dict[str, object]:
    status = _git(root, "status", "--porcelain", "--untracked-files=all")
    instrument_status = _git(root, "status", "--porcelain", "--untracked-files=all", "--", *INSTRUMENT_PATHS)
    instrument_changes = [line for line in (instrument_status or "").splitlines()
                          if line.strip() and "__pycache__" not in line]
    return {
        "commit": (_git(root, "rev-parse", "HEAD") or "").strip() or None,
        "flake_rev": os.environ.get("PROJECT_FLAKE_REV"),
        "git_status": status.splitlines() if status is not None else None,
        "instrument_changes": instrument_changes,
        "instrument_clean": status is not None and not instrument_changes,
        "instrument_sha256": instrument_sha256(root),
        "allow_dirty": os.environ.get(ALLOW_DIRTY_VARIABLE, "0").lower() in {"1", "true", "yes"},
    }


def require_clean(state: dict[str, object], program: str) -> str | None:
    """Return an error message if the instrument has uncommitted changes and they are not allowed."""
    if state["instrument_clean"] or state["allow_dirty"]:
        return None
    if state["git_status"] is None:
        reason = "not a git checkout (or git unavailable), so the code version cannot be recorded"
    else:
        reason = "uncommitted changes in instrument files:\n  " + "\n  ".join(state["instrument_changes"])
    return (f"{program}: refusing to run: {reason}\n"
            f"Commit the changes, or set {ALLOW_DIRTY_VARIABLE}=1 for a development run "
            f"(recorded as dirty in manifest.json).")
