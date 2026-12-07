#!/usr/bin/env bash
# run-campaign-3.sh — ONE block (session) of the third campaign, on the i5.
#
# Campaign 3 is four blocks. Each block is a complete design: the SAME instances
# for every solver and version, run in its own random order with its own seeds.
# Repetitions per cell: 2 on the light instances, 1 on the eight where GLPK 5.0 takes
# 90 s or more (GLPK noise is ~1 %, so a second run there buys almost nothing and
# costs hours; the replication that counts is across blocks). Blocks go on different days (or at least different
# sessions): repetitions inside a block only reduce noise; the replication that
# the confidence intervals rest on is across blocks and across instances.
#
# Usage (one block per invocation):
#   BLOCK=1 scripts/run-campaign-3.sh
#   BLOCK=2 scripts/run-campaign-3.sh      # another day / session
#   BLOCK=3 ...   BLOCK=4 ...
#   CORES=4 BLOCK=1 scripts/run-campaign-3.sh     # compile parallelism (default 2)
#
# What it does: build/verify the 20 solver targets, generate designs/campaign3-b<N>,
# verify that every solver/version/block runs the same instances (check_common),
# then measure under the harness (GNU time + external watchdog).
#
# Seeds are explicit and derived from the block number:
#   master-seed = SEED_BASE + BLOCK       (solver seeds of CBC/HiGHS)
#   order-seed  = SEED_BASE + 100 + BLOCK (run order)
#
# Instance set, fixed by pilots 4, 4d and 4f (see etapa3/decisoes-pos-piloto4d.md):
# the newest GLPK finishes each one within 600 s (GLPK is the slowest solver, so it
# sets the ceiling). From pilot 4f only syn400d06s4 met that rule (GLPK 5.0: 441 s);
# syn400d06s1..3 were excluded as censored.
#
# Before running (energy controls, as every campaign):
#   - Turbo Boost OFF in Windows (processor max state 99 %, min 100 %);
#   - laptop on AC power, other programs closed, machine idle;
#   - clean git tree, so the exact code that ran is recorded.
#
# Resuming an interrupted block: do NOT run the script again from the start (it would
# generate the design again and open a second run directory). Pass the directory of
# the interrupted run; the harness skips the runs already recorded in it:
#   RESUME=data/runs/harness-<stamp> BLOCK=1 scripts/run-campaign-3.sh
#
# Experimental control: the script records the machine state at the start and at the
# end of the block (scripts/log-environment.sh) and, during the block, one row per
# minute of load, mean CPU frequency and temperature (scripts/sample-environment.sh),
# in data/runs/environment-campaign3-b<N>-*. Commit them with the block.
#
# NIX may hold a wrapper for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" BLOCK=1 scripts/run-campaign-3.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

BLOCK=${BLOCK:?set BLOCK=1..4}
case "$BLOCK" in 1|2|3|4) ;; *) echo "BLOCK must be 1, 2, 3 or 4" >&2; exit 2;; esac

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

# --- campaign parameters (the study's definition; change only with a commit) ---
SEED_BASE=20261210
MASTER_SEED=$((SEED_BASE + BLOCK))
ORDER_SEED=$((SEED_BASE + 100 + BLOCK))
REPS=2
WATCHDOG_GRACE=10

# Common instance list: bridge with campaign 2, grid replicates, medium/high difficulty.
INSTANCES_BRIDGE=scp41,scpa1,scpb1,scpc1,scpd1
INSTANCES_GRID=scpa2,scpb2,scpb3,scpb4,scpc2,scpc3,scpc4
INSTANCES_HARD=scpd2,scpd4,syn400d07s1
INSTANCES_SYN06=syn400d06s4   # accepted by pilot 4f (GLPK 5.0 finished in 441 s)
# One repetition (not REPS) where GLPK 5.0 takes >= 90 s in pilots 4 and 4d.
INSTANCES_ONE_REP=scpd1,scpb2,scpb4,scpc3,scpd2,scpd4,syn400d07s1,syn400d06s4

