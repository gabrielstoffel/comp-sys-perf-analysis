#!/usr/bin/env python3
"""Build each solver target and verify it works and was built by the right GCC.

For every selected target, in order:

1. evaluate the store path from the catalogue;
2. dry-run the build; if part of the toolchain is missing from the binary cache
   (an old GCC would be compiled from bootstrap, hours of work), skip the target
   unless ``--allow-toolchain-build``;
3. build with a GC root under ``.nix-roots/<attr>``;
4. **probe**: solve the minimal model and require the banner version and the
   optimal objective (pipeline.solvers.solvers.probe);
5. **compiler**: require the catalogue's expected GCC in the binary's ELF
   ``.comment`` (pipeline.solvers.solvers.check_compiler);
6. rewrite ``manifest.json`` atomically after each target, so an interrupted run
   still records what was done.

Run from the checkout. ``NIX`` may hold a wrapper command (e.g. a rootless Nix
setup); it is split and used as the prefix of every Nix call.
"""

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

from pipeline.logger import Logger
from pipeline.solvers.solvers import (
    NIX_FEATURES, SolverTarget, check_compiler, load_catalog, probe, select_targets,
)

ROOT = Path(__file__).resolve().parents[4]


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _run_logged(command: list[str], logfile: Path, log: Logger, kind: str,
                **fields) -> tuple[int, str]:
    logfile.parent.mkdir(parents=True, exist_ok=True)
    log.info(f"{kind}.started", command=shlex.join(command), **fields)
    captured: list[str] = []
    with logfile.open("w", encoding="utf-8") as out:
        out.write(f"COMMAND: {shlex.join(command)}\n\n")
        out.flush()
        proc = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            out.write(line)
            captured.append(line)
        code = proc.wait()
        out.write(f"\nEXIT_CODE: {code}\n")
    log.info(f"{kind}.finished", exit_code=code, **fields)
    return code, "".join(captured)


def _pending_toolchain(dry_run_output: str, target: SolverTarget) -> list[str]:
    """Derivations Nix would build other than the solver itself and source fetches.

    A non-empty list means the toolchain is not cached and would be compiled.
    """
    own = f"-{target.solver.lower()}-{target.version}.drv"
    pending: list[str] = []
    listing = False
    for line in dry_run_output.splitlines():
        if "will be built" in line:
            listing = True
            continue
        if listing and line.strip().startswith("/nix/store/"):
            path = line.strip()
            is_source = path.endswith("-source.drv") or ".tar." in path or path.endswith(".tgz.drv")
            if not (path.endswith(own) or is_source):
                pending.append(path)
            continue
        listing = False
    return pending


def _nix_base(args: argparse.Namespace) -> list[str]:
    nix = shlex.split(os.environ.get("NIX", "nix"))
    if args.offline:
        nix.append("--offline")
    nix += ["--extra-experimental-features", " ".join(NIX_FEATURES)]
    return nix


def _provenance(nix: list[str]) -> dict:
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=ROOT, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, check=False).stdout.strip()
    instrument = ["flake.nix", "flake.lock", "etapa2/src"]
    changed = [line for line in git("status", "--porcelain", *instrument).splitlines() if line]
    nix_version = subprocess.run(nix[:1] + ["--version"], cwd=ROOT, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 check=False).stdout.strip()
    return {
        "commit": git("rev-parse", "HEAD"),
        "instrument_clean": not changed,
        "changed_instrument_files": changed,
        "flake_nix_sha256": _sha256(ROOT / "flake.nix"),
        "flake_lock_sha256": _sha256(ROOT / "flake.lock"),
        "nix_version": nix_version,
        "nix_command": nix,
    }


