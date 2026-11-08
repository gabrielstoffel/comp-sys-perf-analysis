#!/usr/bin/env bash
# run-tests.sh — verify that every solver version in the harness subset compiles
# and works, using the pipeline's own harness-preparation code.
#
# The verification is done by `prepare-solvers` (etapa2/src/pipeline/
# prepare_solvers.py + solvers.py) — the same code the measurement harness will
# call to obtain a built, probed, compiler-checked binary for each target. For
# every target it builds the Nix derivation, SOLVES a probe model (optimal
# objective, not just a version banner), and verifies the binary's compiler from
# its ELF .comment. So "do the new versions compile and work?" is answered by the
# harness code itself, not by a generic build.
#
# Harness subset: the 9 current-toolchain builds of the Etapa 2 pilot
# (specs/decisions/008-version-selection.md), 3 versions per solver:
#   GLPK  4.60, 4.65, 5.0
#   CBC   2.9.10, 2.10.8, 2.10.13
#   HiGHS 1.2.2, 1.9.0, 1.15.1
# We added 4.65 / 2.10.8 / 1.9.0; this confirms the new versions build.
#
# Steps:
#   1. pipeline unit tests          — the harness-prep code's own tests
#   2. nix run .#prepare-solvers     — build + probe-solve + compiler-check the 9
#                                      targets; writes data/runs/prepare-<stamp>/
#
# Build/verify only; no benchmark measurement. To measure, run the smoke harness
# with scripts/run-smoke-test.sh (it builds what it needs and writes the logs we
# analyse). Era builds are out of scope here (secondary toolchain study, decision
# 004); check them by hand with `nix run .#prepare-solvers -- --targets era`. The
# catalogue/instance checks live in `nix flake check`; run FLAKE_CHECK=1
# scripts/run-tests.sh to include them.
#
# Usage:
#   scripts/run-tests.sh                 # 9 current builds
#   scripts/run-tests.sh --targets glpk-4_65,cbc-2_10_8,highs-1_9_0   # just the new ones
#   CORES=4 scripts/run-tests.sh         # compile parallelism (default 2, to spare memory)
#   FLAKE_CHECK=1 scripts/run-tests.sh   # also run nix flake check (catalogue + instance checks)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-tests.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
FLAKE_CHECK=${FLAKE_CHECK:-0}

# Which targets prepare-solvers verifies; default is the 9 current builds.
TARGETS=("--targets" "current")
if [ $# -gt 0 ]; then
  TARGETS=("$@")
fi

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/2  pipeline unit tests (the harness-prep code's own tests)"
( cd etapa2/src && python3 -m unittest discover -s tests )

if [ "$FLAKE_CHECK" = "1" ]; then
  say "extra  nix flake check (catalogue integrity + instance-data checks)"
  $NIX "${FEATURES[@]}" flake check --print-build-logs
fi

say "2/2  prepare-solvers ${TARGETS[*]} (harness code: build + probe-solve + compiler check)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- "${TARGETS[@]}" --cores "$CORES"

say "done. Manifest: data/runs/prepare-*/manifest.json — every target should be 'ready'."
