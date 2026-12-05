#!/usr/bin/env bash
# generate-syn-instances.sh — generate the synthetic Set Covering instances of
# the pilot 4f and register them, explicitly and reproducibly.
#
# What it does, in order:
#   1. generates each instance listed in SPECS with
#      etapa2/src/pipeline/instances/generate_scp.py (deterministic in rows,
#      density and seed) into data/raw/orlib/<name>.txt;
#   2. adds the SHA-256 of each raw file to data/raw/orlib/SHA256SUMS;
#   3. converts every raw file to MPS in a temporary directory with the project
#      converter, and rewrites data/expected/orlib-mps.sha256 from it.
#
# Safety: no hash that was already registered may change or disappear. If one
# does, the script stops, restores the two lists and prints the difference.
# Running it twice gives the same files (idempotent).
#
# Usage (from any directory):
#   scripts/generate-syn-instances.sh
#
# Needs only python3 (standard library) and sha256sum. Review
# `git diff --stat data/raw/orlib data/expected` before committing.

set -euo pipefail

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")"

# "rows density seed": the instance name is syn<rows>d<density in %>s<seed>.
SPECS=(
  "400 0.06 1"
  "400 0.06 2"
  "400 0.06 3"
  "400 0.06 4"
)

RAW=data/raw/orlib
SUMS=$RAW/SHA256SUMS
EXPECTED=data/expected/orlib-mps.sha256
say() { printf '\n\033[1m==> %s\033[0m\n' "$*"; }

backup=$(mktemp -d)
cp "$SUMS" "$backup/raw.sums"
cp "$EXPECTED" "$backup/expected.sums"
restore() { cp "$backup/raw.sums" "$SUMS"; cp "$backup/expected.sums" "$EXPECTED"; }
fail() { echo "ERROR: $1" >&2; echo "$2" >&2; restore; exit 1; }

say "1/3  generate raw instances"
names=()
for spec in "${SPECS[@]}"; do
  read -r rows density seed <<<"$spec"
  name=$(cd etapa2/src && python3 -c \
    "from pipeline.instances.generate_scp import instance_name; print(instance_name($rows, $density, $seed))")
  (cd etapa2/src && python3 -m pipeline.instances.generate_scp \
     --rows "$rows" --density "$density" --seed "$seed" --out "../../$RAW/$name.txt" >/dev/null)
  names+=("$name")
  echo "  $name  (rows=$rows density=$density seed=$seed)"
done

say "2/3  register raw SHA-256 in $SUMS"
for name in "${names[@]}"; do
  grep -v "  $RAW/$name.txt\$" "$SUMS" > "$SUMS.new" || true
  sha256sum "$RAW/$name.txt" >> "$SUMS.new"
  mv "$SUMS.new" "$SUMS"
done
sort -k2 -o "$SUMS" "$SUMS"
lost=$(comm -23 <(sort "$backup/raw.sums") <(sort "$SUMS") || true)
[ -z "$lost" ] || fail "a previously registered raw hash changed or disappeared:" "$lost"

say "3/3  convert to MPS and rewrite $EXPECTED"
(cd etapa2/src && python3 -m pipeline.instances.orlib_scp_to_mps build \
   --raw-dir "../../$RAW" --out "$backup/mps" >/dev/null 2>&1)
sort -k2 "$backup/mps/SHA256SUMS" > "$EXPECTED"
lost=$(comm -23 <(sort "$backup/expected.sums") <(sort "$EXPECTED") || true)
[ -z "$lost" ] || fail "a previously expected MPS hash changed or disappeared:" "$lost"

rm -rf "$backup"
say "done: ${#names[@]} instances generated and registered; existing hashes unchanged."
echo "    Review: git diff --stat data/raw/orlib data/expected; git status --short data/raw/orlib"
