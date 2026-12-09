#!/usr/bin/env bash
# pause-windows-updates.sh — stop Windows from updating and restarting by itself
# during a measurement, from inside WSL.
#
# Why: two blocks of campaign 3 were cut by the machine restarting in the early
# morning (05:11 on 7/12 and 04:43 on 9/12). A restart kills WSL and everything in it.
#
# What it does: sets two Windows Update policy values (HKLM, needs administrator):
#   NoAutoUpdate = 1                       no automatic installation
#   NoAutoRebootWithLoggedOnUsers = 1      no automatic restart while you are logged in
# It asks for elevation through the Windows UAC prompt: click "Yes" when it appears.
# Nothing else is changed, and --undo removes both values.
#
# Usage (from WSL):
#   scripts/pause-windows-updates.sh            # apply
#   scripts/pause-windows-updates.sh --status   # only read the current state
#   scripts/pause-windows-updates.sh --undo     # remove the two values (do it after 12/12)
#
# Notes:
#   * Windows Home may ignore these policies; Settings > Windows Update > "Pause for
#     1 week" works on every edition.
#   * It cannot stop a restart you ask for, or a power failure.
#   * If a restart is already pending, restart Windows BEFORE the block, not during it.

set -euo pipefail

MODE=${1:-apply}
case "$MODE" in apply|--status|--undo) ;; *) echo "usage: $0 [--status|--undo]" >&2; exit 2;; esac

PS=powershell.exe
command -v "$PS" >/dev/null 2>&1 || { echo "powershell.exe is not reachable: run this from WSL." >&2; exit 2; }

KEY='HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU'

ps() { "$PS" -NoProfile -NonInteractive -Command "$1" | tr -d '\r'; }

# Run a PowerShell script as administrator (UAC prompt) and wait for it.
elevated() {
  local encoded
  encoded=$(printf '%s' "$1" | iconv -f UTF-8 -t UTF-16LE | base64 -w0)
  "$PS" -NoProfile -NonInteractive -Command \
    "Start-Process powershell -Verb RunAs -Wait -WindowStyle Hidden -ArgumentList '-NoProfile','-EncodedCommand','$encoded'" \
    | tr -d '\r'
}

show_status() {
  ps "
    \$p = Get-ItemProperty '$KEY' -ErrorAction SilentlyContinue
    'NoAutoUpdate                  = ' + \$(if (\$p -and \$null -ne \$p.NoAutoUpdate) { \$p.NoAutoUpdate } else { '(not set)' })
    'NoAutoRebootWithLoggedOnUsers = ' + \$(if (\$p -and \$null -ne \$p.NoAutoRebootWithLoggedOnUsers) { \$p.NoAutoRebootWithLoggedOnUsers } else { '(not set)' })
    \$pending = (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired') -or
               (Test-Path 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending')
    'restart pending               = ' + \$pending
    'Windows last boot             = ' + (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
  "
}

case "$MODE" in
  --status)
    show_status
    exit 0
    ;;
  --undo)
    echo "Removing the two policy values (confirm the UAC prompt)..."
    elevated "Remove-ItemProperty -Path '$KEY' -Name NoAutoUpdate,NoAutoRebootWithLoggedOnUsers -ErrorAction SilentlyContinue"
    ;;
  apply)
    echo "Setting the two policy values (confirm the UAC prompt)..."
    elevated "New-Item -Path '$KEY' -Force | Out-Null; Set-ItemProperty -Path '$KEY' -Name NoAutoUpdate -Value 1 -Type DWord; Set-ItemProperty -Path '$KEY' -Name NoAutoRebootWithLoggedOnUsers -Value 1 -Type DWord"
    ;;
esac

echo
show_status

if [ "$MODE" = "apply" ]; then
  state=$(show_status)
  if ! grep -q "NoAutoUpdate *= 1" <<<"$state" || ! grep -q "NoAutoRebootWithLoggedOnUsers *= 1" <<<"$state"; then
    echo
    echo "WARNING: the values are not set (UAC refused, or this Windows ignores them)." >&2
    echo "Use Settings > Windows Update > Pause for 1 week." >&2
    exit 1
  fi
  if grep -q "restart pending *= True" <<<"$state"; then
    echo
    echo "WARNING: Windows has a restart pending. Restart Windows now, BEFORE the block."
  fi
  echo
  echo "Done. After 12/12, undo with:  scripts/pause-windows-updates.sh --undo"
fi
