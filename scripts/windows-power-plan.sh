#!/usr/bin/env bash
# Manage the Windows "solver-benchmark" power plan from WSL2.
#
#   scripts/windows-power-plan.sh create     # create or update the plan (idempotent)
#   scripts/windows-power-plan.sh activate   # create/update, remember the current plan, activate
#   scripts/windows-power-plan.sh restore    # re-activate the plan that was active before
#   scripts/windows-power-plan.sh status     # show what the harness will check
#
# The plan is a copy of Windows' Balanced plan with, for AC and battery:
#   maximum processor state 99 %  (PROCTHROTTLEMAX, and ...MAX1 for efficiency cores)
#                                 -> on Intel this disables Turbo Boost
#   minimum processor state 100 % (PROCTHROTTLEMIN, ...MIN1) -> no down-clocking
#   processor performance boost mode: disabled (PERFBOOSTMODE = 0)
#   sleep after: never (STANDBYIDLE = 0)
# Only per-user power settings are changed; no administrator rights are needed
# (tested on Windows 11 Pro build 26300). Nothing else on the machine is touched.
# See specs/features/008-windows-host-controls.md.
set -euo pipefail

GUID="7d3a1b5e-5e1c-4b4f-9a1e-50b7e2c0a001"   # must match scripts/windows_host.py
NAME="solver-benchmark"
STATE="${XDG_STATE_HOME:-$HOME/.local/state}/solver-benchmark/previous-power-plan"
here="$(cd "$(dirname "$0")" && pwd)"

grep -qi microsoft /proc/version 2>/dev/null || { echo "not running under WSL" >&2; exit 1; }
powercfg() { (cd /mnt/c && powercfg.exe "$@") | iconv -f cp850 -t utf-8 | tr -d '\r'; }
active_guid() { powercfg /getactivescheme | grep -oiE '[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}' | head -1; }

create() {
  if ! powercfg /list | grep -qi "$GUID"; then
    powercfg /duplicatescheme SCHEME_BALANCED "$GUID" >/dev/null
  fi
  powercfg /changename "$GUID" "$NAME" "Solver benchmark: turbo off, minimum state 100 %, no sleep" >/dev/null
  for mode in /setacvalueindex /setdcvalueindex; do
    for setting in PROCTHROTTLEMAX PROCTHROTTLEMAX1; do powercfg "$mode" "$GUID" SUB_PROCESSOR "$setting" 99 >/dev/null; done
    for setting in PROCTHROTTLEMIN PROCTHROTTLEMIN1; do powercfg "$mode" "$GUID" SUB_PROCESSOR "$setting" 100 >/dev/null; done
    powercfg "$mode" "$GUID" SUB_PROCESSOR PERFBOOSTMODE 0 >/dev/null
    powercfg "$mode" "$GUID" SUB_SLEEP STANDBYIDLE 0 >/dev/null
  done
  echo "plan $NAME ($GUID) created/updated"
}

case "${1:-status}" in
  create) create ;;
  activate)
    create
    current="$(active_guid)"
    if [ "$current" != "$GUID" ]; then
      mkdir -p "$(dirname "$STATE")" && echo "$current" > "$STATE"
    fi
    powercfg /setactive "$GUID" >/dev/null
    echo "active: $(powercfg /getactivescheme)"
    echo "previous plan saved in $STATE; undo with: $0 restore"
    ;;
  restore)
    previous="$(cat "$STATE" 2>/dev/null || echo 381b4222-f694-41f0-9685-ff5bb260df2e)"  # default: Balanced
    powercfg /setactive "$previous" >/dev/null
    echo "active: $(powercfg /getactivescheme)"
    ;;
  status) python3 "$here/windows_host.py" ;;
  *) echo "usage: $0 create|activate|restore|status" >&2; exit 2 ;;
esac
