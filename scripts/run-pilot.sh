#!/usr/bin/env bash
# run-pilot.sh — generate and run the variability pilot, end to end, on the i5.
#
# The pilot measures how much a time measurement varies when we repeat it, so we
# can choose the real experiment's parameters (how many repetitions, which time
# limit, which seed mode, how much watchdog slack) from evidence instead of
# guessing. Full explanation, and the statistics behind it, in
# etapa2/10-piloto.md — READ THAT FIRST.
#
# This runs the real pipeline, unmodified: the same .#make-design generator and
# .#harness runner the full campaign uses. Only the inputs are small.
#
# Before running (see etapa2/10-piloto.md §7):
#   - turn Turbo Boost OFF in Windows (processor max state = 99%, min = 100%);
#   - laptop on AC power, other programs closed, do not use the machine;
#   - commit the generated designs before measuring (clean git tree).
# The current harness does NOT enforce the Windows control; it is manual and must
# be noted in the lab notebook.
#
# Steps:
#   1. prepare the 9 solver builds (build + probe-solve + compiler check)
#   2. generate the three pilot designs into designs/
#   3. run each design with the harness, writing data/runs/harness-<stamp>/
#
# Usage:
#   scripts/run-pilot.sh                 # the whole pilot
#   CORES=4 scripts/run-pilot.sh         # compile parallelism (default 2, to spare memory)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-pilot.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# Pilot parameters. These are the pilot's own settings (r=5 to estimate noise);
# the campaign's r is computed FROM the pilot, it is not set here (decision D1).
INSTANCES_SMALL=scp41,scpa1     # the two cheaper instances, for the time-noise designs
INSTANCE_BIG=scpnre1            # the hard instance, for the gap / overrun design
REPS=5                          # repetitions per cell in the small-instance designs
REPS_BIG=3                      # fewer on the expensive instance
MASTER_SEED=20261106
ORDER_SEED=20261106
TIME_LIMIT=60
WATCHDOG_GRACE=15

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  prepare-solvers current (build + probe-solve + compiler check of the 9 versions)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/3  generate the three pilot designs into designs/"
# pilot-fixed: same seed every repetition -> measures only time noise.
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot-fixed \
  --targets current --instances "$INSTANCES_SMALL" --repetitions "$REPS" \
  --seed-mode fixed --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED" \
  --time-limit "$TIME_LIMIT"
# pilot-varying: seed changes per repetition -> measures algorithmic variability
# too (CBC/HiGHS; GLPK has no seed and its rows stay seedless).
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot-varying \
  --targets current --instances "$INSTANCES_SMALL" --repetitions "$REPS" \
  --seed-mode varying --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED" \
  --time-limit "$TIME_LIMIT"
# pilot-scpnre1: the hard instance, to see gap-at-limit and the CBC overrun (D3, D4).
$NIX "${FEATURES[@]}" run .#make-design -- --name pilot-scpnre1 \
  --targets current --instances "$INSTANCE_BIG" --repetitions "$REPS_BIG" \
  --seed-mode varying --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED" \
  --time-limit "$TIME_LIMIT"

say "3/3  run each design under the harness (GNU time + external watchdog)"
for design in pilot-fixed pilot-varying pilot-scpnre1; do
  say "     harness on designs/$design.csv"
  $NIX "${FEATURES[@]}" run .#harness -- --design "designs/$design.csv" \
    --watchdog-grace "$WATCHDOG_GRACE"
done

say "pilot done. Three campaigns under data/runs/harness-*/ (runs.csv, raw/, manifest.json, events.jsonl)."
echo "    Commit the three designs (designs/pilot-*) and the three campaign records."
echo "    A CBC external_timeout on scpnre1 is expected data, not a failure (decision D4)."
echo "    Next: analyse the pilot to fix the campaign parameters (etapa2/10-piloto.md §9)."
