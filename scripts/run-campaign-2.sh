#!/usr/bin/env bash
# run-campaign-2.sh — the second (improved) measurement campaign, on the i5.
#
# Why a second campaign: the first one found almost no version evolution, and
# we diagnosed two reasons (see the review in specs/decisions/008 and etapa2/
# 09-resultados.md): (1) the CBC version window was too short (only the 2.9->2.10
# minor line), and (2) the instances were too easy (solve in seconds, so version
# differences never show). This campaign fixes both:
#   - adds CBC 2.8.13 (2015) -> CBC now spans ~2015..2026 (specs/fixes/009);
#   - adds scpd1 (400x4000, 5% density, published optimum 60), a harder
#     "solvable-but-slow" instance where evolution in solve TIME can appear;
#   - keeps scpb1 as a second mid-density point.
#
# Timeout + repetition choice — SET FROM PILOT 2 (run-pilot-2.sh,
# analysis/etapa2-pilot2.ipynb, decision 009 D7). The pilot measured both new
# instances across all 12 versions:
#   - scpb1 solves fast (1-13 s/run) and cheap  -> timing instance, r=20.
#   - scpd1 solves but slow (GLPK ~200 s, max 232 s < 300 s) and CARRIES the
#     evolution signal (GLPK 4.64->4.65 halves from ~204 s to ~108 s, invisible
#     on the easy scpa1). Timing instance; r=10 (the 2x GLPK signal dwarfs its
#     ~8% CV, so r=10 resolves it in ~2 h; r=20 would be ~4 h for little gain).
#   - Both hit the published optima (scpb1=69, scpd1=60); neither times out, so
#     neither is a gap instance.
#   - scpnre1 unchanged: 60 s, r=5 (gap instance, comparable to campaign 1).
# Easy/timing instances (scp41, scpa1, scpb1, scpc1): 300 s guardrail, r=20.
# Estimated total ~4.2 h (pilot-measured per-run times x the r below).
#
# This runs the real pipeline unmodified: same .#make-design and .#harness.
#
# Before running (energy controls, as every campaign, etapa2/10-piloto.md Sec.7):
#   - Turbo Boost OFF in Windows (processor max state 99%, min 100%);
#   - laptop on AC power, other programs closed, machine idle;
#   - clean git tree so the exact code that ran is recorded.
#
# Usage:
#   scripts/run-campaign-2.sh                 # the whole campaign
#   CORES=4 scripts/run-campaign-2.sh         # compile parallelism (default 2)
#
# NIX may hold a wrapper for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/run-campaign-2.sh
#
# Resuming: the harness skips runs already recorded in the same run dir, so an
# interrupted run can be continued by re-running only the .#harness line against
# the generated design.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# Campaign parameters. 12 versions, 4 per solver (--targets current; CBC 2.8.13, GLPK 4.64, HiGHS 1.6.0 added).
INSTANCES=scp41,scpa1,scpb1,scpc1,scpd1,scpnre1
REPS=20                                  # default: the easy/timing instances
REPS_FOR=scpd1=10,scpnre1=5              # scpd1 slow+carries signal: r=10; scpnre1 gap: r=5
TIME_LIMIT=300                           # default guardrail (easy + scpd1)
TIME_LIMIT_FOR=scpnre1=60                # scpnre1 kept at 60 s (comparable to campaign 1)
SEED_MODE=varying
MASTER_SEED=20261107
ORDER_SEED=20261107
WATCHDOG_GRACE=10

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  prepare-solvers current (build + probe + compiler check of all 12 versions)"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

say "2/3  generate designs/campaign2.csv from the fixed parameters"
$NIX "${FEATURES[@]}" run .#make-design -- --name campaign2 \
  --targets current --instances "$INSTANCES" \
  --repetitions "$REPS" --repetitions-for "$REPS_FOR" \
  --time-limit "$TIME_LIMIT" --time-limit-for "$TIME_LIMIT_FOR" \
  --seed-mode "$SEED_MODE" --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

# Stop point: review and commit the generated design BEFORE measuring (the design
# is a study artefact and belongs in version control before it drives a run).
say "    designs/campaign2.csv generated. Review it, then the harness step records the runs."

say "3/3  run the campaign under the harness (GNU time + external watchdog)"
$NIX "${FEATURES[@]}" run .#harness -- --design "designs/campaign2.csv" \
  --watchdog-grace "$WATCHDOG_GRACE"

say "campaign 2 done. Records under data/runs/harness-*/ (runs.csv, raw/, manifest.json)."
echo "    Commit the design (designs/campaign2.*) and the campaign record, unedited."
echo "    scpnre1 (and maybe scpd1) feasible_limit is expected data, not a failure."
echo "    Next: nix run .#collect-results -- --runs data/runs/harness-<stamp> \\"
echo "          --out data/processed/campaign2/results.csv  (then extend the notebook)."
