#!/usr/bin/env bash
# Feasibility check for building the old solver versions with the compiler of
# their era (pending decision: specs/decisions/004-toolchain.md).
#
# Question: for each old nixpkgs channel revision, can Nix still DOWNLOAD its
# build toolchain (stdenv, GCC, glibc, build tools) from cache.nixos.org, or
# would it have to rebuild that toolchain from bootstrap (hours, and likely
# broken by dead source URLs)?
#
# Nothing is built or installed. The script only evaluates the old nixpkgs,
# asks `nix build --dry-run` what it would build for a trivial probe derivation
# that uses the era's stdenv, and requests .narinfo files from the cache.
#
# Run on a machine that reaches github.com and cache.nixos.org (the i5):
#   scripts/check-era-toolchain-cache.sh
#   NIX="scripts/nix-userns.sh nix" scripts/check-era-toolchain-cache.sh   # rootless Nix
#   scripts/check-era-toolchain-cache.sh --eval-only   # no cache queries (offline test)
#
# Output: data/runs/era-toolchain-<stamp>/ (report.txt plus one dry-run log per
# era), or OUT_DIR. Exit code 0 when every era's toolchain is downloadable.
set -uo pipefail   # no -e: a failing step is reported, the script continues

CACHE="${CACHE:-https://cache.nixos.org}"
read -r -a NIX <<< "${NIX:-nix}"
NIX+=(--extra-experimental-features "nix-command flakes")
eval_only=0
[ "${1:-}" = "--eval-only" ] && eval_only=1

# label | old solver version it would build | nixpkgs channel commit | sha256 of the
# unpacked tarball (nix-prefetch-url --unpack) | extra build inputs of that solver
# Channel commits: releases.nixos.org/nixos/<release>/<last channel build>/git-revision.
ERAS=(
  "17.03|GLPK 4.60 (2016)|78e9665b48ff45d3e29f45b3ebeb6fc6c6e19922|09f50jaijvry9lrnx891qmcf92yb8qs64n1cvy0db2yjrmxsxyw8|[ ]"
  "19.03|CBC 2.9.10 (2019)|34c7eb7545d155cc5b6f499b23a7cb1c96ab4d59|11z6ajj108fy2q5g8y4higlcaqncrbjm3dnv17pvif6avagw4mcb|[ p.pkgconfig p.zlib p.bzip2 ]"
  "22.05|HiGHS 1.2.2 (2022)|380be19fbd2d9079f677978361792cb25e8a3635|154x9swf494mqwi4z8nbq2f0sp8pwp4fvx51lqzindjfbb9yxxv5|[ p.cmake ]"
)

# Repository root: the git checkout we are run from (works wherever the script
# file is), falling back to the script's parent directory.
root="$(git rev-parse --show-toplevel 2>/dev/null || (cd "$(dirname "$0")/.." && pwd))"
stamp="$(date +%Y%m%dT%H%M%S%z)"
out="${OUT_DIR:-$root/data/runs/era-toolchain-$stamp}"
mkdir -p "$out" || { echo "cannot create $out" >&2; exit 2; }
echo "writing record to: $out" >&2
exec > >(tee "$out/report.txt") 2>&1
ready=0
finish() { echo; echo "summary: $ready of ${#ERAS[@]} eras ready"; echo "record: $out"; }
trap finish EXIT


narinfo_status() {  # store path -> HTTP status of its .narinfo in $CACHE
  local hash
  hash="$(basename "$1" | cut -d- -f1)"
  curl -s -o /dev/null -w '%{http_code}' --max-time 30 "$CACHE/$hash.narinfo" || true
}

echo "# Era toolchain cache check"
echo "date: $(date -Iseconds)"
echo "host: $(uname -n) $(uname -r)"
echo "nix: $("${NIX[@]}" --version)"
echo "project commit: $(git -C "$root" rev-parse HEAD 2>/dev/null || echo unknown)"
echo "cache queried: $CACHE"
echo "substituters used by dry-run: $("${NIX[@]}" config show substituters 2>/dev/null || echo unknown)"
[ "$eval_only" = 1 ] && echo "mode: --eval-only (no cache queries)"
echo

