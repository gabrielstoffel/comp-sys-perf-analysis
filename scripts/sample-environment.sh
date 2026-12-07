#!/usr/bin/env bash
# sample-environment.sh — periodic light sample of machine state, one CSV.
#
# Why: drift. With a start and an end snapshot we cannot see what happened in the
# middle of a block of several hours. This writes one row every INTERVAL seconds:
#
#   timestamp,load1,mean_cpu_mhz,max_temp_mC
#
# so the analysis can plot frequency, load and temperature against the run order
# and check whether the machine drifted (course lesson: sequence plots).
#
# Cost: it reads three /proc and /sys files and sleeps; a few milliseconds per
# sample. It runs outside the measured process and is killed when the block ends.
#
# Usage (run-campaign-3.sh starts it in the background):
#   scripts/sample-environment.sh OUTPUT_CSV [INTERVAL_SECONDS]
#
# Missing sources (common under WSL2) are written as an empty field.

OUT=${1:?usage: sample-environment.sh OUTPUT_CSV [INTERVAL_SECONDS]}
INTERVAL=${2:-60}

mkdir -p "$(dirname "$OUT")"
[ -s "$OUT" ] || echo "timestamp,load1,mean_cpu_mhz,max_temp_mC" > "$OUT"

while true; do
  load1=$(cut -d' ' -f1 /proc/loadavg 2>/dev/null)
  mhz=$(awk '/^cpu MHz/ {s += $4; n++} END {if (n) printf "%.0f", s / n}' /proc/cpuinfo 2>/dev/null)
  temp=$(cat /sys/class/thermal/thermal_zone*/temp 2>/dev/null | sort -n | tail -1)
  echo "$(date --iso-8601=seconds),${load1},${mhz},${temp}" >> "$OUT"
  sleep "$INTERVAL"
done
