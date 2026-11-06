#!/usr/bin/env bash
# run-tests.sh — verify that every solver version in the harness subset compiles
# and works, on a machine with Nix and binary-cache access (the i5).
#
# The harness subset is the 9 current-toolchain builds of the Etapa 2 pilot
# (specs/decisions/008-version-selection.md): 3 versions per solver.
#   GLPK  4.60, 4.65, 5.0
#   CBC   2.9.10, 2.10.8, 2.10.13
#   HiGHS 1.2.2, 1.9.0, 1.15.1
# We added 4.65 / 2.10.8 / 1.9.0 and need to confirm the new versions build.
#
# Steps:
#   1. nix flake check              — compile the 9 builds + catalogue + checks
#   2. nix run .#prepare-solvers    — the harness's own preparation code builds
#                                     each target, solves a probe model, and
#                                     verifies the binary's compiler, writing a
#                                     manifest under data/runs/prepare-<stamp>/
#
# Build/verify only; no benchmark measurement. Era builds are out of scope here
# (secondary toolchain study, decision 004); use `--targets era` by hand for those.
#
# Usage:
#   ./run-tests.sh                 # all 9 current builds
#   ./run-tests.sh --targets glpk-4_65,cbc-2_10_8,highs-1_9_0   # just the new ones
#   CORES=4 ./run-tests.sh         # compile parallelism (default 2, to spare memory)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" ./run-tests.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# Which targets prepare-solvers verifies; default is the 9 current builds.
TARGETS=("--targets" "current")
if [ $# -gt 0 ]; then
  TARGETS=("$@")
fi

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/2  nix flake check (compile the 9 current solver builds + catalogue + checks)"
$NIX "${FEATURES[@]}" flake check --print-build-logs

say "2/2  prepare-solvers ${TARGETS[*]} (harness code: build + probe-solve + compiler check)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- "${TARGETS[@]}" --cores "$CORES"

say "done. Check the manifest: data/runs/prepare-*/manifest.json (every target should be 'ready')."
