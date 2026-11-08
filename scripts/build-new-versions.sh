#!/usr/bin/env bash
# build-new-versions.sh — build and verify GLPK 4.64 and HiGHS 1.6.0, on the i5.
#
# These two bring every solver to 4 versions (symmetric), so the "we couldn't
# see evolution" problem is addressed for all three, not just CBC:
#   GLPK  4.60 / 4.64 / 4.65 / 5.0      (4.64 = its full in-scope history now)
#   HiGHS 1.2.2 / 1.6.0 / 1.9.0 / 1.15.1 (1.6.0 fills the 2022->2024 gap)
# (CBC already reached 4 with 2.8.13; specs/decisions/008-version-selection.md.)
#
# Both are LOW build risk, unlike CBC 2.8.13: GLPK 4.64 uses the same
# glpkUpstream path as 4.60/4.65 (which build fine), and HiGHS 1.6.0 uses the
# current nixpkgs recipe like 1.9.0/1.15.1. We still verify them here BEFORE the
# campaign so a surprise is caught cheaply and in isolation.
#
# Must run on the i5 (or any machine with cache.nixos.org reachable): the dev
# machine has no binary cache.
#
# What it does: build + probe-solve + compiler/banner check of the two new
# targets only. (The other 10 are already built/cached.)
#
# Usage:
#   scripts/build-new-versions.sh                 # build and verify both
#   CORES=4 scripts/build-new-versions.sh         # compile parallelism (default 2)
#
# NIX may hold a wrapper for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/build-new-versions.sh
#
# If both are READY: commit flake.lock + the prepare-* run dir and tell me — the
# pilot (run-pilot-2.sh) and campaign (run-campaign-2.sh) then use all 12 via
# `--targets current` automatically. If either FAILS: send the build log; the
# fix is the same shape as the CBC saga (specs/fixes/009), probably a one-liner.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/2  evaluate the two new targets (cheap check the flake is wired right)"
$NIX "${FEATURES[@]}" eval --raw .#solverTargets.glpk-4_64.out_path && echo
$NIX "${FEATURES[@]}" eval --raw .#solverTargets.highs-1_6_0.out_path && echo

say "2/2  build + probe-solve + compiler/banner check of the two new targets"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets glpk-4_64,highs-1_6_0 --cores "$CORES"

say "done. If both READY above: commit flake.lock and the prepare-* run dir, then"
echo "    run the pilot:  scripts/run-pilot-2.sh   (now measures across all 12 versions)."
echo "    On failure:  $NIX ${FEATURES[*]} log .#glpk-4_64   (or .#highs-1_6_0)"
