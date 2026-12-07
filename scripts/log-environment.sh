#!/usr/bin/env bash
# log-environment.sh — snapshot of the machine state, one text file.
#
# Why: experimental control. A measurement is only comparable across blocks if the
# conditions are known. This records what we can read without privileges: CPU
# model and current/max frequency, load, memory, temperatures when exposed,
# the heaviest processes, the code version and the Nix version.
#
# It never fails the caller: missing sources are written as "unavailable".
#
# Usage:
#   scripts/log-environment.sh OUTPUT_FILE [LABEL]
#
# Example (run-campaign-3.sh calls it at the start and at the end of each block):
#   scripts/log-environment.sh data/runs/environment-campaign3-b1-start.txt start

OUT=${1:?usage: log-environment.sh OUTPUT_FILE [LABEL]}
LABEL=${2:-snapshot}

cd "$(git rev-parse --show-toplevel 2>/dev/null || dirname "$0")" || exit 0
mkdir -p "$(dirname "$OUT")"

section() { printf '\n## %s\n' "$1"; }
try() { "$@" 2>/dev/null || echo "unavailable: $*"; }

{
  echo "label: $LABEL"
  echo "timestamp: $(date --iso-8601=seconds)"
  echo "host: $(hostname)"

  section "code"
  echo "commit: $(git rev-parse HEAD 2>/dev/null || echo unavailable)"
  echo "branch: $(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo unavailable)"
  echo "uncommitted paths: $(git status --porcelain 2>/dev/null | wc -l)"
  echo "nix: $(nix --version 2>/dev/null || echo unavailable)"

  section "kernel"
  try uname -a
  try cat /proc/version

  section "cpu"
  try lscpu
  echo "--- current MHz per logical CPU"
  grep -i "cpu MHz" /proc/cpuinfo 2>/dev/null || echo "unavailable"

  section "load and uptime"
  try cat /proc/loadavg
  try uptime

  section "memory (MiB)"
  try free -m

  section "temperatures (millidegrees C, when the kernel exposes them)"
  found=0
  for zone in /sys/class/thermal/thermal_zone*; do
    [ -r "$zone/temp" ] || continue
    found=1
    echo "$(basename "$zone") $(cat "$zone/type" 2>/dev/null) $(cat "$zone/temp" 2>/dev/null)"
  done
  [ "$found" -eq 1 ] || echo "unavailable (no thermal zones; common under WSL2)"
  if command -v sensors >/dev/null 2>&1; then try sensors; fi

  section "power"
  found=0
  for supply in /sys/class/power_supply/*; do
    [ -r "$supply/type" ] || continue
    found=1
    echo "$(basename "$supply") type=$(cat "$supply/type") online=$(cat "$supply/online" 2>/dev/null || echo ?) status=$(cat "$supply/status" 2>/dev/null || echo ?)"
  done
  [ "$found" -eq 1 ] || echo "unavailable (no power supply info; common under WSL2)"

  section "heaviest processes (by CPU)"
  ps -eo pid,pcpu,pmem,comm --sort=-pcpu 2>/dev/null | head -8 || echo "unavailable"
} > "$OUT" 2>&1

exit 0
