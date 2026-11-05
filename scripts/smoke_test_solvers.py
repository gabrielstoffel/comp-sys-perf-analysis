#!/usr/bin/env python3
"""Build pinned solver targets and run a reproducible preliminary smoke matrix."""

from __future__ import annotations

import csv
import datetime as dt
import codecs
import hashlib
import json
import os
import random
import re
import selectors
import shlex
import subprocess
import sys
import time
from pathlib import Path

from solver_targets import FEATURES, TARGETS


ROOT = Path(__file__).resolve().parents[1]
INSTANCES = ["scp41", "scpa1", "scpnre1"]
KNOWN_OPTIMA = {"scp41": 429.0, "scpa1": 253.0}


def run(command: list[str], *, timeout: float | None = None, input_text: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        cwd=ROOT,
        text=True,
        input=input_text,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        check=False,
    )


def log(message: str) -> None:
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{now}] {message}", flush=True)


def run_streamed(
    command: list[str],
    log_path: Path,
    *,
    timeout: float | None = None,
    heartbeat_seconds: int = 30,
) -> tuple[str, int, bool]:
    """Run a command while streaming combined output to the console and a log."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    command_line = shlex.join(command)
    log(f"START {command_line}")
    output_parts: list[str] = []
    timed_out = False
    with log_path.open("w", encoding="utf-8") as logfile:
        logfile.write(f"COMMAND: {command_line}\n")
        logfile.flush()
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            bufsize=0,
        )
        assert process.stdout is not None
        selector = selectors.DefaultSelector()
        selector.register(process.stdout, selectors.EVENT_READ)
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        started = time.monotonic()
        next_heartbeat = started + heartbeat_seconds
        deadline = None if timeout is None else started + timeout
        while selector.get_map():
            now = time.monotonic()
            if deadline is not None and now >= deadline and process.poll() is None:
                timed_out = True
                log(f"TIMEOUT after {timeout:g}s; terminating process")
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
            wait_for = max(0.0, min(next_heartbeat - now, deadline - now if deadline else heartbeat_seconds))
            events = selector.select(wait_for)
            if not events:
                if process.poll() is None and time.monotonic() >= next_heartbeat:
                    elapsed = time.monotonic() - started
                    message = f"[still running: {elapsed:.0f}s elapsed]"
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
                text_chunk = decoder.decode(chunk)
                if text_chunk:
                    output_parts.append(text_chunk)
                    logfile.write(text_chunk)
                    logfile.flush()
                    sys.stdout.write(text_chunk)
                    sys.stdout.flush()
        final_text = decoder.decode(b"", final=True)
        if final_text:
            output_parts.append(final_text)
            logfile.write(final_text)
            sys.stdout.write(final_text)
            sys.stdout.flush()
        return_code = process.wait()
        logfile.write(f"\nEXIT_CODE: {return_code}\n")
        logfile.flush()
    elapsed = time.monotonic() - started
    log(f"END exit={return_code} elapsed={elapsed:.1f}s log={log_path}")
    return "".join(output_parts), return_code, timed_out


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def optional_command(command: list[str]) -> str | None:
    try:
        result = run(command, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (result.stdout + result.stderr).strip() if result.returncode == 0 else None


def version_matches(solver: str, expected: str, output: str) -> bool:
    if solver == "GLPK":
        return f"GLPK LP/MIP Solver {expected}" in output
    if solver == "CBC":
        return re.search(rf"Version:\s*{re.escape(expected)}(?:\D|$)", output) is not None
    return re.search(rf"HiGHS version\s+{re.escape(expected)}(?:\D|$)", output) is not None


def objective_from(text: str, solver: str) -> float | None:
    patterns = {
        "GLPK": [r"Objective:\s+\S+\s*=\s*(-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)"],
        "CBC": [r"objective value\s+(-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)"],
        "HiGHS": [r"Objective(?: function)? value\s*[:=]\s*(-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)"],
    }
    for pattern in patterns[solver]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return float(match.group(1))
    return None


def classify(solver: str, text: str, objective: float | None, timed_out: bool) -> str:
    if timed_out:
        return "external_timeout"
    low = text.lower()
    if solver == "GLPK":
        if "integer optimal solution found" in low or "status: integer optimal" in low:
            return "optimal"
        if "integer non-optimal" in low or "status: integer feasible" in low:
            return "feasible_limit" if objective is not None else "timeout_no_solution"
        if "infeasible" in low:
            return "infeasible"
    elif solver == "CBC":
        if "optimal solution found" in low or re.search(r"optimal\s*-\s*objective value", low):
            return "optimal"
        if "stopped on time limit" in low or "exiting on maximum time" in low:
            return "feasible_limit" if objective is not None else "timeout_no_solution"
        if "problem is infeasible" in low or "integer infeasible" in low:
            return "infeasible"
    else:
        if re.search(r"model status\s*:\s*optimal\b", low):
            return "optimal"
        if "time limit reached" in low or "time limit exceeded" in low:
            return "feasible_limit" if objective is not None else "timeout_no_solution"
        if re.search(r"model status\s*:\s*infeasible\b", low):
            return "infeasible"
    return "unclassified"


def solve_command(solver: str, binary: Path, model: Path, solution: Path, time_limit: int) -> list[str]:
    if solver == "GLPK":
        return [str(binary), "--freemps", str(model), "--tmlim", str(time_limit), "-o", str(solution)]
    if solver == "CBC":
        return [str(binary), str(model), "-threads", "1", "-seconds", str(time_limit), "-solve", "-solution", str(solution)]
    return [
        str(binary), "--threads", "1", "--time_limit", str(time_limit),
        "--solution_file", str(solution), str(model),
    ]


def write_summary(path: Path, rows: list[dict[str, object]]) -> None:
    counts: dict[tuple[str, str], dict[str, int]] = {}
    for row in rows:
        key = (str(row["solver"]), str(row["version"]))
        status_counts = counts.setdefault(key, {})
        status = str(row["status"])
        status_counts[status] = status_counts.get(status, 0) + 1
    lines = [
        "# Solver smoke matrix (preliminary)",
        "",
        "> These single-run checks validate build, input parsing, solver status and objective extraction. They are not comparative performance results; the time limit is a guard, not the final protocol.",
        "",
        f"Rows: {len(rows)} solver-version-instance combinations. Wall times are single exploratory observations.",
        "",
        "| Solver | Version | Instance | Build | Status | Objective | Wall (s) | Reference |",
        "|---|---:|---|---|---|---:|---:|---|",
    ]
    for row in sorted(rows, key=lambda item: (str(item["solver"]), str(item["version"]), str(item["instance"]))):
        objective = row.get("objective") or "—"
        elapsed = row.get("elapsed_seconds") or "—"
        lines.append(
            f"| {row['solver']} | {row['version']} | {row['instance']} | {row.get('build_status', 'unknown')} | "
            f"{row.get('status', 'unknown')} | {objective} | {elapsed} | {row.get('reference_check', 'unknown')} |"
        )
    lines.extend([
        "",
        "Status counts by solver-version:",
        "",
        "| Solver | Version | Status counts |",
        "|---|---:|---|",
    ])
    for (solver, version), status_counts in sorted(counts.items()):
        rendered = ", ".join(f"{key}: {value}" for key, value in sorted(status_counts.items()))
        lines.append(f"| {solver} | {version} | {rendered} |")
    lines.extend(["", "See `results.csv`, `manifest.json`, and `raw/` for the complete record."])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    try:
        time_limit = int(os.environ.get("SMOKE_TIME_LIMIT_SECONDS", "60"))
        seed = int(os.environ.get("SMOKE_SEED", "20261105"))
    except ValueError:
        print("SMOKE_TIME_LIMIT_SECONDS and SMOKE_SEED must be integers", file=sys.stderr)
        return 2
    if time_limit <= 0:
        print("SMOKE_TIME_LIMIT_SECONDS must be positive", file=sys.stderr)
        return 2

    stamp = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
    project_commit = optional_command(["git", "rev-parse", "HEAD"])
    git_status_before = optional_command(["git", "status", "--porcelain"])
    output = Path(os.environ.get("SMOKE_OUT_DIR", ROOT / "data" / "runs" / f"smoke-{stamp}"))
    if not output.is_absolute():
        output = ROOT / output
    output.mkdir(parents=True, exist_ok=False)
    (output / "raw").mkdir()
    (output / "build").mkdir()
    log(f"Smoke run directory: {output}")
    log(f"Settings: time_limit={time_limit}s, seed={seed}; targets={len(TARGETS)}, instances={len(INSTANCES)}")

    nix_prefix = ["nix"]
    if os.environ.get("SMOKE_OFFLINE", "0").lower() in {"1", "true", "yes"}:
        nix_prefix.append("--offline")
        log("Offline mode enabled: Nix will use only cached inputs, substitutes, and store paths")
    nix_prefix.extend(["--extra-experimental-features", " ".join(FEATURES)])
    rows: list[dict[str, object]] = []
    built: list[tuple[str, str, str, Path]] = []
    for solver, version, attr, executable, version_arg in TARGETS:
        log(f"Building {solver} {version} from .#{attr}")
        build_output, build_code, _ = run_streamed(
            nix_prefix + ["build", "--no-update-lock-file", "--print-build-logs", "--no-link", "--print-out-paths", f".#{attr}"],
            output / "build" / f"{attr}.log",
        )
        plain_build_output = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", build_output)
        _, version, _, _, _ = next(target for target in TARGETS if target[2] == attr)
        expected_store_name = f"-{ {'GLPK': 'glpk', 'CBC': 'cbc', 'HiGHS': 'highs'}[solver] }-{version}"
        store_paths = [
            line.strip() for line in plain_build_output.replace("\r", "\n").splitlines()
            if line.strip().startswith("/nix/store/") and line.strip().endswith(expected_store_name)
        ]
        if build_code != 0 or len(store_paths) != 1:
            for instance in INSTANCES:
                rows.append({
                    "solver": solver, "version": version, "instance": instance,
                    "build_attr": attr, "build_status": "failed", "status": "not_run",
                    "exit_code": build_code, "elapsed_seconds": "", "objective": "",
                    "reference_check": "not_run", "store_path": "",
                })
            continue
        store_path = Path(store_paths[0])
        binary = store_path / "bin" / executable
        if not binary.is_file():
            for instance in INSTANCES:
                rows.append({
                    "solver": solver, "version": version, "instance": instance,
                    "build_attr": attr, "build_status": "missing_executable", "status": "not_run",
                    "exit_code": "", "elapsed_seconds": "", "objective": "",
                    "reference_check": "not_run", "store_path": str(store_path),
                })
            continue
        log(f"Checking binary version for {solver} {version} at {binary}")
        version_result = run([str(binary), version_arg], timeout=20, input_text="")
        version_text = version_result.stdout + version_result.stderr
        (output / "raw" / f"{attr}.version.txt").write_text(version_text, encoding="utf-8")
        if version_result.returncode != 0 or not version_matches(solver, version, version_text):
            log(f"ERROR: {solver} expected {version}; version check failed. See raw/{attr}.version.txt")
            for instance in INSTANCES:
                rows.append({
                    "solver": solver, "version": version, "instance": instance,
                    "build_attr": attr, "build_status": "version_mismatch", "status": "not_run",
                    "exit_code": version_result.returncode, "elapsed_seconds": "", "objective": "",
                    "reference_check": "not_run", "store_path": str(store_path),
                })
            continue
        log(f"Build and version check passed: {solver} {version} -> {store_path}")
        built.append((solver, version, attr, store_path))

    cases = [(solver, version, attr, store_path, instance) for solver, version, attr, store_path in built for instance in INSTANCES]
    random.Random(seed).shuffle(cases)
    log(f"Starting {len(cases)} solver-instance runs in seeded randomized order")
    case_index = 0
    for solver, version, attr, store_path, instance in cases:
        case_index += 1
        model = ROOT / "data" / "processed" / "orlib-mps" / f"{instance}.mps"
        if not model.is_file():
            raise FileNotFoundError(f"missing MPS input: {model}")
        case_dir = output / "raw" / attr / instance
        case_dir.mkdir(parents=True, exist_ok=True)
        solution = case_dir / "solution.txt"
        binary = store_path / "bin" / {"GLPK": "glpsol", "CBC": "cbc", "HiGHS": "highs"}[solver]
        command = solve_command(solver, binary, model, solution, time_limit)
        log(f"Run {case_index}/{len(cases)}: {solver} {version} on {instance}; limit={time_limit}s")
        started = time.monotonic()
        combined, exit_code, timed_out = run_streamed(
            command, case_dir / "combined.log", timeout=time_limit + 10, heartbeat_seconds=10,
        )
        elapsed = time.monotonic() - started
        if solution.exists():
            combined += "\n" + solution.read_text(encoding="utf-8", errors="replace")
        objective = objective_from(combined, solver)
        status = classify(solver, combined, objective, timed_out)
        if instance in KNOWN_OPTIMA and objective is not None:
            reference_check = "match" if abs(objective - KNOWN_OPTIMA[instance]) < 1e-6 else "mismatch"
        else:
            reference_check = "not_applicable"
        rows.append({
            "order": case_index, "solver": solver, "version": version, "instance": instance,
            "build_attr": attr, "build_status": "ok", "status": status,
            "exit_code": exit_code, "elapsed_seconds": f"{elapsed:.6f}",
            "objective": "" if objective is None else f"{objective:.12g}",
            "reference_check": reference_check, "store_path": str(store_path),
            "model_sha256": sha256(model), "command": shlex.join(command),
        })
        log(f"Completed {case_index}/{len(cases)}: {solver} {version} {instance}: {status}; objective={objective}; wall={elapsed:.3f}s; exit={exit_code}")

    fields = ["order", "solver", "version", "instance", "build_attr", "build_status", "status", "exit_code", "elapsed_seconds", "objective", "reference_check", "store_path", "model_sha256", "command"]
    with (output / "results.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

    metadata = {
        "purpose": "preliminary single-run solver smoke matrix; not final comparative results",
        "timestamp_local": stamp,
        "project_commit": project_commit,
        "git_status_before_run": git_status_before,
        "nix_version": optional_command(["nix", "--version"]),
        "uname": optional_command(["uname", "-a"]),
        "kernel_build": optional_command(["bash", "-c", "cat /proc/version"]),
        "os_release": optional_command(["bash", "-c", "cat /etc/os-release"]),
        "cpu_model": optional_command(["bash", "-lc", "grep -m1 'model name' /proc/cpuinfo"]),
        "timeout_seconds": time_limit,
        "randomization_seed": seed,
        "flake_nix_sha256": sha256(ROOT / "flake.nix"),
        "flake_lock_sha256": sha256(ROOT / "flake.lock"),
        "instances": INSTANCES,
        "mps_sha256": {name: sha256(ROOT / "data" / "processed" / "orlib-mps" / f"{name}.mps") for name in INSTANCES},
        "target_matrix": [{"solver": s, "version": v, "flake_attr": a} for s, v, a, _, _ in TARGETS],
    }
    (output / "manifest.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    write_summary(output / "summary.md", rows)
    log(f"Smoke matrix artifacts: {output.relative_to(ROOT) if output.is_relative_to(ROOT) else output}")
    failed = any(
        row.get("build_status") != "ok"
        or row.get("status") in {"unclassified", "infeasible"}
        or row.get("reference_check") == "mismatch"
        for row in rows
    )
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted. Nix store outputs remain cached; inspect the run directory logs before restarting.")
        raise SystemExit(130)
