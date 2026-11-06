#!/usr/bin/env python3
"""Build pinned solver targets and run a reproducible single-run smoke matrix.

Purpose: validate the measurement pipeline (build -> version -> read MPS ->
solve -> classify -> verify -> record) on every solver x version x instance
cell before any comparative campaign. Times from this script are single
exploratory observations, not results. See specs/process.md.

Environment variables:
  SMOKE_TIME_LIMIT_SECONDS  solver time limit (default 60); the external
                            watchdog kills the process at limit + 10 s
  SMOKE_SEED                seed of the randomized run order (default 20261105)
  SMOKE_SOLVER_SEED         solver random seed passed to CBC (-randomCbcSeed)
                            and HiGHS (random_seed); unset = solver default.
                            GLPK's branch-and-cut has no seed.
  SMOKE_OUT_DIR             output directory (default data/runs/smoke-<stamp>)
  SMOKE_TARGETS             current (default: six builds, pinned nixpkgs), era (old
                            releases with their era compiler), all, or comma-separated
                            flake attributes; see scripts/solver_targets.py
  SMOKE_OFFLINE             1 = pass --offline to nix
  NIX                       nix command (default "nix"), split with shlex
  ALLOW_DIRTY               1 = run even with uncommitted changes in instrument
                            files (scripts/, tests/, flake.*, data/raw, data/expected, data/processed);
                            the run is marked dirty in manifest.json
  BENCH_REQUIRE_HOST_CONTROLS  1 = under WSL, refuse to run unless the Windows
                            "solver-benchmark" power plan is active (turbo off,
                            minimum state 100 %, on AC power); see
                            scripts/windows-power-plan.sh
  BENCH_HOST_SAMPLER        0 = do not sample Windows processor performance
                            (default: sample once per second under WSL)
"""

from __future__ import annotations

import codecs
import csv
import datetime as dt
import hashlib
import json
import os
import random
import re
import selectors
import shlex
import signal
import subprocess
import sys
import time
from pathlib import Path

from event_log import EventLog
from instances import EXPECTED_MPS_SHA256, InstanceIntegrityError, load_instance_set
from orlib_scp_to_mps import read_orlib
from provenance import require_clean, tree_state
import windows_host
from solver_results import parse, verify_cover
from solver_targets import FEATURES, Target, banner_version, probe_version, select_targets


ROOT = Path(__file__).resolve().parents[1]
INSTANCES = ["scp41", "scpa1", "scpnre1"]
# Published optima (OR-Library / Beasley). scpnre1 has only heuristic references.
KNOWN_OPTIMA = {"scp41": 429.0, "scpa1": 253.0}
WATCHDOG_GRACE_SECONDS = 10

FIELDS = [
    "order", "solver", "version", "instance", "build_attr", "toolchain", "build_status",
    "status", "termination", "exit_code",
    "wall_seconds", "time_elapsed_seconds", "user_cpu_seconds", "sys_cpu_seconds", "max_rss_kib",
    "solver_time_seconds", "objective", "dual_bound", "gap_percent", "solver_gap_raw", "nodes",
    "solution_check", "recomputed_cost", "reference_check",
    "banner_version", "solver_seed", "time_limit_seconds",
    "started_epoch_ms", "ended_epoch_ms", "load_1m_before",
    "host_samples", "host_max_cpu_perf_pct_max", "host_total_perf_pct_mean",
    "store_path", "model_sha256", "command", "notes",
]


