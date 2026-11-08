#!/usr/bin/env bash
# run-pilot-3.sh — probe HARDER instances that might stress CBC and HiGHS, on the i5.
#
# Why: pilot 2 showed scpd1 is hard for GLPK (~200 s) but CBC and HiGHS still
# solve it in <10 s, so our instances do NOT exercise CBC/HiGHS version
# differences — the same blind spot the first campaign had for them. This pilot
# measures two denser/larger OR-Library instances to find out whether EITHER
# lands in the "CBC/HiGHS take tens of seconds but still SOLVE" sweet spot (a
# timing instance for them), or whether they only tip into "unsolvable in time"
# (a gap instance, like scpnre1). The answer decides whether the campaign can
# test CBC/HiGHS evolution now, or whether that must be stated as an Etapa-3
# limitation. Either outcome is a documented, evidence-based finding.
#
# Candidates (dimensions/density confirmed from the raw files):
#   scpe1   50 x 500,  ~20% density  (Beasley 1987 set E; PUBLISHED optimum) —
#           small but very dense; density, not size, drives B&B difficulty, so
#           it may be hard despite being small.
#   scpnrf1 500 x 5000, ~20% density (NR-F; HEURISTIC optimum only, like
#           scpnre1) — bigger and 2x denser than scpnre1; likely a gap instance,
#           but measuring it tells us where CBC/HiGHS difficulty actually lives.
#
# This runs the real pipeline unmodified. Diagnostic only: r=3, 300 s limit,
# 2 instances x 12 versions = 72 runs. If both solve fast it is minutes; if both
# time out it is at most ~72 x 300 s ~ 6 h (bounded by r=3). A feasible_limit is
# DATA (that instance is gap, not timing), not a failure.
#
# Before running (energy controls, etapa2/10-piloto.md Sec.7): Turbo off in
# Windows, AC power, machine idle, clean git tree.
#
# Usage:
#   scripts/run-pilot-3.sh
#   CORES=4 scripts/run-pilot-3.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/run-pilot-3.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

INSTANCES=scpe1,scpnrf1
REPS=3
TIME_LIMIT=300
SEED_MODE=varying
MASTER_SEED=20261107
ORDER_SEED=20261107
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  prepare-solvers current (re-check the 12 builds; all cached)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/3  generate designs/pilot3.csv (scpe1, scpnrf1 x 12 versions, r=3, 300 s)"
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot3 \
  --targets current --instances "$INSTANCES" --repetitions "$REPS" \
  --time-limit "$TIME_LIMIT" --seed-mode "$SEED_MODE" \
  --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

say "3/3  run the pilot under the harness (GNU time + external watchdog)"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/pilot3.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "pilot 3 done. Commit designs/pilot3.* and the run record, then git pull on dev."
echo "    I will read off, PER SOLVER: does scpe1 / scpnrf1 solve in 300 s, and in"
echo "    how long? If one makes CBC/HiGHS work ~30-120 s AND solve, it joins the"
echo "    campaign as their timing instance. If both only time out for them, we"
echo "    document 'no in-reach instance stresses CBC/HiGHS; deferred to Etapa 3'."
