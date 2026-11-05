#!/usr/bin/env python3
"""Windows-side controls and readings for runs inside WSL2.

Under WSL2 the Linux guest cannot see or set CPU frequency, turbo or
temperature: Hyper-V exposes no cpufreq/intel_pstate driver, no APERF/MPERF,
no thermal sensors and no hardware performance counters
(specs/decisions/003-metricas-indisponiveis-wsl.md). Windows can, and WSL can
run Windows programs. This module uses that to

* read the active power plan and its processor settings (powercfg),
* check the "solver-benchmark" plan is active: turbo off (maximum processor
  state 99 %), minimum processor state 100 %, boost mode disabled,
* sample, once per second during a campaign, the real processor performance
  that Windows reports (WMI Win32_PerfFormattedData_Counters_ProcessorInformation:
  % of nominal performance; above 100 means turbo), so each run can be checked
  afterwards.

Create/activate/restore the plan with scripts/windows-power-plan.sh.
See specs/features/008-windows-host-controls.md.

Run directly to print the current state:  python3 scripts/windows_host.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

PLAN_NAME = "solver-benchmark"
PLAN_GUID = "7d3a1b5e-5e1c-4b4f-9a1e-50b7e2c0a001"   # fixed, so the plan script is idempotent
EXPECTED = {                                          # setting alias -> required AC value
    "PROCTHROTTLEMAX": 99,    # 99 % disables Turbo Boost on Intel CPUs
    "PROCTHROTTLEMIN": 100,   # no down-clocking below nominal
    "PERFBOOSTMODE": 0,       # boost disabled
}
# Also applied by the plan script on hybrid CPUs (efficiency-class cores); read but not required.
OPTIONAL = ["PROCTHROTTLEMAX1", "PROCTHROTTLEMIN1"]
# With turbo off, per-CPU readings of up to 104 % were observed (counter jitter);
# with turbo on they were 245-285 % on the i7-1355U. Above this value a run is flagged.
TURBO_THRESHOLD_PCT = 110
WINDOWS_CWD = "/mnt/c"        # avoid PowerShell warnings about a \\wsl.localhost working directory
GUID_RE = re.compile(r"([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})\s+\((.*)\)", re.I)
HEX_RE = re.compile(r"0x([0-9a-f]{8})", re.I)

SAMPLER_PS1 = r"""
$ErrorActionPreference = 'Stop'
while ($true) {
  $all = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation
  $tot = $all | Where-Object Name -eq '_Total'
  $max = ($all | Where-Object { $_.Name -notlike '*_Total' } | Measure-Object PercentProcessorPerformance -Maximum).Maximum
  [Console]::Out.WriteLine(('{0},{1},{2},{3}' -f [DateTimeOffset]::UtcNow.ToUnixTimeMilliseconds(), $tot.PercentProcessorPerformance, $max, $tot.ProcessorFrequency))
  [Console]::Out.Flush()
  Start-Sleep -Milliseconds 1000
}
"""


def _exe(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    fallback = {"powershell.exe": "/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
                "powercfg.exe": "/mnt/c/Windows/System32/powercfg.exe"}.get(name)
    return fallback if fallback and Path(fallback).exists() else None


def is_wsl() -> bool:
    try:
        return "microsoft" in Path("/proc/version").read_text().lower()
    except OSError:
        return False


def available() -> bool:
    return is_wsl() and _exe("powershell.exe") is not None and _exe("powercfg.exe") is not None


def _run(command: list[str], timeout: float = 60) -> str | None:
    try:
        result = subprocess.run(command, cwd=WINDOWS_CWD if Path(WINDOWS_CWD).is_dir() else None,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    # powercfg prints in the console code page (cp850 on pt-BR systems); decode leniently.
    text = result.stdout.decode("cp850", errors="replace").replace("\r", "")
    return text if result.returncode == 0 else None


def parse_active_scheme(text: str | None) -> dict[str, str | None]:
    match = GUID_RE.search(text or "")
    return {"guid": match.group(1).lower(), "name": match.group(2)} if match else {"guid": None, "name": None}


def parse_setting(text: str | None) -> dict[str, int | None]:
    """Last two 0x........ values of `powercfg /qh <scheme> <sub> <setting>` are AC then DC.

    Works for any display language: only the hexadecimal fields are used."""
    values = [int(value, 16) for value in HEX_RE.findall(text or "")]
    if len(values) < 2:
        return {"ac": None, "dc": None}
    return {"ac": values[-2], "dc": values[-1]}


def power_snapshot() -> dict[str, object]:
    powercfg = _exe("powercfg.exe")
    scheme = parse_active_scheme(_run([powercfg, "/getactivescheme"]))
    settings = {alias: parse_setting(_run([powercfg, "/qh", "SCHEME_CURRENT", "SUB_PROCESSOR", alias]))
                for alias in [*EXPECTED, *OPTIONAL]}
    return {"active_scheme": scheme, "processor_settings": settings}


def wmi_snapshot() -> dict[str, object]:
    script = (
        "$p = Get-CimInstance Win32_PerfFormattedData_Counters_ProcessorInformation -Filter \"Name='_Total'\";"
        "$c = Get-CimInstance Win32_Processor | Select-Object -First 1;"
        "$b = Get-CimInstance Win32_Battery | Select-Object -First 1;"
        "$o = Get-CimInstance Win32_OperatingSystem;"
        "[pscustomobject]@{ percent_processor_performance = $p.PercentProcessorPerformance;"
        " processor_frequency_mhz = $p.ProcessorFrequency; cpu_name = $c.Name;"
        " max_clock_speed_mhz = $c.MaxClockSpeed; cores = $c.NumberOfCores; logical_processors = $c.NumberOfLogicalProcessors;"
        " battery_status = $b.BatteryStatus; os_caption = $o.Caption; os_build = $o.BuildNumber } | ConvertTo-Json -Compress"
    )
    text = _run([_exe("powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", script])
    try:
        data = json.loads(text) if text else {}
    except json.JSONDecodeError:
        data = {}
    # Win32_Battery.BatteryStatus: 2 = on AC power; 1 = discharging; absent on desktops.
    status = data.get("battery_status")
    data["on_ac_power"] = None if status is None else status == 2
    return data


def snapshot() -> dict[str, object]:
    if not available():
        return {"available": False, "reason": "not running under WSL or Windows tools not reachable"}
    return {"available": True, **power_snapshot(), "wmi": wmi_snapshot()}


def problems(state: dict[str, object]) -> list[str]:
    if not state.get("available"):
        return [f"Windows host controls unavailable: {state.get('reason')}"]
    found: list[str] = []
    scheme = state["active_scheme"]
    if scheme.get("guid") != PLAN_GUID:
        found.append(f"power plan '{scheme.get('name')}' active, expected '{PLAN_NAME}' "
                     f"(scripts/windows-power-plan.sh activate)")
    on_ac = state["wmi"].get("on_ac_power")
    for alias, value in EXPECTED.items():
        setting = state["processor_settings"][alias]
        current = setting["ac"] if on_ac is not False else setting["dc"]
        if current != value:
            found.append(f"{alias} = {current}, expected {value}")
    if on_ac is False:
        found.append("running on battery")
    return found


def required() -> bool:
    return os.environ.get("BENCH_REQUIRE_HOST_CONTROLS", "0").lower() in {"1", "true", "yes"}


class Sampler:
    """Background PowerShell loop writing epoch_ms,total_pct,max_cpu_pct,freq_mhz once per second."""

    def __init__(self, path: Path):
        self.path = path
        self.process: subprocess.Popen | None = None
        self.stream = None

    def start(self) -> bool:
        if not available():
            return False
        self.stream = self.path.open("w", encoding="utf-8")
        self.stream.write("epoch_ms,total_performance_pct,max_cpu_performance_pct,frequency_mhz\n")
        self.stream.flush()
        self.process = subprocess.Popen(
            [_exe("powershell.exe"), "-NoProfile", "-NonInteractive", "-Command", SAMPLER_PS1],
            cwd=WINDOWS_CWD, stdout=self.stream, stderr=subprocess.DEVNULL,
        )
        return True

    def stop(self) -> None:
        if self.process is not None:
            self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
        if self.stream is not None:
            self.stream.close()


def read_samples(path: Path) -> list[tuple[int, float, float, float]]:
    samples = []
    if not path.is_file():
        return samples
    for line in path.read_text(encoding="utf-8", errors="replace").replace("\r", "").splitlines()[1:]:
        parts = line.split(",")
        try:
            samples.append((int(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])))
        except (IndexError, ValueError):
            continue
    return samples


def summarize(samples: list[tuple[int, float, float, float]], start_ms: int, end_ms: int) -> dict[str, object]:
    """Samples whose timestamp falls inside [start_ms, end_ms]."""
    inside = [s for s in samples if start_ms <= s[0] <= end_ms]
    if not inside:
        return {"host_samples": 0, "host_max_cpu_perf_pct_max": None, "host_total_perf_pct_mean": None}
    return {
        "host_samples": len(inside),
        "host_max_cpu_perf_pct_max": max(s[2] for s in inside),
        "host_total_perf_pct_mean": sum(s[1] for s in inside) / len(inside),
    }


def now_ms() -> int:
    return int(time.time() * 1000)


def main() -> int:
    state = snapshot()
    print(json.dumps(state, indent=2, ensure_ascii=False))
    issues = problems(state)
    print()
    if issues:
        print("Windows host controls NOT in place:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print(f"Windows host controls in place (plan '{PLAN_NAME}').")
    return 1 if issues and required() else 0


if __name__ == "__main__":
    sys.exit(main())
