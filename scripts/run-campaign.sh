#!/usr/bin/env bash
# run-campaign.sh — generate and run the full measurement campaign, on the i5.
#
# This is the real experiment. It measures how the current versions of GLPK, CBC
# and HiGHS solve the chosen OR-Library Set Covering instances, repeated enough
# times to report a 95% confidence interval. The parameters were fixed from the
# pilot (decisions D1-D6 in specs/decisions/009-parametros-da-campanha.md) —
# READ THAT FILE FIRST to understand why each number is what it is.
#
# Like run-pilot.sh, this runs the real pipeline unmodified: the same
# .#make-design generator and .#harness runner. Only the inputs differ (one full
# design instead of three small pilot designs).
#
# Before running (same controls as the pilot, see etapa2/10-piloto.md §7):
#   - turn Turbo Boost OFF in Windows (processor max state = 99%, min = 100%);
#   - laptop on AC power, other programs closed, do not use the machine;
#   - clean git tree, so the exact code that ran is recorded.
# The harness does NOT enforce the Windows control; it is manual and must be
# noted in the lab notebook (etapa2/caderno.md).
#
# Steps:
#   1. prepare the 9 solver builds (build + probe-solve + compiler check)
#   2. generate designs/campaign.csv (+ .json sidecar) from the fixed parameters
#   3. run it under the harness, writing data/runs/harness-<stamp>/
#
# Usage:
#   scripts/run-campaign.sh                 # the whole campaign
#   CORES=4 scripts/run-campaign.sh         # compile parallelism (default 2, to spare memory)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-campaign.sh
#
# Resuming: the harness skips runs already recorded in the same run directory, so
# if a run is interrupted you can re-run the harness step on the same design to
# continue (see etapa2/11-proximos-passos.md). This script always starts a fresh
# campaign; to resume, re-run only the .#harness line against the existing design.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# Campaign parameters — fixed by the pilot, not guessed here. Each one maps to a
# decision in specs/decisions/009-parametros-da-campanha.md:
#   INSTANCES  -> D5: correctness floor (scp41), two clean timing points
#                 (scpa1, scpc1, same 2% density), one gap instance (scpnre1).
#   REPS       -> D1: r = 20 gives ~+/-7% half-width on the worst cell in ~3.3h.
#   SEED_MODE  -> D2: varying seeds, to measure real algorithmic variability.
#   TIME_LIMIT -> D3: 60 s; scpnre1 is compared by gap, not by time-to-optimum.
#   WATCHDOG_GRACE -> D4: 10 s slack above the solver's own time limit.
INSTANCES=scp41,scpa1,scpc1,scpnre1
REPS=20
SEED_MODE=varying
MASTER_SEED=20261106
ORDER_SEED=20261106
TIME_LIMIT=60
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  prepare-solvers current (build + probe-solve + compiler check of the 9 versions)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/3  generate designs/campaign.csv from the pilot-fixed parameters"
$NIX "${FEATURES[@]}" run .#make-design -- --name campaign \
  --targets current --instances "$INSTANCES" --repetitions "$REPS" \
  --seed-mode "$SEED_MODE" --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED" \
  --time-limit "$TIME_LIMIT"

# Stop here so the generated design can be reviewed and committed BEFORE any
# measurement — the design is an artefact of the study and must be in version
# control before it drives a run (reproducibility chain).
say "    designs/campaign.csv generated. Review and commit it (and campaign.json)"
say "    before measuring, then the harness step below records the runs."

say "3/3  run the campaign under the harness (GNU time + external watchdog)"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/campaign.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "campaign done. Records under data/runs/harness-*/ (runs.csv, raw/, manifest.json, events.jsonl)."
echo "    Commit the design (designs/campaign.*) and the campaign record, unedited."
echo "    A feasible_limit on scpnre1 (and possibly scpc1) is expected data, not a failure (D3)."
echo "    Next: nix run .#collect-results, then extend analysis/ with the T1/F1-F7 figures"
echo "    (etapa2/11-proximos-passos.md Sec. 5)."
