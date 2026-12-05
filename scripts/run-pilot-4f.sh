#!/usr/bin/env bash
# run-pilot-4f.sh — calibrate the new synthetic instances for campaign 3, on the i5.
#
# Why: the common instance set (same for GLPK, CBC and HiGHS) has few instances
# that are hard for CBC/HiGHS (20 s or more) yet solvable by GLPK. This pilot
# measures four new synthetic instances (400x4000, density 6 %, seeds 1..4;
# see scripts/generate-syn-instances.sh) to find more of them.
#
# One design, one common instance list: the newest version of each solver
# (GLPK 5.0, CBC 2.10.13, HiGHS 1.15.1), the same 600 s limit for all, 1 repetition.
# 4 instances x 3 solvers = 12 runs; worst case 4 x 600 s for GLPK = 40 min, plus
# a few minutes for CBC and HiGHS.
#
# Acceptance rule (fixed before measuring, uses only one version's time, never
# the effect between versions): an instance joins the campaign if GLPK 5.0 finishes
# within 600 s and the solvers that finish agree on the optimum. Old GLPK versions
# are up to about 2x slower, so 600 s for 5.0 leaves them inside a 1200-1500 s limit.
# A feasible_limit result is data (the instance is excluded for censoring), not a failure.
#
# Before running (energy controls): Turbo Boost OFF in Windows, AC power, other
# programs closed, machine idle, clean git tree.
#
# Usage:
#   scripts/run-pilot-4f.sh
#   CORES=4 scripts/run-pilot-4f.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/run-pilot-4f.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
INSTANCES=syn400d06s1,syn400d06s2,syn400d06s3,syn400d06s4
TIME_LIMIT=600
MASTER_SEED=20261205
ORDER_SEED=20261205
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/4  prepare-solvers (the three targets used here)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- \
  --targets "glpk-5_0,cbc-2_10_13,highs-1_15_1" --cores "$CORES"

say "2/4  generate designs/pilot4f.csv (3 solvers, one common instance list)"
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot4f \
  --targets "glpk-5_0,cbc-2_10_13,highs-1_15_1" --instances "$INSTANCES" \
  --repetitions 1 --time-limit "$TIME_LIMIT" \
  --seed-mode varying --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

say "     check: every solver runs the same instances"
(cd etapa2/src && python3 -m pipeline.design.check_common ../../designs/pilot4f.csv)

say "3/4  measure pilot4f"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/pilot4f.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "4/4  pilot 4f done. Records under data/runs/harness-*/."
echo "    Commit designs/pilot4f.{csv,json} and the run record, unedited."
echo "    Keep the instances where GLPK 5.0 finishes within 600 s."
