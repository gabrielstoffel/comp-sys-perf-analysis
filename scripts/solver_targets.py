"""Pinned solver targets and version checks shared by preparation and smoke-test commands.

Each target names the release we intend to measure (``version``) and the version
string the binary prints in its banner (``reported_version``). They differ only
for HiGHS 1.2.2: the upstream ``v1.2.2`` tag did not bump ``HIGHS_VERSION_PATCH``
in ``CMakeLists.txt``, so the binary reports 1.2.1. The source identity is the
locked tarball hash in ``flake.lock``; see specs/fixes/003-highs-1.2.2-version-check.md.
"""

from __future__ import annotations

import re
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Target:
    solver: str            # "GLPK" | "CBC" | "HiGHS"
    version: str           # release under study (flake attribute / tag)
    attr: str              # flake package attribute
    executable: str        # program name under <store path>/bin
    reported_version: str  # version string expected in the binary's banner
    toolchain: str = "current"  # "current" (pinned nixpkgs, GCC 16) or the era nixpkgs release


# Builds with the current pinned nixpkgs (one toolchain for every version).
TARGETS = [
    Target("GLPK", "4.60", "glpk-4_60", "glpsol", "4.60"),
    Target("GLPK", "5.0", "glpk-5_0", "glpsol", "5.0"),
    Target("CBC", "2.9.10", "cbc-2_9_10", "cbc", "2.9.10"),
    Target("CBC", "2.10.13", "cbc-2_10_13", "cbc", "2.10.13"),
    Target("HiGHS", "1.2.2", "highs-1_2_2", "highs", "1.2.1"),
    Target("HiGHS", "1.15.1", "highs-1_15_1", "highs", "1.15.1"),
]

# The same releases built with the compiler and libraries of the stable NixOS
# release current at each solver release (specs/decisions/004-toolchain.md).
# CBC 2.10.13 and HiGHS 1.15.1 (2026) have no separate era build: their era
# toolchain is the current one.
ERA_TARGETS = [
    Target("GLPK", "4.60", "glpk-4_60-era", "glpsol", "4.60", "nixos-16.03 (GCC 5.3.0)"),
    Target("GLPK", "5.0", "glpk-5_0-era", "glpsol", "5.0", "nixos-20.09 (GCC 9.3.0)"),
    Target("CBC", "2.9.10", "cbc-2_9_10-era", "cbc", "2.9.10", "nixos-18.09 (GCC 7.3.0)"),
    Target("HiGHS", "1.2.2", "highs-1_2_2-era", "highs", "1.2.1", "nixos-21.11 (GCC 10.3.0)"),
]


def select_targets(spec: str) -> list[Target]:
    """'current' (default), 'era', 'all', or a comma-separated list of flake attributes."""
    spec = spec.strip() or "current"
    if spec == "current":
        return list(TARGETS)
    if spec == "era":
        return list(ERA_TARGETS)
    if spec == "all":
        return TARGETS + ERA_TARGETS
    by_attr = {target.attr: target for target in TARGETS + ERA_TARGETS}
    wanted = [name.strip() for name in spec.split(",") if name.strip()]
    unknown = [name for name in wanted if name not in by_attr]
    if unknown:
        raise ValueError(f"unknown targets {unknown}; known: {sorted(by_attr)}")
    return [by_attr[name] for name in wanted]

FEATURES = ["nix-command", "flakes"]

# Banners observed in the pinned builds:
#   GLPK 4.60  "GLPSOL: GLPK LP/MIP Solver, v4.60"
#   GLPK 5.0   "GLPSOL--GLPK LP/MIP Solver 5.0"
#   CBC        "Version: 2.10.13"
#   HiGHS 1.2  "Running HiGHS 1.2.1 [date: ...]"
#   HiGHS 1.15 "Running HiGHS 1.15.1 (git hash: n/a)"
BANNER_PATTERNS = {
    "GLPK": r"GLPK LP/MIP Solver,?\s+v?(\d+\.\d+(?:\.\d+)?)",
    "CBC": r"Version:\s*(\d+\.\d+(?:\.\d+)?)",
    "HiGHS": r"(?:Running HiGHS|HiGHS version)\s+(\d+\.\d+\.\d+)",
}

# Minimal binary problem (min x1 + x2, x1 + x2 >= 1). Every target can read it,
# and solving it prints the version banner, which HiGHS 1.2.2 does not offer
# through a --version flag.
PROBE_MPS = """NAME PROBE
ROWS
 N OBJ
 G C1
COLUMNS
 MARKER MARKER INTORG
 X1 OBJ 1 C1 1
 X2 OBJ 1 C1 1
 MARKER MARKER INTEND
RHS
 RHS C1 1
BOUNDS
 BV BND X1
 BV BND X2
ENDATA
"""


def banner_version(solver: str, text: str) -> str | None:
    match = re.search(BANNER_PATTERNS[solver], text)
    return match.group(1) if match else None


def probe_command(target: Target, binary: Path, model: Path, workdir: Path) -> list[str]:
    if target.solver == "GLPK":
        return [str(binary), "--freemps", str(model), "-w", str(workdir / "probe.sol")]
    if target.solver == "CBC":
        return [str(binary), str(model), "-solve", "-quit"]
    return [str(binary), "--solution_file", str(workdir / "probe.sol"), str(model)]


def probe_version(target: Target, binary: Path) -> tuple[bool, str]:
    """Solve the probe model in a temporary directory and check the banner.

    Returns (ok, captured output); the caller stores the output as evidence."""
    with tempfile.TemporaryDirectory(prefix="solver-probe-") as tmp:
        workdir = Path(tmp)
        model = workdir / "probe.mps"
        model.write_text(PROBE_MPS, encoding="ascii")
        result = subprocess.run(
            probe_command(target, binary, model, workdir), cwd=workdir, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60, check=False,
        )
    found = banner_version(target.solver, result.stdout)
    return found == target.reported_version, result.stdout
