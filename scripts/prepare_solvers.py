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
from solver_targets import FEATURES, Target, probe_version, select_targets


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


def toolchain_builds(nix_build: list[str], target: Target, logfile: Path) -> tuple[bool, list[str]]:
    """Dry-run the build. Returns (dry run ok, derivations Nix would build other
    than the solver itself and its source downloads). A non-empty list means part
    of the toolchain is not in the binary cache and would be compiled from
    bootstrap, which for an old nixpkgs takes hours and often fails."""
    command = nix_build + ["--dry-run", f".#{target.attr}"]
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, check=False)
    logfile.write_text(f"COMMAND: {shlex.join(command)}\n{result.stdout}\nEXIT_CODE: {result.returncode}\n",
                       encoding="utf-8")
    return result.returncode == 0, pending_toolchain(result.stdout, target)


def pending_toolchain(dry_run_output: str, target: Target) -> list[str]:
    """Derivations listed under "will be built" other than the solver itself and
    source downloads (fixed-output fetches of tarballs)."""
    own = f"-{target.solver.lower()}-{target.version}.drv"
    pending, listing = [], False
    for line in dry_run_output.splitlines():
        if "will be built" in line:
            listing = True
            continue
        if listing and line.startswith("  /nix/store/"):
            path = line.strip()
            source_fetch = path.endswith("-source.drv") or ".tar." in path or path.endswith(".tgz.drv")
            if not (path.endswith(own) or source_fetch):
                pending.append(path)
            continue
        listing = False
    return pending


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build the pinned solver releases and keep stable Nix GC roots."
    )
    parser.add_argument(
        "--targets", default="current",
        help="current (default: six builds with the pinned nixpkgs), era (old releases with "
             "their era compiler, specs/decisions/004-toolchain.md), all, or comma-separated flake attributes",
    )
    parser.add_argument(
        "--allow-toolchain-build", action="store_true",
        help="build even when the dry run shows toolchain derivations missing from the binary cache",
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
    try:
        targets = select_targets(args.targets)
    except ValueError as error:
        parser.error(str(error))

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
    log(f"Targets ({args.targets}): {', '.join(t.attr for t in targets)}; "
        "cached outputs are reused unless --rebuild is supplied")
    if args.offline:
        log("Offline mode: sources and dependencies must already be cached")

    records: list[dict[str, str | int | bool]] = []
    failed = False
    for target in targets:
        solver, version, attr, executable = target.solver, target.version, target.attr, target.executable
        link = roots_dir / attr
        dry_ok, pending = toolchain_builds([x for x in nix if x != "--rebuild"], target,
                                           run_dir / f"{attr}.dry-run.log")
        if pending and not args.allow_toolchain_build:
            log(f"SKIPPED {solver} {version} ({attr}): {len(pending)} toolchain derivations are not in the "
                f"binary cache and would be compiled; see {attr}.dry-run.log (override: --allow-toolchain-build)")
            records.append({"solver": solver, "version": version, "flake_attribute": attr,
                            "toolchain": target.toolchain, "build_exit_code": None, "store_path": "",
                            "skipped": "toolchain_not_cached", "toolchain_derivations_to_build": pending,
                            "version_check_passed": False, "dry_run_log": f"{attr}.dry-run.log"})
            failed = True
            continue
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
            "toolchain": target.toolchain,
            "dry_run_ok": dry_ok,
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
        "target_selection": args.targets,
        "targets": records,
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    log(f"Preparation manifest: {shown}/manifest.json")
    if failed:
        log("One or more targets failed. Inspect the corresponding build log and version output.")
        return 1
    log(f"All {len(targets)} solver binaries are ready. Future runs can reuse .nix-roots/ without compiling.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted. Completed Nix outputs remain cached; inspect the preparation logs.")
        raise SystemExit(130)
