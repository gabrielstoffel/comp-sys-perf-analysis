#!/usr/bin/env bash
# run-tests.sh — full verification run for the solver pipeline on a machine with
# Nix and binary-cache access (e.g. the i5 campaign machine).
#
# Steps:
#   1. pipeline unit tests (no Nix needed)
#   2. nix flake check            — build the 9 current solvers + catalogue + checks
#   3. prepare-solvers (current)  — build, probe-solve and compiler-verify the 9 current targets
#   4. prepare-solvers (era)      — same for the 4 era targets (built outside flake check,
#                                   decision 004); skipped automatically if the old toolchains
#                                   are not in the binary cache
#   5. summarise each target's status from the manifest
#
# This only verifies that the builds work and carry the right compiler. It does
# NOT run any benchmark measurement.
#
# Usage:
#   ./run-tests.sh                 # all of the above
#   ./run-tests.sh --targets glpk-4_65,cbc-2_10_8,highs-1_9_0   # just these
#   SKIP_ERA=1 ./run-tests.sh      # skip step 4
#   CORES=4 ./run-tests.sh         # compile parallelism (default 2, to spare memory)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" ./run-tests.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

# Nix command (overridable for rootless wrappers) with flakes enabled.
NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
SKIP_ERA=${SKIP_ERA:-0}

# Pass extra args (e.g. --targets ...) straight through to prepare-solvers.
PREPARE_ARGS=("$@")

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

# --- 1. unit tests ----------------------------------------------------------
say "1/5  pipeline unit tests"
( cd etapa2/src && python3 -m unittest discover -s tests -v )

# --- 2. flake check ---------------------------------------------------------
say "2/5  nix flake check (9 current solver builds, catalogue, pipeline checks)"
$NIX "${FEATURES[@]}" flake check --print-build-logs

# --- 3. prepare current -----------------------------------------------------
if [ ${#PREPARE_ARGS[@]} -gt 0 ]; then
  say "3/5  prepare-solvers ${PREPARE_ARGS[*]}"
  $NIX "${FEATURES[@]}" run .#prepare-solvers -- "${PREPARE_ARGS[@]}" --cores "$CORES"
else
  say "3/5  prepare-solvers --targets current (build + probe-solve + compiler check)"
  $NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets current --cores "$CORES"

  # --- 4. prepare era -------------------------------------------------------
  if [ "$SKIP_ERA" = "1" ]; then
    say "4/5  era targets skipped (SKIP_ERA=1)"
  else
    say "4/5  prepare-solvers --targets era (era compiler builds; needs cache.nixos.org)"
    say "     building era packages first (not part of flake check)"
    $NIX "${FEATURES[@]}" build --print-build-logs \
      .#glpk-4_60-era .#glpk-5_0-era .#cbc-2_9_10-era .#highs-1_2_2-era || {
        echo "era builds unavailable from the cache on this machine; skipping era probe." >&2
        SKIP_ERA=1
      }
    [ "$SKIP_ERA" = "1" ] || \
      $NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets era --cores "$CORES"
  fi
fi

# --- 5. summary -------------------------------------------------------------
say "5/5  summary of the latest preparation record(s)"
latest=$(ls -dt data/runs/prepare-* 2>/dev/null | head -1 || true)
if [ -n "$latest" ] && [ -f "$latest/manifest.json" ]; then
  echo "record: $latest"
  python3 - "$latest/manifest.json" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
print(f"status: {m['status']}  selection: {m['selection']}")
print(f"{'attr':20} {'status':10} {'probe':6} {'compiler':9} expected->found")
for t in m["targets"]:
    probe = t.get("probe") or {}
    comp = t.get("compiler") or {}
    found = ",".join(sorted({v for vs in (comp.get('found') or {}).values() for v in vs})) or "-"
    print(f"{t['attr']:20} {t['status']:10} "
          f"{'ok' if probe.get('ok') else '-':6} "
          f"{'ok' if comp.get('ok') else '-':9} "
          f"{comp.get('expected','-')}->{found}")
PY
else
  echo "no preparation record found under data/runs/prepare-*"
fi

say "done. Every target should read 'ready' with probe ok and compiler ok."