def _target_record(target: SolverTarget) -> dict:
    return {
        "attr": target.attr, "solver": target.solver, "version": target.version,
        "toolchain": target.toolchain, "compiler_expected": target.compiler,
        "expected_out_path": str(target.out_path), "status": "pending",
        "gc_root": f".nix-roots/{target.attr}", "build_exit_code": None,
        "store_path": "", "probe": None, "compiler": None,
        "logs": {"dry_run": f"{target.attr}.dry-run.log", "build": f"{target.attr}.build.log",
                 "probe": f"{target.attr}.probe.txt"},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--targets", default="all",
                        help="all (default), current, era, solver:<NAME>, or comma-separated attrs")
    parser.add_argument("--allow-toolchain-build", action="store_true",
                        help="build even when the dry run shows toolchain derivations missing from cache")
    parser.add_argument("--cores", type=int, default=None,
                        help="pass --cores N to Nix (limit compile parallelism / memory)")
    parser.add_argument("--offline", action="store_true", help="use only locally cached Nix inputs")
    parser.add_argument("--rebuild", action="store_true", help="ask Nix to rebuild and compare")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="record directory (default: data/runs/prepare-<stamp>)")
    args = parser.parse_args(argv)

    nix = _nix_base(args)
    stamp = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
    run_dir = args.out_dir or ROOT / "data" / "runs" / f"prepare-{stamp}"
    if not run_dir.is_absolute():
        run_dir = Path.cwd() / run_dir
    run_dir.mkdir(parents=True, exist_ok=False)
    roots = ROOT / ".nix-roots"
    roots.mkdir(exist_ok=True)
    log_file = (run_dir / "log.jsonl").open("w", encoding="utf-8")
    log = Logger(log_file, sys.stderr)

    # Catalogue load and selection are instrument steps: log them (and any
    # failure) to the record before anything is built.
    try:
        catalog = load_catalog(
            nix=nix[:1] + ["--extra-experimental-features", " ".join(NIX_FEATURES)],
            log=log)
        targets = select_targets(catalog, args.targets, log=log)
    except Exception as error:  # noqa: BLE001 - surface any catalogue/selection error
        log.error("prepare_solvers.failed", reason=str(error))
        log_file.close()
        parser.error(str(error))

    build_opts: list[str] = ["build", "--no-update-lock-file", "--print-build-logs",
                             "--print-out-paths"]
    if args.rebuild:
        build_opts.append("--rebuild")
    if args.cores is not None:
        build_opts += ["--option", "cores", str(args.cores)]

    manifest = {
        "format_version": 1,
        "purpose": "prepare and verify solver binaries; no benchmark measurements",
        "status": "running",
        "started": stamp,
        "updated": stamp,
        "selection": args.targets,
        "options": {"allow_toolchain_build": args.allow_toolchain_build,
                    "cores": args.cores, "offline": args.offline, "rebuild": args.rebuild},
        "provenance": _provenance(nix),
        "targets": [_target_record(t) for t in targets],
    }
    by_attr = {t.attr: rec for t, rec in zip(targets, manifest["targets"])}

    def flush(status: str) -> None:
        manifest["status"] = status
        manifest["updated"] = dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")
        _write_atomic(run_dir / "manifest.json", json.dumps(manifest, indent=2) + "\n")
        log.info("manifest.written", path=str(run_dir / "manifest.json"), status=status)

    log.info("prepare_solvers.started", selection=args.targets, out_dir=str(run_dir),
             targets=[t.attr for t in targets])
    flush("running")

    failed = False
    try:
        for target in targets:
            rec = by_attr[target.attr]
            log.info("prepare_target.started", attr=target.attr, solver=target.solver,
                     version=target.version, toolchain=target.toolchain)
            link = roots / target.attr

            dry_cmd = nix + ["build", "--dry-run", f".#{target.attr}"]
            dry = subprocess.run(dry_cmd, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, check=False)
            _write_atomic(run_dir / f"{target.attr}.dry-run.log",
                          f"COMMAND: {shlex.join(dry_cmd)}\n\n{dry.stdout}\nEXIT_CODE: {dry.returncode}\n")
            pending = _pending_toolchain(dry.stdout, target)
            if pending and not args.allow_toolchain_build:
                log.warn("toolchain.not_cached", attr=target.attr, derivations=pending)
                rec["status"] = "skipped"
                rec["toolchain_derivations_to_build"] = pending
                failed = True
                log.warn("prepare_target.finished", attr=target.attr, status="skipped")
                flush("running")
                continue
            log.info("toolchain.cached", attr=target.attr)

            code, _ = _run_logged(nix + build_opts + ["--out-link", str(link), f".#{target.attr}"],
                                  run_dir / f"{target.attr}.build.log", log, "build_solver",
                                  attr=target.attr)
            rec["build_exit_code"] = code
            store_path = link.resolve() if link.exists() else None
            rec["store_path"] = str(store_path) if store_path else ""
            if code != 0 or store_path is None:
                rec["status"] = "failed"
                failed = True
                log.error("prepare_target.finished", attr=target.attr, status="failed")
                flush("running")
                continue

            binary = store_path / "bin" / target.executable
            probe_result = probe(target, binary, log=log)
            (run_dir / f"{target.attr}.probe.txt").write_text(probe_result.output, encoding="utf-8")
            rec["probe"] = {"ok": probe_result.ok, "banner_version": probe_result.banner_version,
                            "objective": probe_result.objective, "exit_code": probe_result.exit_code}

            compiler_result = check_compiler(target, store_path, log=log)
            rec["compiler"] = {"expected": compiler_result.expected,
                               "found": compiler_result.found, "ok": compiler_result.ok}

            if probe_result.ok and compiler_result.ok:
                rec["status"] = "ready"
                log.info("prepare_target.finished", attr=target.attr, status="ready",
                         store_path=rec["store_path"])
            else:
                rec["status"] = "mismatch"
                failed = True
                log.error("prepare_target.finished", attr=target.attr, status="mismatch",
                          store_path=rec["store_path"])
            flush("running")
    except KeyboardInterrupt:
        log.warn("prepare_solvers.interrupted")
        flush("interrupted")
        log_file.close()
        return 130

    ready = sum(1 for r in manifest["targets"] if r["status"] == "ready")
    flush("completed")
    log.info("prepare_solvers.finished", ready=ready, total=len(targets), failed=failed)
    log_file.close()
    print(f"\n{ready}/{len(targets)} targets ready. Record: {run_dir}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