INSTANCES="$INSTANCES_BRIDGE,$INSTANCES_GRID,$INSTANCES_HARD"
[ -n "$INSTANCES_SYN06" ] && INSTANCES="$INSTANCES,$INSTANCES_SYN06"

REPS_FOR=""
for name in ${INSTANCES_ONE_REP//,/ }; do REPS_FOR="${REPS_FOR:+$REPS_FOR,}$name=1"; done

# Time limits depend only on the instance, never on the solver. 600 s default
# (GLPK 4.57/4.60 are up to ~2x slower than 5.0); 1500 s for the heavy ones.
TIME_LIMIT=600
TIME_LIMIT_FOR="scpd2=1500,scpd4=1500"
if [ -n "$INSTANCES_SYN06" ]; then
  for name in ${INSTANCES_SYN06//,/ }; do TIME_LIMIT_FOR="$TIME_LIMIT_FOR,$name=1500"; done
fi

DESIGN="campaign3-b$BLOCK"
RESUME=${RESUME:-}
ENV_PREFIX="data/runs/environment-$DESIGN"

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

if [ -n "$RESUME" ]; then
  [ -d "$RESUME" ] || { echo "RESUME=$RESUME is not a directory" >&2; exit 2; }
  [ -f "designs/$DESIGN.csv" ] || { echo "designs/$DESIGN.csv not found; cannot resume" >&2; exit 2; }
  say "RESUME: continuing block $BLOCK in $RESUME with the existing designs/$DESIGN.csv"
else
  say "1/4  prepare-solvers current (build + probe + compiler check of all 20 targets)"
  $NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

  say "2/4  generate designs/$DESIGN.csv (block $BLOCK, seeds $MASTER_SEED / $ORDER_SEED)"
  $NIX "${FEATURES[@]}" run .#make-design -- --name "$DESIGN" \
    --targets current --instances "$INSTANCES" \
    --repetitions "$REPS" --repetitions-for "$REPS_FOR" \
    --time-limit "$TIME_LIMIT" --time-limit-for "$TIME_LIMIT_FOR" \
    --seed-mode varying --master-seed "$MASTER_SEED" --order-seed "$ORDER_SEED"

  say "3/4  check: every solver, version and block runs the same instances"
  (cd etapa2/src && python3 -m pipeline.design.check_common ../../designs/campaign3-b*.csv)

  # The design is a study artefact: it is recorded under designs/ and committed
  # together with the run record (the manifest stores the design path and commit).
  say "    designs/$DESIGN.csv generated and checked."
fi

say "4/4  measure block $BLOCK under the harness (GNU time + external watchdog)"
scripts/log-environment.sh "$ENV_PREFIX-start.txt" start || true
scripts/sample-environment.sh "$ENV_PREFIX-samples.csv" 60 &
SAMPLER=$!
trap 'kill "$SAMPLER" 2>/dev/null || true' EXIT

harness_args=(--design "designs/$DESIGN.csv" --watchdog-grace "$WATCHDOG_GRACE")
[ -n "$RESUME" ] && harness_args+=(--resume "$RESUME")
$NIX "${FEATURES[@]}" run .#harness -- "${harness_args[@]}"

kill "$SAMPLER" 2>/dev/null || true
scripts/log-environment.sh "$ENV_PREFIX-end.txt" end || true

say "block $BLOCK done. Records under data/runs/harness-*/ (runs.csv, raw/, manifest.json)"
echo "    and data/runs/environment-$DESIGN-{start,end}.txt and -samples.csv."
echo "    Commit designs/$DESIGN.*, the run record and the environment files, unedited."
echo "    A feasible_limit on a heavy instance for an old GLPK is expected data (censored)."
echo "    Next, after the blocks you want to analyse:  scripts/collect-campaign-3.sh"