def log(message: str) -> None:
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{now}] {message}", flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def optional_command(command: list[str]) -> str | None:
    try:
        result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def _exited(pid: int) -> bool:
    """True if the child has exited, without reaping it."""
    info = os.waitid(os.P_PID, pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    return info is not None


# GNU time output: max RSS (KiB), elapsed, user, sys, exit status of the solver.
TIME_FORMAT = "%M %e %U %S %x"


def read_gnu_time(path: Path) -> dict[str, object]:
    """Parse the last line of a GNU time -o file written with TIME_FORMAT."""
    if not path.is_file():
        return {}
    lines = [line for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    fields = lines[-1].split() if lines else []
    if len(fields) != 5:
        return {}
    return {"max_rss_kib": int(fields[0]), "time_elapsed_seconds": float(fields[1]),
            "user_cpu_seconds": float(fields[2]), "sys_cpu_seconds": float(fields[3])}


def run_streamed(command: list[str], log_path: Path, *, cwd: Path, timeout: float | None = None,
                 heartbeat_seconds: int = 30) -> dict[str, object]:
    """Run a command in its own process group, streaming combined output to console and log.

    Resource usage is not taken from wait4 here: the child's max RSS would include
    pages inherited from the Python harness at fork. Solver runs are wrapped in
    GNU time instead (see solve loop)."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command_line = shlex.join(command)
    log(f"START {command_line}")
    parts: list[str] = []
    timed_out = False
    with log_path.open("w", encoding="utf-8") as logfile:
        logfile.write(f"COMMAND: {command_line}\n")
        logfile.flush()
        started = time.monotonic()
        process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, bufsize=0, start_new_session=True)
        assert process.stdout is not None
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        next_heartbeat = started + heartbeat_seconds
        deadline = None if timeout is None else started + timeout
        kill_at = None
        while selector.get_map():
            now = time.monotonic()
            if deadline is not None and now >= deadline and not timed_out and not _exited(process.pid):
                timed_out = True
                log(f"WATCHDOG: {timeout:g}s exceeded; sending SIGTERM")
                os.killpg(process.pid, signal.SIGTERM)
                kill_at = now + 5
            if kill_at is not None and now >= kill_at and not _exited(process.pid):
                log("WATCHDOG: process still alive; sending SIGKILL")
                os.killpg(process.pid, signal.SIGKILL)
                kill_at = None
            limits = [next_heartbeat - now]
            if deadline is not None and not timed_out:
                limits.append(deadline - now)
            if kill_at is not None:
                limits.append(kill_at - now)
            events = selector.select(max(0.0, min(limits)))
            if not events:
                if time.monotonic() >= next_heartbeat:
                    message = f"[still running: {time.monotonic() - started:.0f}s elapsed]"
                    log(message)
                    logfile.write(message + "\n")
                    logfile.flush()
                    next_heartbeat = time.monotonic() + heartbeat_seconds
                continue
            for key, _ in events:
                chunk = os.read(key.fileobj.fileno(), 65536)
                if not chunk:
                    selector.unregister(key.fileobj)
                    continue
                text = decoder.decode(chunk)
                if text:
                    parts.append(text)
                    logfile.write(text)
                    logfile.flush()
                    sys.stdout.write(text)
                    sys.stdout.flush()
        tail = decoder.decode(b"", final=True)
        if tail:
            parts.append(tail)
            logfile.write(tail)
        _, wait_status = os.waitpid(process.pid, 0)
        elapsed = time.monotonic() - started
        process.returncode = os.waitstatus_to_exitcode(wait_status)
        logfile.write(f"\nEXIT_CODE: {process.returncode}\n")
    log(f"END exit={process.returncode} elapsed={elapsed:.1f}s log={log_path}")
    return {"output": "".join(parts), "exit_code": process.returncode,
            "timed_out": timed_out, "wall_seconds": elapsed}


def solve_command(target: Target, binary: Path, model: Path, case_dir: Path,
                  time_limit: int, solver_seed: int | None) -> tuple[list[str], Path]:
    """Return (command, solution file). Every solver runs single-threaded."""
    if target.solver == "GLPK":
        # GLPK is sequential; -w writes the machine-readable MIP solution.
        solution = case_dir / "solution.glpk"
        return [str(binary), "--freemps", str(model), "--tmlim", str(time_limit), "-w", str(solution)], solution
    if target.solver == "CBC":
        # Both CBC builds are sequential (no --enable-cbc-parallel); "-threads"
        # is not a recognised command there and was silently ignored before.
        solution = case_dir / "solution.cbc"
        command = [str(binary), str(model)]
        if solver_seed is not None:
            command += ["-randomCbcSeed", str(solver_seed)]
        command += ["-seconds", str(time_limit), "-solve", "-solution", str(solution)]
        return command, solution
    # HiGHS: options file works on 1.2.2 and 1.15.1; log_file keeps Highs.log in the case directory.
    solution = case_dir / "solution.highs"
    options = case_dir / "highs.options"
    lines = ["threads = 1", f"time_limit = {time_limit}", f"log_file = {case_dir / 'highs.log'}"]
    if solver_seed is not None:
        lines.append(f"random_seed = {solver_seed}")
    options.write_text("\n".join(lines) + "\n", encoding="ascii")
    return [str(binary), "--options_file", str(options), "--solution_file", str(solution), str(model)], solution


def capture_environment(path: Path) -> dict[str, str | None]:
    probes = {
        "date": ["date", "--iso-8601=seconds"],
        "uname": ["uname", "-a"],
        "os_release": ["cat", "/etc/os-release"],
        "proc_version": ["cat", "/proc/version"],
        "lscpu": ["lscpu"],
        "nproc": ["nproc"],
        "meminfo": ["head", "-3", "/proc/meminfo"],
        "cpufreq_governor": ["bash", "-c", "cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | sort | uniq -c"],
        "intel_no_turbo": ["cat", "/sys/devices/system/cpu/intel_pstate/no_turbo"],
        "smt_active": ["cat", "/sys/devices/system/cpu/smt/active"],
        "loadavg": ["cat", "/proc/loadavg"],
        "python": [sys.executable, "--version"],
    }
    captured = {name: optional_command(command) for name, command in probes.items()}
    with path.open("w", encoding="utf-8") as stream:
        for name, value in captured.items():
            stream.write(f"## {name}\n{value if value is not None else '(unavailable)'}\n\n")
    return captured


def fmt(value: object, digits: int = 12) -> object:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.{digits}g}"
    return value


def write_summary(path: Path, rows: list[dict[str, object]], time_limit: int) -> None:
    lines = [
        "# Solver smoke matrix (preliminary)",
        "",
        "> Single-run checks of build, version, input parsing, status classification, objective "
        "extraction and solution verification. Not comparative performance results: one "
        f"observation per cell, {time_limit} s guard limit.",
        "",
        "| Solver | Version | Toolchain | Instance | Build | Status | Objective | Dual bound | Gap (%) | Nodes | Wall (s) | Max RSS (MiB) | Host perf max (%) | Solution check | Reference |",
        "|---|---:|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|",
    ]

    def cell(row: dict[str, object], key: str, digits: int = 6) -> str:
        value = row.get(key, "")
        if value in ("", None):
            return "—"
        try:
            number = float(value)
            if key == "gap_percent" and abs(number) < 1e-9:
                number = 0.0  # floating-point noise when the bound equals the incumbent
            return f"{number:.{digits}g}"
        except (TypeError, ValueError):
            return str(value)

    for row in sorted(rows, key=lambda r: (str(r["solver"]), str(r["version"]), str(r.get("toolchain", "")),
                                           str(r["instance"]))):
        rss = row.get("max_rss_kib")
        rss_text = f"{int(rss) / 1024:.1f}" if rss not in ("", None) else "—"
        lines.append(
            f"| {row['solver']} | {row['version']} | {row.get('toolchain', '')} | {row['instance']} | {row.get('build_status', '')} | "
            f"{row.get('status', '')} | {cell(row, 'objective')} | {cell(row, 'dual_bound')} | "
            f"{cell(row, 'gap_percent', 4)} | {cell(row, 'nodes')} | {cell(row, 'wall_seconds', 4)} | "
            f"{rss_text} | {cell(row, 'host_max_cpu_perf_pct_max', 4)} | "
            f"{row.get('solution_check', '') or '—'} | {row.get('reference_check', '') or '—'} |"
        )
    lines += [
        "",
        "Host perf max: highest per-CPU processor performance Windows reported during the run, in % of nominal "
        "(turbo raises it well above 100; runs above 110 are flagged when the benchmark plan is active); empty when no 1 s sample fell inside the run or not under WSL "
        "(see specs/features/008-windows-host-controls.md).",
        "",
        "Gap is recomputed by the harness as 100·(primal − dual)/|primal|. Nodes are solver-specific "
        "and comparable only across versions of the same solver (see specs/features/001-harness-metrics.md).",
        "",
        "See `results.csv`, `manifest.json`, `environment.txt` and `raw/` for the complete record.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    try:
        time_limit = int(os.environ.get("SMOKE_TIME_LIMIT_SECONDS", "60"))
        seed = int(os.environ.get("SMOKE_SEED", "20261105"))
        raw_solver_seed = os.environ.get("SMOKE_SOLVER_SEED", "").strip()
        solver_seed = int(raw_solver_seed) if raw_solver_seed else None
    except ValueError:
        print("SMOKE_TIME_LIMIT_SECONDS, SMOKE_SEED and SMOKE_SOLVER_SEED must be integers", file=sys.stderr)
        return 2
    target_spec = os.environ.get("SMOKE_TARGETS", "current")
    try:
        targets = select_targets(target_spec)
    except ValueError as error:
        print(f"SMOKE_TARGETS: {error}", file=sys.stderr)
        return 2
    if time_limit <= 0:
        print("SMOKE_TIME_LIMIT_SECONDS must be positive", file=sys.stderr)
        return 2

    provenance = tree_state(ROOT)
    refusal = require_clean(provenance, "smoke-test")
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    host_before = windows_host.snapshot()
    host_problems = windows_host.problems(host_before)
    if host_problems and windows_host.required():
        print("smoke-test: refusing to run: Windows host controls not in place (BENCH_REQUIRE_HOST_CONTROLS=1):\n  "
              + "\n  ".join(host_problems), file=sys.stderr)
        return 2
    host_controlled = host_before.get("available") and not host_problems

    stamp = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
    output = Path(os.environ.get("SMOKE_OUT_DIR", ROOT / "data" / "runs" / f"smoke-{stamp}"))
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)
    (output / "raw").mkdir()
    (output / "build").mkdir()
    log(f"Smoke run directory: {output}")
    if not provenance["instrument_clean"]:
        log("WARNING: instrument files have uncommitted changes (ALLOW_DIRTY=1); run marked dirty")
    log(f"Settings: time_limit={time_limit}s, order_seed={seed}, solver_seed={solver_seed or 'default'}; "
        f"targets={target_spec} ({len(targets)}), instances={len(INSTANCES)}")
    environment = capture_environment(output / "environment.txt")
    with (output / "environment.txt").open("a", encoding="utf-8") as stream:
        stream.write("## windows_host\n" + json.dumps(host_before, indent=2, ensure_ascii=False) + "\n")
    if host_controlled:
        log("Windows host controls in place (power plan solver-benchmark: turbo off, minimum state 100 %)")
    else:
        log("WARNING: Windows host controls not in place (development run, timings not comparable):")
        for problem in host_problems:
            log(f"  - {problem}")

    nix_prefix = shlex.split(os.environ.get("NIX", "nix"))
    if os.environ.get("SMOKE_OFFLINE", "0").lower() in {"1", "true", "yes"}:
        nix_prefix.append("--offline")
    nix_prefix += ["--extra-experimental-features", " ".join(FEATURES)]

    rows: list[dict[str, object]] = []
    built: list[tuple[Target, Path]] = []

    log("Building measurement tool .#gnu-time")
    tool = run_streamed(nix_prefix + ["build", "--no-update-lock-file", "--no-link", "--print-out-paths", ".#gnu-time"],
                        output / "build" / "gnu-time.log", cwd=ROOT)
    tool_paths = [line.strip() for line in str(tool["output"]).splitlines()
                  if line.strip().startswith("/nix/store/") and line.strip().endswith("-time-1.10")]
    if tool["exit_code"] != 0 or len(tool_paths) != 1:
        log("ERROR: could not build .#gnu-time; resource measurement unavailable")
        return 1
    gnu_time = Path(tool_paths[0]) / "bin" / "time"

    # Models come from the Nix package .#instances and must match the committed
    # hashes (etapa2/features/001-instances-pipeline.md). Events go to events.jsonl.
    events_file = (output / "events.jsonl").open("a", encoding="utf-8")
    events = EventLog(events_file, sys.stderr)
    log("Building instance set .#instances")
    built_instances = run_streamed(
        nix_prefix + ["build", "--no-update-lock-file", "--no-link", "--print-out-paths", ".#instances"],
        output / "build" / "instances.log", cwd=ROOT)
    instance_paths = [line.strip() for line in str(built_instances["output"]).splitlines()
                      if line.strip().startswith("/nix/store/") and line.strip().endswith("-orlib-scp-instances")]
    if built_instances["exit_code"] != 0 or len(instance_paths) != 1:
        log("ERROR: could not build .#instances; see build/instances.log")
        return 1
    try:
        instance_set = load_instance_set(Path(instance_paths[0]), INSTANCES, events)
    except InstanceIntegrityError as error:
        log(f"ERROR: {error}")
        return 1
    log(f"Instance set verified against {EXPECTED_MPS_SHA256.relative_to(ROOT)}: {instance_set.store_path}")

    def not_run(target: Target, build_status: str, store_path: str = "") -> None:
        for instance in INSTANCES:
            rows.append({"solver": target.solver, "version": target.version, "instance": instance,
                         "build_attr": target.attr, "toolchain": target.toolchain,
                         "build_status": build_status, "status": "not_run",
                         "store_path": store_path, "time_limit_seconds": time_limit})

    for target in targets:
        log(f"Building {target.solver} {target.version} from .#{target.attr}")
        result = run_streamed(
            nix_prefix + ["build", "--no-update-lock-file", "--print-build-logs", "--no-link",
                          "--print-out-paths", f".#{target.attr}"],
            output / "build" / f"{target.attr}.log", cwd=ROOT,
        )
        plain = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", str(result["output"]))
        suffix = f"-{target.solver.lower()}-{target.version}"
        store_paths = [line.strip() for line in plain.replace("\r", "\n").splitlines()
                       if line.strip().startswith("/nix/store/") and line.strip().endswith(suffix)]
        if result["exit_code"] != 0 or len(store_paths) != 1:
            log(f"ERROR: build failed for {target.attr}; see build/{target.attr}.log")
            not_run(target, "failed")
            continue
        store_path = Path(store_paths[0])
        binary = store_path / "bin" / target.executable
        if not binary.is_file():
            not_run(target, "missing_executable", str(store_path))
            continue
        ok, probe_text = probe_version(target, binary)
        (output / "raw" / f"{target.attr}.version.txt").write_text(probe_text, encoding="utf-8")
        if not ok:
            log(f"ERROR: {target.solver} banner does not report {target.reported_version}; "
                f"see raw/{target.attr}.version.txt")
            not_run(target, "version_mismatch", str(store_path))
            continue
        log(f"Build and version check passed: {target.solver} {target.version} "
            f"(banner {target.reported_version}) -> {store_path}")
        built.append((target, store_path))

    # Solutions are verified against the raw OR-Library files, independently of the MPS.
    instances = {name: read_orlib(ROOT / "data" / "raw" / "orlib" / f"{name}.txt") for name in INSTANCES}
    cases = [(target, store_path, instance) for target, store_path in built for instance in INSTANCES]
    random.Random(seed).shuffle(cases)
    log(f"Starting {len(cases)} solver-instance runs in seeded randomized order")
    sampler = windows_host.Sampler(output / "host_samples.csv")
    sampling = os.environ.get("BENCH_HOST_SAMPLER", "1") != "0" and sampler.start()
    if sampling:
        log("Sampling Windows processor performance once per second into host_samples.csv")
        time.sleep(3)  # let the sampler start before the first run
    try:
        run_cases(cases, rows, output, gnu_time, time_limit, solver_seed, instances, instance_set.models)
    finally:
        sampler.stop()
    samples = windows_host.read_samples(output / "host_samples.csv")
    for row in rows:
        if "started_epoch_ms" not in row:
            continue
        summary = windows_host.summarize(samples, int(row["started_epoch_ms"]), int(row["ended_epoch_ms"]))
        row.update({key: fmt(value) for key, value in summary.items()})
        peak = summary["host_max_cpu_perf_pct_max"]
        if host_controlled and peak is not None and peak > windows_host.TURBO_THRESHOLD_PCT:
            row["notes"] = "; ".join(filter(None, [str(row.get("notes", "")),
                                                   f"host reported {peak:g}% of nominal performance (turbo?)"]))

    write_results(output, rows, cases, time_limit, seed, solver_seed, provenance, environment, nix_prefix,
                  host_before, host_problems, sampling, stamp, gnu_time, targets, target_spec, instance_set)
    events_file.close()
    problems = [
        row for row in rows
        if row.get("build_status") != "ok"
        or row.get("status") in {"unclassified", "infeasible", "external_timeout"}
        or row.get("reference_check") == "mismatch"
        or (row.get("status") in {"optimal", "feasible_limit"} and row.get("solution_check") != "ok")
        or row.get("notes")
    ]
    for row in problems:
        log(f"CHECK: {row['solver']} {row['version']} {row['instance']}: status={row.get('status')}, "
            f"solution_check={row.get('solution_check')}, notes={row.get('notes', '')}")
    log(f"{len(rows) - len(problems)}/{len(rows)} cells passed all checks")
    return 1 if problems else 0


def read_load() -> float | None:
    try:
        return float(Path("/proc/loadavg").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def run_cases(cases, rows, output, gnu_time, time_limit, solver_seed, instances, models) -> None:
    for index, (target, store_path, instance) in enumerate(cases, start=1):
        model = models[instance]
        case_dir = output / "raw" / target.attr / instance
        case_dir.mkdir(parents=True, exist_ok=True)
        binary = store_path / "bin" / target.executable
        command, solution = solve_command(target, binary, model, case_dir, time_limit, solver_seed)
        measured = [str(gnu_time), "-f", TIME_FORMAT, "-o", str(case_dir / "time.txt"), "--"] + command
        log(f"Run {index}/{len(cases)}: {target.solver} {target.version} on {instance}; limit={time_limit}s")
        load_before = read_load()
        started_ms = windows_host.now_ms()
        run = run_streamed(measured, case_dir / "combined.log", cwd=case_dir,
                           timeout=time_limit + WATCHDOG_GRACE_SECONDS, heartbeat_seconds=10)
        ended_ms = windows_host.now_ms()
        usage = read_gnu_time(case_dir / "time.txt")
        text = str(run["output"])
        highs_log = case_dir / "highs.log"
        outcome = parse(target.solver, text, solution)
        if run["timed_out"]:
            outcome.status = "external_timeout"
        banner = banner_version(target.solver, text)
        if banner != target.reported_version:
            outcome.notes.append(f"banner reports {banner}, expected {target.reported_version}")
        costs, row_columns = instances[instance].costs, instances[instance].rows
        check, recomputed = verify_cover(costs, row_columns, outcome.columns, outcome.objective)
        if instance in KNOWN_OPTIMA and outcome.objective is not None:
            reference = "match" if abs(outcome.objective - KNOWN_OPTIMA[instance]) < 1e-6 else "mismatch"
            if outcome.status == "optimal" and reference == "mismatch":
                outcome.notes.append("claimed optimal but differs from published optimum")
        else:
            reference = "not_applicable"
        row = {
            "order": index, "solver": target.solver, "version": target.version, "instance": instance,
            "build_attr": target.attr, "toolchain": target.toolchain, "build_status": "ok",
            "termination": "watchdog_kill" if run["timed_out"] else "process_exit",
            "exit_code": run["exit_code"],
            "wall_seconds": f"{run['wall_seconds']:.6f}",
            "time_elapsed_seconds": fmt(usage.get("time_elapsed_seconds")),
            "user_cpu_seconds": fmt(usage.get("user_cpu_seconds")),
            "sys_cpu_seconds": fmt(usage.get("sys_cpu_seconds")),
            "max_rss_kib": fmt(usage.get("max_rss_kib")),
            "solution_check": check, "recomputed_cost": fmt(recomputed), "reference_check": reference,
            "banner_version": banner or "",
            "solver_seed": "not_applicable" if target.solver == "GLPK" else (solver_seed if solver_seed is not None else "default"),
            "time_limit_seconds": time_limit, "store_path": str(store_path),
            "model_sha256": sha256(model), "command": shlex.join(command),
            "started_epoch_ms": started_ms, "ended_epoch_ms": ended_ms, "load_1m_before": fmt(load_before),
        }
        for key, value in outcome.as_row().items():
            row[key] = fmt(value)
        if not usage:
            row["notes"] = "; ".join(filter(None, [str(row["notes"]), "GNU time output missing"]))
        if target.solver == "HiGHS" and not highs_log.is_file():
            row["notes"] = "; ".join(filter(None, [str(row["notes"]), "highs.log not written"]))
        rows.append(row)
        log(f"Completed {index}/{len(cases)}: {target.solver} {target.version} {instance}: {row['status']}; "
            f"objective={row['objective'] or '-'}; bound={row['dual_bound'] or '-'}; check={check}; "
            f"wall={run['wall_seconds']:.3f}s; rss={row['max_rss_kib'] or '-'} KiB; exit={run['exit_code']}")

def write_results(output, rows, cases, time_limit, seed, solver_seed, provenance, environment, nix_prefix,
                  host_before, host_problems, sampling, stamp, gnu_time, targets, target_spec,
                  instance_set) -> None:
    with (output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    manifest = {
        "purpose": "single-run solver smoke matrix; validates the pipeline, not comparative results",
        "timestamp_local": stamp,
        "project_commit": provenance["commit"],
        "flake_rev": provenance["flake_rev"],
        "instrument_clean": provenance["instrument_clean"],
        "dirty_run_allowed": provenance["allow_dirty"],
        "instrument_changes": provenance["instrument_changes"],
        "instrument_sha256": provenance["instrument_sha256"],
        "git_status_before_run": provenance["git_status"],
        "python": {"executable": sys.executable, "version": sys.version.split()[0]},
        "nix_command": nix_prefix,
        "nix_version": optional_command(nix_prefix[:1] + ["--version"]),
        "cpu_model": optional_command(["bash", "-c", "grep -m1 'model name' /proc/cpuinfo"]),
        "uname": environment.get("uname"),
        "time_limit_seconds": time_limit,
        "watchdog_seconds": time_limit + WATCHDOG_GRACE_SECONDS,
        "order_seed": seed,
        "solver_seed": solver_seed,
        "threads": 1,
        "host_windows_before": host_before,
        "host_windows_after": windows_host.snapshot(),
        "host_controls_problems": host_problems,
        "host_controls_required": windows_host.required(),
        "host_sampler": "host_samples.csv, 1 s, WMI Win32_PerfFormattedData_Counters_ProcessorInformation" if sampling else None,
        "resource_measurement": f"{gnu_time} -f '{TIME_FORMAT}' (max RSS KiB, elapsed, user, sys, exit)",
        "flake_nix_sha256": sha256(ROOT / "flake.nix"),
        "flake_lock_sha256": sha256(ROOT / "flake.lock"),
        "instances": INSTANCES,
        "known_optima": KNOWN_OPTIMA,
        "mps_sha256": instance_set.mps_sha256,
        "instances_store_path": str(instance_set.store_path),
        "instances_converter_sha256": instance_set.manifest.get("converter_sha256"),
        "expected_mps_sha256_file": str(EXPECTED_MPS_SHA256.relative_to(ROOT)),
        "target_selection": target_spec,
        "targets": [{"solver": t.solver, "version": t.version, "flake_attr": t.attr,
                     "reported_version": t.reported_version, "toolchain": t.toolchain} for t in targets],
        "run_order": [{"order": i, "attr": t.attr, "instance": inst} for i, (t, _, inst) in enumerate(cases, start=1)],
    }
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    write_summary(output / "summary.md", rows, time_limit)
    log(f"Smoke matrix artifacts: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output}")



if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted. Nix store outputs remain cached; inspect the run directory logs before restarting.")
        raise SystemExit(130)
