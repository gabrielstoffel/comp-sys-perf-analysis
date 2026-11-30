#!/usr/bin/env bash
# build-campaign3-versions.sh — build and verify the 8 solver versions added for
# campaign 3, on the i5. Run it AFTER any measurement, never during one: the
# compilation uses the CPU and would disturb timings.
#
# New versions (each solver ends with a longer timeline):
#   GLPK  4.57 (2015-11)  4.62 (2017-06)                      -> 6 versions
#   CBC   2.10.5 (2020-03)  2.10.12 (2024-08)                 -> 6 versions
#   HiGHS 1.4.2 (2023-02)  1.7.2 (2024-07)  1.11.0 (2025-06)
#         1.13.1 (2026-02)                                    -> 8 versions
#
# What it does: build + probe-solve + compiler/banner check of the 8 new targets
# only (the other 12 are already built and cached).
#
# Risk, in order: CBC 2.10.5 (older than the nixpkgs recipe; 2.10.8 and 2.10.13
# built with the same override), HiGHS 1.4.2 (`highs --version` may not exist;
# doInstallCheck is already off for it), GLPK 4.57 (older than the versions that
# built so far). If a target fails, drop it or swap it for a neighbour:
#   CBC 2.10.5  -> 2.10.7 (2022-01) or 2.10.3 (2019-06)
#   HiGHS 1.4.2 -> 1.5.3 (2023-05)
#   GLPK 4.57   -> 4.59 (2016-03) or 4.55 (2014-08)
# Failing alone is cheap: prepare-solvers records every target separately.
#
# Usage:
#   scripts/build-campaign3-versions.sh
#   CORES=4 scripts/build-campaign3-versions.sh
# NIX wrapper for rootless setups: NIX="scripts/nix-userns.sh nix" scripts/build-campaign3-versions.sh

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}
NEW=glpk-4_57,glpk-4_62,cbc-2_10_5,cbc-2_10_12,highs-1_4_2,highs-1_7_2,highs-1_11_0,highs-1_13_1

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/2  evaluate the 8 new targets (cheap check the flake is wired right)"
for attr in ${NEW//,/ }; do
  printf '%s ' "$attr"
  $NIX "${FEATURES[@]}" eval --raw ".#solverTargets.${attr}.out_path"
  echo
done

say "2/2  build + probe-solve + compiler/banner check of the 8 new targets"
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets "$NEW" --cores "$CORES"

say "done. If all READY: commit the prepare-* run dir. Then, with every target ready:"
echo "    nix run .#prepare-solvers -- --targets current   (re-checks all 20)"
echo "    On failure: $NIX ${FEATURES[*]} log .#<attr>"
