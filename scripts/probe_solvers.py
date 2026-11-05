#!/usr/bin/env python3
"""Check that each solver binary runs and reports its expected version.

Usage: probe_solvers.py <flake-attr>=<store-path> ...

Used by `nix flake check` (checks.solver-probes). The set of attributes must be
exactly the targets in solver_targets.TARGETS, so the flake and the harness
cannot drift apart silently.
"""

from __future__ import annotations

import sys
from pathlib import Path

from solver_targets import TARGETS, probe_version


def main(argv: list[str]) -> int:
    paths = dict(arg.split("=", 1) for arg in argv)
    expected = {target.attr for target in TARGETS}
    if set(paths) != expected:
        print(f"flake solvers {sorted(paths)} != harness targets {sorted(expected)}", file=sys.stderr)
        return 1
    failed = False
    for target in TARGETS:
        binary = Path(paths[target.attr]) / "bin" / target.executable
        ok, output = probe_version(target, binary)
        print(f"{'ok  ' if ok else 'FAIL'} {target.attr}: expected banner {target.reported_version}")
        if not ok:
            print(output, file=sys.stderr)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
