#!/usr/bin/env bash
# rerun-campaign-3.sh — discard the unfinished record of one block and measure it
# again from the beginning.
#
# When to use it: a block was cut short very early, so little is lost by starting
# over, and a block recorded in a single session is cleaner than one stitched
# together. If most of the block is already done, use scripts/resume-campaign-3.sh.
#
# What it does:
#   1. refuses if a harness is running;
#   2. finds the run directories of this block whose manifest is NOT "completed",
#      and the environment files data/runs/environment-campaign3-b<N>-*;
#   3. refuses if a COMPLETED run of this block exists (set FORCE=1 to override);
#   4. lists what it will delete and asks for confirmation (or use --yes);
#   5. deletes them and starts the block with scripts/run-campaign-3.sh.
#
# The design designs/campaign3-b<N>.csv is regenerated with the same seeds, so it does
# not change.
#
# Usage:
#   scripts/rerun-campaign-3.sh 4
#   scripts/rerun-campaign-3.sh 4 --yes        # no confirmation question
#   DRY_RUN=1 scripts/rerun-campaign-3.sh 4    # only list what it would delete

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

BLOCK=${1:?usage: rerun-campaign-3.sh <block 1-4> [--yes]}
case "$BLOCK" in 1|2|3|4) ;; *) echo "block must be 1, 2, 3 or 4" >&2; exit 2;; esac
ASSUME_YES=0; [ "${2:-}" = "--yes" ] && ASSUME_YES=1
DRY_RUN=${DRY_RUN:-0}
FORCE=${FORCE:-0}
DESIGN="campaign3-b$BLOCK"
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

if pgrep -f -- '-m pipeline\.harness\.run_harness' >/dev/null 2>&1; then
  echo "ERROR: a harness is running. Stop it first (tmux kill-session -t c3)." >&2
  exit 3
fi

# "<status>\t<dir>" for every run directory of this block.
mapfile -t found < <(python3 - "$DESIGN" <<'PY'
import json, sys
from pathlib import Path
design = sys.argv[1]
for manifest in sorted(Path("data/runs").glob("harness-*/manifest.json")):
    data = json.loads(manifest.read_text())
    if Path(data.get("design", "")).stem == design:
        print(f"{data.get('status', '?')}\t{manifest.parent}")
PY
)

unfinished=(); completed=()
for line in "${found[@]:-}"; do
  [ -n "$line" ] || continue
  IFS=$'\t' read -r status dir <<<"$line"
  if [ "$status" = "completed" ]; then completed+=("$dir"); else unfinished+=("$dir"); fi
done

if [ "${#completed[@]}" -gt 0 ] && [ "$FORCE" != "1" ]; then
  echo "ERROR: block $BLOCK already has a COMPLETED run: ${completed[*]}" >&2
  echo "Refusing to delete a finished block. (FORCE=1 overrides; think twice.)" >&2
  exit 4
fi

env_files=()
for f in data/runs/environment-$DESIGN-*; do [ -e "$f" ] && env_files+=("$f"); done

say "block $BLOCK: to delete"
if [ "${#unfinished[@]}" -eq 0 ] && [ "${#env_files[@]}" -eq 0 ]; then
  echo "    nothing recorded for this block."
else
  for d in "${unfinished[@]:-}"; do
    [ -n "$d" ] && echo "    $d  ($(find "$d/raw" -mindepth 2 -maxdepth 2 -name run.json 2>/dev/null | wc -l) runs recorded)"
  done
  for f in "${env_files[@]:-}"; do [ -n "$f" ] && echo "    $f"; done
fi

if [ "$DRY_RUN" = "1" ]; then echo "DRY_RUN: nothing deleted, nothing started."; exit 0; fi

if [ "$ASSUME_YES" != "1" ]; then
  read -r -p "Delete these and measure block $BLOCK from scratch? [y/N] " answer
  [ "$answer" = "y" ] || [ "$answer" = "Y" ] || { echo "aborted."; exit 1; }
fi

for d in "${unfinished[@]:-}"; do
  [ -n "$d" ] || continue
  git rm -r -q --ignore-unmatch -- "$d" 2>/dev/null || true
  rm -rf -- "$d"
done
for f in "${env_files[@]:-}"; do
  [ -n "$f" ] || continue
  git rm -q --ignore-unmatch -- "$f" 2>/dev/null || true
  rm -f -- "$f"
done

say "starting block $BLOCK from scratch"
BLOCK="$BLOCK" exec "$(dirname "$0")/run-campaign-3.sh"