for era in "${ERAS[@]}"; do
  IFS='|' read -r label target rev sha inputs <<< "$era"
  echo "## nixpkgs $label (for $target), commit $rev"

  expr=$(cat <<EOF
let
  p = import (builtins.fetchTarball {
    url = "https://github.com/NixOS/nixpkgs/archive/$rev.tar.gz";
    sha256 = "$sha";
  }) { system = "x86_64-linux"; config = { }; };
  probe = p.stdenv.mkDerivation {
    name = "era-toolchain-probe-$label";
    nativeBuildInputs = $inputs;
    buildCommand = "echo ok > \$out";
  };
in {
  drv = probe.drvPath;
  gcc = p.stdenv.cc.cc.outPath;
  gccName = p.stdenv.cc.cc.name;
  glibc = p.glibc.outPath;
  stdenv = p.stdenv.outPath;
}
EOF
)
  if ! info=$("${NIX[@]}" eval --impure --json --expr "$expr" 2> "$out/eval-$label.log"); then
    echo "verdict: EVAL-FAILED (see eval-$label.log)"; echo; continue
  fi
  field() { python3 -c 'import json,sys; print(json.loads(sys.argv[1])[sys.argv[2]])' "$info" "$1"; }
  drv=$(field drv); gcc=$(field gcc); glibc=$(field glibc); stdenv_path=$(field stdenv)
  echo "compiler: $(field gccName)"
  echo "paths: gcc=$gcc glibc=$glibc stdenv=$stdenv_path"

  if [ "$eval_only" = 1 ]; then echo "verdict: EVALUATED (cache not queried)"; echo; continue; fi

  for path in "$gcc" "$glibc" "$stdenv_path"; do
    code=$(narinfo_status "$path")
    case "$code" in 200) meaning="in cache" ;; 404) meaning="NOT in cache" ;; *) meaning="no answer" ;; esac
    echo "narinfo $code ($meaning) $(basename "$path")"
  done

  # Which derivations would Nix have to build? Only the probe itself means the
  # whole toolchain and build inputs are downloadable.
  echo "dry-run started $(date +%T) (can take minutes; log: dry-run-$label.log)"
  timeout "${DRY_RUN_TIMEOUT:-1800}" "${NIX[@]}" build --dry-run "$drv^*" > "$out/dry-run-$label.log" 2>&1
  echo "dry-run exit $? at $(date +%T)"
  to_build=$(awk '/will be built:/{f=1; next} f && /^ /{print $1; next} {f=0}' "$out/dry-run-$label.log" \
             | grep -v "era-toolchain-probe-$label" || true)
  n_fetch=$(grep -oE '[0-9]+ paths will be fetched' "$out/dry-run-$label.log" | grep -oE '^[0-9]+' || echo 0)
  if grep -q "error:" "$out/dry-run-$label.log"; then
    echo "verdict: DRY-RUN-FAILED (see dry-run-$label.log)"
  elif ! grep -q "will be built\|will be fetched" "$out/dry-run-$label.log"; then
    echo "verdict: DRY-RUN-UNCLEAR (no build/fetch list; see dry-run-$label.log)"
  elif [ -z "$to_build" ]; then
    echo "would fetch: $n_fetch paths; would build: only the probe"
    echo "verdict: READY (toolchain downloadable; only the solver itself would be compiled)"
    ready=$((ready + 1))
  else
    echo "would fetch: $n_fetch paths; would build besides the probe: $(echo "$to_build" | wc -l) derivations"
    echo "$to_build" | sed 's/^/  build: /' | head -40
    echo "verdict: MISSING (part of the toolchain is no longer cached; see dry-run-$label.log)"
  fi
  echo
done

trap - EXIT
finish
[ "$eval_only" = 1 ] || [ "$ready" = "${#ERAS[@]}" ]
