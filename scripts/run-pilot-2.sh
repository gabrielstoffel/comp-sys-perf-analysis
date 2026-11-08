#!/usr/bin/env bash
# run-pilot-2.sh — pilot of the two NEW harder instances, on the i5.
#
# Why this pilot: the second campaign (run-campaign-2.sh) adds scpb1 and scpd1,
# instances harder than anything in the first campaign, plus CBC 2.8.13. We must
# NOT guess their behaviour. This pilot measures, for both new instances across
# all 12 versions:
#   - do they SOLVE within 300 s, or time out? (sets the campaign time limit)
#   - how NOISY is the solve time (coefficient of variation)? (sets r for them)
#   - do the solutions match the published optima (scpb1 = 69, scpd1 = 60)?
# The campaign's scpd1/scpb1 parameters (reps, time limit) are then chosen FROM
# these numbers, so every choice in the campaign is justified by data — not by
# estimate. This is the pilot-before-campaign order the course asks for.
#
# It runs the real pipeline unmodified: the same .#make-design and .#harness the
# campaign uses. Only the inputs are small (2 instances, few repetitions).
#
# Before running (energy controls, etapa2/10-piloto.md Sec.7):
#   - Turbo Boost OFF in Windows (processor max state 99%, min 100%);
#   - laptop on AC power, other programs closed, machine idle;
#   - clean git tree so the exact code that ran is recorded.
#
# Cost: 2 instances x 12 versions x r=3 = 72 runs. If an instance solves fast
# (like scpc1, a few seconds) this is minutes; if one times out it is at most
# 72 runs x 300 s ~ 6 h for that instance alone, but r=3 keeps even that bounded
# (36 runs x 300 s ~ 3 h per timing-out instance). Expectation: scpb1/scpd1
# are denser than scpc1 (which solved in ~5 s) but should still be minutes, not
# the full limit — that is exactly what the pilot confirms.
#
# Usage:
#   scripts/run-pilot-2.sh                 # the pilot
#   CORES=4 scripts/run-pilot-2.sh         # compile parallelism (default 2)
#
# NIX may hold a wrapper for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-pilot-2.sh

set -euo pipefail

# PRECONDITION: all 12 solver builds must verify first. The new ones
# (CBC 2.8.13, GLPK 4.64, HiGHS 1.6.0) are built/checked by build-cbc-2_8_13.sh
# and build-new-versions.sh — run those before this pilot so a build failure is
# isolated from the measurement. This script's prepare step re-checks all 12.

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# Pilot parameters. Measure the two NEW instances across all 12 current versions,
# with the campaign's seed mode (varying) and candidate time limit (300 s), so
# the CV we measure is the one the campaign will have. r=3 is enough to see
# feasibility and rough noise; the campaign's r is chosen FROM this.
INSTANCES=scpb1,scpd1
REPS=3
TIME_LIMIT=300
SEED_MODE=varying
MASTER_SEED=20261107
ORDER_SEED=20261107
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  prepare-solvers current (build + probe + compiler check of all 12 versions)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/3  generate designs/pilot2.csv (scpb1, scpd1 x 12 versions, r=3, 300 s)"
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot2 \
  --targets current --instances "$INSTANCES" --repetitions "$REPS" \
  --time-limit "$TIME_LIMIT" --seed-mode "$SEED_MODE" \
  --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

say "3/3  run the pilot under the harness (GNU time + external watchdog)"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/pilot2.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "pilot 2 done. Record under data/runs/harness-*/ (runs.csv, raw/, manifest.json)."
echo "    Commit the design (designs/pilot2.*) and the run record, then git pull on dev."
echo "    I will parse it (collect-results) and read off: did scpb1/scpd1 solve in"
echo "    300 s? what is their CV? which gives the campaign its scpd1 reps + limit."
echo "    A feasible_limit is DATA, not a failure — it tells us to treat that"
echo "    instance by gap, like scpnre1."
