#!/usr/bin/env bash
# collect-campaign-3.sh — turn every finished block into its results table.
#
# For each data/runs/harness-*/ whose manifest says it ran a design named
# DESIGN_GLOB (default campaign3-b*), it runs the parser
# (pipeline.analysis.results) and writes
#
#   data/processed/<design name>/results.csv      e.g. data/processed/campaign3-b1/results.csv
#
# which is the path the notebook analysis/06-campaign3 reads. It refuses to
# continue if two run directories belong to the same design (a rerun that was not
# a resume), because the notebook would double-count the block: remove or move the
# one that should not count, and run it again.
#
# Only finished runs (manifest status "completed") are collected; a running or
# interrupted block is reported and skipped.
#
# Usage:
#   scripts/collect-campaign-3.sh
#   DRY_RUN=1 scripts/collect-campaign-3.sh          # only print what it would do
#   DESIGN_GLOB='pilot4*' scripts/collect-campaign-3.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/collect-campaign-3.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
DESIGN_GLOB=${DESIGN_GLOB:-campaign3-b*}
DRY_RUN=${DRY_RUN:-0}

# "<design name>\t<run dir>\t<status>" for every matching run directory.
mapfile -t found < <(python3 - "$DESIGN_GLOB" <<'PY'
import fnmatch, json, sys
from pathlib import Path
pattern = sys.argv[1]
for manifest in sorted(Path("data/runs").glob("harness-*/manifest.json")):
    data = json.loads(manifest.read_text())
    name = Path(data.get("design", "")).stem
    if fnmatch.fnmatch(name, pattern):
        print(f"{name}\t{manifest.parent}\t{data.get('status', '?')}")
PY
)

if [ "${#found[@]}" -eq 0 ]; then
  echo "no run directory found for designs matching '$DESIGN_GLOB'" >&2
  exit 1
fi

# Two directories for one design: stop.
duplicates=$(printf '%s\n' "${found[@]}" | cut -f1 | sort | uniq -d)
if [ -n "$duplicates" ]; then
  echo "ERROR: more than one run directory for: $duplicates" >&2
  printf '%s\n' "${found[@]}" | sort >&2
  echo "Keep only the one that counts (resume with --resume DIR, never start over)." >&2
  exit 1
fi

for line in "${found[@]}"; do
  IFS=$'\t' read -r design dir status <<<"$line"
  out="data/processed/$design/results.csv"
  if [ "$status" != "completed" ]; then
    echo "SKIP  $design: $dir has status '$status' (not completed)"
    continue
  fi
  echo "COLLECT  $design  <-  $dir  ->  $out"
  if [ "$DRY_RUN" = "1" ]; then continue; fi
  mkdir -p "data/processed/$design"
  $NIX "${FEATURES[@]}" run .#collect-results -- --runs "$dir" --out "$out"
done

echo "done. Commit data/processed/ and the run directories, unedited."
