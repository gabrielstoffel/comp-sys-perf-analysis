#!/usr/bin/env bash
# resume-campaign-3.sh — continue a block of campaign 3 that was interrupted.
#
# A block can be cut short (WSL restart, closed terminal, power). Never start it
# again from scratch: that would generate a new design and a second run
# directory. This script finds the interrupted block and continues it in place:
# the harness skips every run that already has its run.json and measures the rest
# (a run that was cut in half has no run.json, so it is measured again).
#
# What it does:
#   1. finds the run directory of the unfinished block (manifest status is not
#      "completed" for a design named campaign3-b<N>);
#   2. refuses to go on if a harness is already running;
#   3. keeps the original start-of-block environment snapshot (the resume writes a
#      new one over it);
#   4. calls scripts/run-campaign-3.sh with RESUME=<that directory>;
#   5. checks that every run of the design now has its run.json, and prints the
#      commit commands (or says what is still missing).
#
# Usage:
#   scripts/resume-campaign-3.sh            # the one unfinished block
#   scripts/resume-campaign-3.sh 2          # a specific block
#   DRY_RUN=1 scripts/resume-campaign-3.sh  # only report what it would do
#
# Before running: turbo OFF (Windows power plan: processor max 99 %, min 100 %),
# AC power, no sleep, machine idle. Run it inside tmux so closing the terminal does
# not stop it. NIX and CORES are passed through to run-campaign-3.sh.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

WANTED=${1:-}
DRY_RUN=${DRY_RUN:-0}
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

# "<block>\t<run dir>\t<status>" for every unfinished campaign-3 run directory.
mapfile -t unfinished < <(python3 - "$WANTED" <<'PY'
import json, re, sys
from pathlib import Path
wanted = sys.argv[1]
for manifest in sorted(Path("data/runs").glob("harness-*/manifest.json")):
    data = json.loads(manifest.read_text())
    match = re.fullmatch(r"campaign3-b(\d+)", Path(data.get("design", "")).stem)
    if not match or data.get("status") == "completed":
        continue
    if wanted and match.group(1) != wanted:
        continue
    print(f"{match.group(1)}\t{manifest.parent}\t{data.get('status', '?')}")
PY
)

if [ "${#unfinished[@]}" -eq 0 ]; then
  echo "no unfinished campaign-3 block found${WANTED:+ for block $WANTED}: nothing to resume."
  exit 0
fi
if [ "${#unfinished[@]}" -gt 1 ]; then
  echo "more than one unfinished block; say which one:  scripts/resume-campaign-3.sh <block>" >&2
  printf '  %s\n' "${unfinished[@]}" >&2
  exit 2
fi

IFS=$'\t' read -r BLOCK RUN_DIR STATUS <<<"${unfinished[0]}"
DESIGN="campaign3-b$BLOCK"
ENV_PREFIX="data/runs/environment-$DESIGN"
TOTAL=$(( $(wc -l < "designs/$DESIGN.csv") - 1 ))

count_done() { find "$RUN_DIR/raw" -mindepth 2 -maxdepth 2 -name run.json 2>/dev/null | wc -l; }
DONE_BEFORE=$(count_done)

say "block $BLOCK: $RUN_DIR (status '$STATUS')"
echo "    runs recorded: $DONE_BEFORE of $TOTAL; to measure: $((TOTAL - DONE_BEFORE))"

if pgrep -f -- '-m pipeline\.harness\.run_harness' >/dev/null 2>&1; then
  echo "ERROR: a harness is already running on this machine. Do not start a second one." >&2
  exit 3
fi
[ -n "${TMUX:-}" ] || echo "WARNING: not inside tmux. Closing this terminal would stop the run."

if [ "$DRY_RUN" = "1" ]; then
  echo "DRY_RUN: would run  RESUME=$RUN_DIR BLOCK=$BLOCK scripts/run-campaign-3.sh"
  exit 0
fi

# Keep the original start snapshot: the resume overwrites -start.txt.
if [ -f "$ENV_PREFIX-start.txt" ]; then
  if [ ! -f "$ENV_PREFIX-start-original.txt" ]; then
    cp "$ENV_PREFIX-start.txt" "$ENV_PREFIX-start-original.txt"
  else
    n=1
    while [ -f "$ENV_PREFIX-resume$n-start.txt" ]; do n=$((n + 1)); done
    cp "$ENV_PREFIX-start.txt" "$ENV_PREFIX-resume$n-start.txt"
  fi
fi

say "resuming block $BLOCK"
RESUME="$RUN_DIR" BLOCK="$BLOCK" "$(dirname "$0")/run-campaign-3.sh"

DONE_AFTER=$(count_done)
say "check: $DONE_AFTER of $TOTAL runs have run.json"
if [ "$DONE_AFTER" -ne "$TOTAL" ]; then
  echo "INCOMPLETE: $((TOTAL - DONE_AFTER)) runs are still missing. Run this script again." >&2
  exit 1
fi

echo "block $BLOCK is complete. Commit and push:"
echo "  git add designs/$DESIGN.* $RUN_DIR $ENV_PREFIX-*"
echo "  git commit -m \"campaign 3 block $BLOCK complete\" && git push"
