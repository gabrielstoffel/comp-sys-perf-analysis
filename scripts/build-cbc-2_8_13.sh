#!/usr/bin/env bash
# build-cbc-2_8_13.sh — build and verify the new CBC 2.8.13 target, on the i5.
#
# Step B of the "better results" plan (see specs/decisions/008 and the
# instance/version review): add one genuinely older CBC (2015) so the CBC
# evolution timeline spans real algorithmic change, not just the 2.9->2.10
# minor line that showed no evolution in the first campaign.
#
# CBC 2.8.13 is the RISKY part of the plan: it compiles a 2015 COIN-OR stack
# (CoinUtils 2.9.19, Osi 0.106.10, Clp 1.15.12, Cgl 0.58.11) with a modern GCC.
# The 2.9.x CoinUtils headers use the `register` keyword that C++17 removed, so
# the build forces -std=gnu++11. We build it ALONE first, before wiring it into
# the campaign, so a build failure is isolated and cheap to diagnose.
#
# This must run on the i5 (or any machine with cache.nixos.org reachable): the
# dev machine has no binary cache and would try to compile the toolchain from
# bootstrap.
#
# What it does:
#   1. lock the five new flake inputs (cbc-2_8_13-src + the four COIN-OR libs)
#      into flake.lock, WITHOUT updating anything already locked;
#   2. build + probe-solve + compiler/banner check of cbc-2_8_13 only;
#   3. print the store path and the probe result.
#
# Usage:
#   scripts/build-cbc-2_8_13.sh                 # build and verify
#   CORES=4 scripts/build-cbc-2_8_13.sh         # limit compile parallelism (default 2)
#
# NIX may hold a wrapper command for rootless setups, e.g.
#   NIX="scripts/nix-userns.sh nix" scripts/build-cbc-2_8_13.sh
#
# If it SUCCEEDS: commit flake.lock and tell me — I wire 2.8.13 into the
# campaign, instances and pilot (step B part 2).
# If it FAILS: send me the build log (the command prints how to get it) — the
# likely culprit is the C++ dialect; the fix is a new specs/fixes/ entry.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

NIX=${NIX:-nix}
FEATURES=(--extra-experimental-features "nix-command flakes")
CORES=${CORES:-2}

say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

say "1/3  lock the five new inputs (cbc-2_8_13-src + the 2015 COIN-OR stack)"
# --- adding missing inputs only; does not refresh existing locked entries.
$NIX "${FEATURES[@]}" flake lock \
  --update-input cbc-2_8_13-src \
  --update-input coinutils-2_9_19-src \
  --update-input osi-0_106_10-src \
  --update-input clp-1_15_12-src \
  --update-input cgl-0_58_11-src
echo "    flake.lock now pins CBC 2.8.13 and its era COIN-OR libraries."
echo "    Review the diff before committing: git diff flake.lock"

say "2/3  evaluate the target (cheap check that the flake is wired correctly)"
$NIX "${FEATURES[@]}" eval --raw .#solverTargets.cbc-2_8_13.out_path && echo

say "3/3  build + probe-solve + compiler/banner check of cbc-2_8_13 only"
# prepare-solvers builds the one target, resolves the trivial probe model (must
# give objective 1), and checks the ELF banner reports 2.8.13. On a cache miss
# of the TOOLCHAIN it would skip; here the toolchain is current (GCC 16, cached),
# only CBC+libs compile, so no --allow-toolchain-build is needed.
$NIX "${FEATURES[@]}" run .#prepare-solvers -- --targets cbc-2_8_13 --cores "$CORES"

say "done. If READY above: commit flake.lock and the prepare-* run dir, then ping me."
echo "    To see the build log on failure:  $NIX ${FEATURES[*]} log .#cbc-2_8_13"
echo "    (or: $NIX ${FEATURES[*]} build --rebuild --print-build-logs .#cbc-2_8_13)"
