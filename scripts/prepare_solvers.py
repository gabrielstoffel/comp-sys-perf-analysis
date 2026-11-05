#!/usr/bin/env python3
"""Build and verify every pinned solver target, reusing Nix store outputs."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from provenance import tree_state
from solver_targets import FEATURES, TARGETS, probe_version


ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def log(message: str) -> None:
    now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[{now}] {message}", flush=True)


def run_build(command: list[str], logfile: Path) -> tuple[int, str]:
    """Stream Nix output to the terminal and preserve a per-target log."""
    logfile.parent.mkdir(parents=True, exist_ok=True)
    log(f"START {shlex.join(command)}")
    with logfile.open("w", encoding="utf-8") as output:
        output.write(f"COMMAND: {shlex.join(command)}\n")
        output.flush()
        process = subprocess.Popen(
            command,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )
        assert process.stdout is not None
        captured: list[str] = []
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            output.write(line)
            output.flush()
            captured.append(line)
        code = process.wait()
        output.write(f"\nEXIT_CODE: {code}\n")
    log(f"END exit={code} log={logfile}")
    return code, "".join(captured)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the six pinned solver releases and keep stable Nix GC roots."
    )
    parser.add_argument(
        "--offline", action="store_true",
        help="use only locally cached Nix inputs and build dependencies",
    )
    parser.add_argument(
        "--rebuild", action="store_true",
        help="ask Nix to rebuild outputs instead of accepting cached build results",
    )
    parser.add_argument(
        "--out-dir", type=Path, default=None,
        help="where to write the preparation record (default: data/runs/prepare-solvers-<stamp>)",
    )
    args = parser.parse_args()

    stamp = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
    run_dir = args.out_dir or ROOT / "data" / "runs" / f"prepare-solvers-{stamp}"
    if not run_dir.is_absolute():
        run_dir = Path.cwd() / run_dir
    run_dir.mkdir(parents=True, exist_ok=False)
    shown = run_dir.relative_to(ROOT) if run_dir.is_relative_to(ROOT) else run_dir
    roots_dir = ROOT / ".nix-roots"
    roots_dir.mkdir(exist_ok=True)

    # NIX lets a non-default Nix wrapper be used (e.g. scripts/nix-userns.sh setups).
    nix = shlex.split(os.environ.get("NIX", "nix"))
    if args.offline:
        nix.append("--offline")
    nix.extend(["--extra-experimental-features", " ".join(FEATURES), "build"])
    nix.append("--no-update-lock-file")
    if args.rebuild:
        nix.append("--rebuild")

    log(f"Preparation record: {shown}")
    log(f"Targets: {len(TARGETS)}; cached outputs are reused unless --rebuild is supplied")
    if args.offline:
        log("Offline mode: sources and dependencies must already be cached")

    records: list[dict[str, str | int | bool]] = []
    failed = False
    for target in TARGETS:
        solver, version, attr, executable = target.solver, target.version, target.attr, target.executable
        link = roots_dir / attr
        command = nix + ["--print-build-logs", "--print-out-paths", "--out-link", str(link), f".#{attr}"]
        log(f"Preparing {solver} {version}; Nix root: {link.relative_to(ROOT)}")
        code, _ = run_build(command, run_dir / f"{attr}.build.log")
        store_path = link.resolve() if link.exists() else None
        version_text = ""
        version_ok = False
        if code == 0 and store_path is not None:
            binary = store_path / "bin" / executable
            if binary.is_file():
                # Solve a tiny probe model and read the banner: HiGHS 1.2.2 has no --version.
                version_ok, version_text = probe_version(target, binary)
                (run_dir / f"{attr}.version.txt").write_text(version_text, encoding="utf-8")
        record = {
            "solver": solver,
            "version": version,
            "flake_attribute": attr,
            "build_exit_code": code,
            "store_path": str(store_path) if store_path else "",
            "gc_root": str(link.relative_to(ROOT)) if link.exists() else "",
            "reported_version_expected": target.reported_version,
            "version_check_passed": version_ok,
            "version_output": version_text.strip(),
            "build_log": f"{attr}.build.log",
        }
        records.append(record)
        if code != 0 or not version_ok:
            failed = True
            log(f"FAILED {solver} {version}: build_exit={code}, version_check={version_ok}")
        else:
            log(f"READY {solver} {version}: {store_path}")

    manifest = {
        "purpose": "prepare and verify pinned solver binaries; no benchmark measurements",
        "timestamp_local": stamp,
        "nix_version": subprocess.run(
            nix[:1] + ["--version"], cwd=ROOT, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False,
        ).stdout.strip(),
        "flake_nix_sha256": sha256(ROOT / "flake.nix"),
        "flake_lock_sha256": sha256(ROOT / "flake.lock"),
        "provenance": tree_state(ROOT),
        "offline": args.offline,
        "forced_rebuild": args.rebuild,
        "targets": records,
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"Preparation manifest: {shown}/manifest.json")
    if failed:
        log("One or more targets failed. Inspect the corresponding build log and version output.")
        return 1
    log("All six solver binaries are ready. Future runs can reuse .nix-roots/ without compiling.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted. Completed Nix outputs remain cached; inspect the preparation logs.")
        raise SystemExit(130)
