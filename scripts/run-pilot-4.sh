#!/usr/bin/env bash
# run-pilot-4.sh — calibrate the stage-3 campaign (campaign 3), on the i5.
#
# What this pilot decides (see etapa3/plano-campanha3.md):
#   1. Difficulty. Which candidate instances put CBC and HiGHS in the 60..600 s
#      window AND still solve. In campaign 2 they solved everything in 1..10 s,
#      which is near the noise floor and cannot show version evolution.
#   2. Censoring. Whether scpd2..5 stay under the 300 s limit for GLPK
#      (scpd1 is ~202 s on the oldest versions).
#   3. Cost. Real seconds per run, to size the four ~15 h sessions.
#   (The between-session variance s_D needs more than one session; it comes
#   from campaign-3 block 1, which then fixes the repetitions of blocks 2..4.)
#
# Three designs, run in this order (cheapest first):
#   pilot4c  GLPK 4.60 and 5.0 (oldest, newest) on the replicate instances of
#            the 2x2 size x density grid: scpa2..4, scpb2..4, scpc2..4, scpd2..5
#            (limit 300 s)                                          ~25 min
#   pilot4a  CBC 2.10.13 and HiGHS 1.15.1 (newest) on scpnre1..5 and the four
#            synthetic instances syn400d07s1, syn400d09s1, syn500d05s1,
#            syn500d07s1 (limit 600 s)                              <= 3 h
#   pilot4b  HiGHS 1.15.1 on scpnrf2..5 (limit 600 s)               <= 40 min
# One repetition each: the pilot only needs "solves? in how long?". A
# feasible_limit result is data (that instance is a gap instance), not a failure.
#
# Before running (energy controls, as every campaign): Turbo Boost OFF in
# Windows, AC power, other programs closed, machine idle, clean git tree.
#
# Usage:
#   scripts/run-pilot-4.sh
#   CORES=4 scripts/run-pilot-4.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/run-pilot-4.sh
#
# Resuming: the harness skips runs already recorded in the same run dir.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
SEED_MODE=varying
MASTER_SEED=20261130
ORDER_SEED=20261130
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

design() {  # name targets instances time_limit
  $NIX "${FEATURES[@]}" run .#make-design -- --name "$1" \
    --targets "$2" --instances "$3" --repetitions 1 \
    --time-limit "$4" --seed-mode "$SEED_MODE" \
    --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"
}

measure() {  # name
  $NIX "${FEATURES[@]}" run .#harness -- --design "designs/$1.csv" \
    --watchdog-grace "$WATCHDOG_GRACE"
}

say "1/4  prepare-solvers (the 12 current builds; all cached after campaign 2)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/4  generate the three designs (commit them before measuring)"
design pilot4c "glpk-4_60,glpk-5_0" \
  "scpa2,scpa3,scpa4,scpb2,scpb3,scpb4,scpc2,scpc3,scpc4,scpd2,scpd3,scpd4,scpd5" 300
design pilot4a "cbc-2_10_13,highs-1_15_1" \
  "scpnre1,scpnre2,scpnre3,scpnre4,scpnre5,syn400d07s1,syn400d09s1,syn500d05s1,syn500d07s1" 600
design pilot4b "highs-1_15_1" "scpnrf2,scpnrf3,scpnrf4,scpnrf5" 600

say "3/4  measure pilot4c (GLPK, 300 s)"
measure pilot4c
say "     measure pilot4a (CBC + HiGHS, 600 s)"
measure pilot4a
say "     measure pilot4b (HiGHS on scpnrf2..5, 600 s)"
measure pilot4b

say "4/4  pilot 4 done. Records under data/runs/harness-*/ (runs.csv, raw/, manifest.json)."
echo "    Commit designs/pilot4*.{csv,json} and the run records, unedited. Then:"
echo "      nix run .#collect-results -- --runs data/runs/harness-<stamp> \\"
echo "          --out data/processed/pilot4<a|b|c>/results.csv"
echo "    Read off, per solver and instance: status, wall_seconds, objective, gap."
echo "    Keep for CBC/HiGHS the instances that solve in ~60..600 s; keep for GLPK"
echo "    those under 300 s."
