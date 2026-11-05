#!/usr/bin/env python3
"""Read, check and record the machine controls that reduce measurement noise.

Controls (course material aulas/13-14): Hyper-Threading off, Turbo Boost off,
`performance` governor with the frequency fixed (min = max), solver pinned to a
core isolated from the scheduler, no virtualisation layer, low background load.
On the benchmark live system (nixos/benchmark-iso.nix) they are applied at boot
and BENCH_REQUIRE_CONTROLS=1 makes the harness refuse to measure without them.
Elsewhere (e.g. WSL) they are recorded as unavailable.

Run directly to print the current state:  python3 scripts/machine_controls.py
See specs/features/007-noise-controls.md.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

SYS = Path("/sys")
PROC = Path("/proc")


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="ascii", errors="replace").strip()
    except OSError:
        return None


def _int(value: str | None) -> int | None:
    try:
        return int(value) if value is not None else None
    except ValueError:
        return None


def parse_cpu_list(text: str | None) -> list[int]:
    """'0-2,5' -> [0, 1, 2, 5]. Empty or '(null)' (kernel output when unset) -> []."""
    cpus: list[int] = []
    if not text or text == "(null)":
        return cpus
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            low, high = part.split("-", 1)
            cpus.extend(range(int(low), int(high) + 1))
        else:
            cpus.append(int(part))
    return cpus


def snapshot(sys_root: Path = SYS, proc_root: Path = PROC) -> dict[str, object]:
    cpu_dir = sys_root / "devices/system/cpu"
    online = parse_cpu_list(_read(cpu_dir / "online"))
    policies = {}
    for cpu in online:
        base = cpu_dir / f"cpu{cpu}/cpufreq"
        if base.is_dir():
            policies[cpu] = {
                "governor": _read(base / "scaling_governor"),
                "min_khz": _int(_read(base / "scaling_min_freq")),
                "max_khz": _int(_read(base / "scaling_max_freq")),
                "cur_khz": _int(_read(base / "scaling_cur_freq")),
                "base_khz": _int(_read(base / "base_frequency")),
                "driver": _read(base / "scaling_driver"),
            }
    temps = {}
    for zone in sorted((sys_root / "class/thermal").glob("thermal_zone*")):
        millideg = _int(_read(zone / "temp"))
        if millideg is not None:
            temps[_read(zone / "type") or zone.name] = millideg / 1000
    cpuinfo = _read(proc_root / "cpuinfo") or ""
    flags = next((line for line in cpuinfo.splitlines() if line.startswith("flags")), "")
    loadavg = (_read(proc_root / "loadavg") or "").split()
    return {
        "online_cpus": online,
        "smt_control": _read(cpu_dir / "smt/control"),
        "smt_active": _int(_read(cpu_dir / "smt/active")),
        "intel_no_turbo": _int(_read(cpu_dir / "intel_pstate/no_turbo")),
        "intel_pstate_status": _read(cpu_dir / "intel_pstate/status"),
        "isolated_cpus": parse_cpu_list(_read(cpu_dir / "isolated")),
        "nohz_full_cpus": parse_cpu_list(_read(cpu_dir / "nohz_full")),
        "cpufreq": policies,
        "thermal_c": temps,
        "virtualized": " hypervisor" in f" {flags.split(':', 1)[-1]} ",
        "loadavg_1m": float(loadavg[0]) if loadavg else None,
        "kernel_cmdline": _read(proc_root / "cmdline"),
    }


def problems(state: dict[str, object], pinned_cpu: int | None) -> list[str]:
    """Controls that are not in the required state."""
    found: list[str] = []
    if state["virtualized"]:
        found.append("running under a hypervisor (CPU frequency and topology not controllable)")
    if state["smt_active"] != 0:
        found.append(f"SMT/Hyper-Threading not off (smt/active={state['smt_active']})")
    if state["intel_no_turbo"] != 1:
        found.append(f"Turbo Boost not off (intel_pstate/no_turbo={state['intel_no_turbo']})")
    policies = state["cpufreq"]
    if not policies:
        found.append("no cpufreq interface (governor and frequency not controllable)")
    for cpu, policy in sorted(policies.items()):
        if policy["governor"] != "performance":
            found.append(f"cpu{cpu}: governor {policy['governor']}, expected performance")
        if policy["min_khz"] is None or policy["min_khz"] != policy["max_khz"]:
            found.append(f"cpu{cpu}: frequency not fixed ({policy['min_khz']}-{policy['max_khz']} kHz)")
    if pinned_cpu is None:
        found.append("no CPU pinning (BENCH_CPU not set)")
    elif pinned_cpu not in state["isolated_cpus"]:
        found.append(f"pinned CPU {pinned_cpu} is not isolated (isolated: {state['isolated_cpus']})")
    return found


def pinned_cpu_from_env() -> int | None:
    value = os.environ.get("BENCH_CPU", "").strip()
    return int(value) if value else None


def required() -> bool:
    return os.environ.get("BENCH_REQUIRE_CONTROLS", "0").lower() in {"1", "true", "yes"}


def wait_for_low_load(max_load: float | None, timeout: float = 120.0, poll: float = 2.0,
                      read=lambda: snapshot()["loadavg_1m"]) -> tuple[float | None, float]:
    """Wait until the 1-minute load average is below max_load. Returns (load, seconds waited)."""
    started = time.monotonic()
    load = read()
    if max_load is None:
        return load, 0.0
    while load is not None and load >= max_load and time.monotonic() - started < timeout:
        time.sleep(poll)
        load = read()
    return load, time.monotonic() - started


def point_sample(state: dict[str, object], cpu: int | None) -> dict[str, object]:
    """Small per-run sample: load, frequency of the pinned CPU, hottest sensor."""
    policy = state["cpufreq"].get(cpu) if cpu is not None else None
    temps = state["thermal_c"]
    return {
        "load_1m": state["loadavg_1m"],
        "cur_khz": policy["cur_khz"] if policy else None,
        "max_temp_c": max(temps.values()) if temps else None,
    }


def main() -> int:
    state = snapshot()
    cpu = pinned_cpu_from_env()
    issues = problems(state, cpu)
    print(json.dumps(state, indent=2))
    print()
    if issues:
        print("Controls NOT in place:")
        for issue in issues:
            print(f"  - {issue}")
    else:
        print(f"All controls in place; solver CPU {cpu}.")
    return 1 if issues and required() else 0


if __name__ == "__main__":
    sys.exit(main())
