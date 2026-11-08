#!/usr/bin/env bash
# run-smoke-test.sh — run the real measurement pipeline on a small design.
#
# This is not a special test mode: it runs the same .#harness app the full
# campaign uses, on the same code paths, and writes the same artefacts. The only
# thing that is smaller is the input — designs/smoke.csv measures one instance
# across every solver version, so the whole instrument is exercised quickly and
# locally (etapa2/features/003-harness.md §8.1).
#
# designs/smoke.csv: the 9 solver versions of the Etapa 2 subset, each on scp41
# (the smallest OR-Library instance), repetition 1:
#   GLPK 4.60, 4.65, 5.0 / CBC 2.9.10, 2.10.8, 2.10.13 / HiGHS 1.2.2, 1.9.0, 1.15.1.
# A CBC external_timeout is acceptable: it is data, not a failure (plan D4).
#
# Steps:
#   1. nix run .#prepare-solvers  — build + probe-solve + compiler-check the 9
#                                   targets; writes data/runs/prepare-<stamp>/
#   2. nix run .#harness          — measure the 9 cells; writes
#                                   data/runs/harness-<stamp>/ (runs.csv, raw/,
#                                   manifest.json, events.jsonl)
#
# Usage:
#   scripts/run-smoke-test.sh                 # the whole smoke test
#   CORES=4 scripts/run-smoke-test.sh         # compile parallelism (default 2, to spare memory)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-smoke-test.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

DESIGN=designs/smoke.csv
WATCHDOG_GRACE=15

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

# Build and verify the 9 current-toolchain targets the design measures. The
# harness would resolve them anyway, but doing it here gives a clean "ready"
# manifest and fails early if a build is broken.
say "1/2  prepare-solvers current (build + probe-solve + compiler check)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/2  harness on $DESIGN (measure 9 cells under GNU time + watchdog)"
$NIX "${FEATURES[@]}" run .#harness -- --design "$DESIGN" --watchdog-grace "$WATCHDOG_GRACE"

say "smoke done. Campaign: data/runs/harness-*/ — runs.csv, raw/<run_id>/, manifest.json, events.jsonl."
echo "    Every cell should have measurements and preserved raw output."
echo "    A CBC external_timeout is acceptable: it is data, not a failure (plan D4)."
