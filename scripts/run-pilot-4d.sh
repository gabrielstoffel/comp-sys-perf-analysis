#!/usr/bin/env bash
# run-pilot-4d.sh — fill the cells pilot 4 did not measure, to pick the COMMON
# instance set of campaign 3, on the i5.
#
# Rule of the study: every solver and every version runs the SAME instances (the
# between-solver comparison needs it). This pilot is therefore ONE design: the
# newest version of each solver (GLPK 5.0, CBC 2.10.13, HiGHS 1.15.1) on one
# common candidate list.
#
# Why: GLPK is ~25x slower than CBC. The common set must sit where GLPK still
# finishes while CBC/HiGHS take tens of seconds. Pilot 4 measured CBC/HiGHS only
# on the hard instances and GLPK only on the grid replicates; this fills the
# matrix. Candidates (pilot 4 already has GLPK on a2..c4 and d5; they are
# re-measured here so all three solvers come from the same session):
#   scpa2..4, scpb2..4, scpc2..4, scpd2..5      limit 300 s
#   scpd2..4 get a longer limit, see below
#   syn400d07s1, syn500d05s1                    limit 1200 s
# Limits depend only on the instance (the same for the three solvers):
#   300 s: scpa2..4, scpb2..4, scpc2..4, scpd5
#   1200 s: scpd2, scpd3, scpd4, syn400d07s1, syn500d05s1
# Worst case: GLPK hits 1200 s on the five long ones (100 min) + ~25 min on the
# 300 s ones; CBC/HiGHS are expected in seconds. 15 instances x 3 solvers = 45 runs.
#
# Before running (energy controls): Turbo Boost OFF in Windows, AC power, other
# programs closed, machine idle, clean git tree.
#
# Usage:
#   scripts/run-pilot-4d.sh
#   CORES=4 scripts/run-pilot-4d.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/run-pilot-4d.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
INSTANCES=scpa2,scpa3,scpa4,scpb2,scpb3,scpb4,scpc2,scpc3,scpc4,scpd2,scpd3,scpd4,scpd5,syn400d07s1,syn500d05s1
TIME_LIMIT=300
TIME_LIMIT_FOR=scpd2=1200,scpd3=1200,scpd4=1200,syn400d07s1=1200,syn500d05s1=1200
MASTER_SEED=20261201
ORDER_SEED=20261201
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/4  prepare-solvers (the 12 current builds; all cached)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/4  generate designs/pilot4d.csv (3 solvers, one common instance list)"
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot4d \
  --targets "glpk-5_0,cbc-2_10_13,highs-1_15_1" --instances "$INSTANCES" \
  --repetitions 1 --time-limit "$TIME_LIMIT" --time-limit-for "$TIME_LIMIT_FOR" \
  --seed-mode varying --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

say "     check: every solver runs the same instances"
(cd etapa2/src && python3 -m pipeline.design.check_common ../../designs/pilot4d.csv)

say "3/4  measure pilot4d"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/pilot4d.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "4/4  pilot 4d done. Records under data/runs/harness-*/."
echo "    Commit designs/pilot4d.{csv,json} and the run record, unedited."
echo "    Looking for instances where GLPK finishes (<~1200 s) and CBC/HiGHS take >= ~30 s."
