#!/usr/bin/env python3
"""Run a whole experimental design: measure every cell, in order, with resume.

This is the campaign runner (feature 003, R9–R12). It reads a design CSV — the
DOE directive, one row per planned run (pipeline.design.design) — and runs the rows in
the file's order. It does not choose factors, levels, order or seeds; it obeys
the design and records each run against the row that produced it.

For each row, in order:

1. resolve the build once per target and reuse it across repetitions
   (pipeline.solvers.solvers.resolve: build, probe-solve, compiler check);
2. look up the instance's MPS and its committed hash (pipeline.instances.instances);
3. build the solver's command (pipeline.solvers.command);
4. run the cell under GNU time and the external watchdog (pipeline.harness.harness);
5. write the raw record of the run, intact, under ``raw/<run_id>/``.

What the runner does NOT do: read status, objective, gap or nodes. Those are
derived at analysis time from the raw output this runner preserves (decision
D7). ``runs.csv`` holds the design columns and the objective measurements
(time, CPU, RSS, exit, watchdog), not a normalised result.

Resume (``--resume <dir>``) continues an interrupted campaign: run_ids whose
raw record is already complete are skipped and never rewritten (R10). The
manifest records provenance (commit, clean instrument tree, Nix, host) and the
campaign's state (running / completed / interrupted).

Every code path logs a structured event (pipeline.logger): the campaign's
start, resume and finish, each Nix build, each cell started/recorded/skipped/
failed, and every manifest write. The only silence is inside the timed solve,
which pipeline.harness.harness keeps logging-free so it cannot perturb the measurement.

Run from the checkout. ``NIX`` may hold a wrapper command (rootless Nix); it is
split and used as the prefix of every Nix call, as in prepare_solvers.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import platform
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from pipeline.solvers.command import build_command, rejected_options
from pipeline.design.design import Design, DesignRow, load_design
from pipeline.harness.harness import Measurement, run_cell
from pipeline.instances.instances import InstanceSet, load_instance_set, read_expected
from pipeline.logger import Logger
from pipeline.solvers.solvers import NIX_FEATURES, SolverBuild, SolverTarget, load_catalog, resolve

ROOT = Path(__file__).resolve().parents[4]

# The columns of runs.csv: the design row, then the objective measurements, then
# where the raw record lives. No status or objective — that is analysis (D7).
RESULT_COLUMNS = (
    "run_id", "order", "solver", "version", "build_attr", "instance",
    "repetition", "solver_seed", "time_limit_seconds",
    "wall_seconds", "cpu_user_seconds", "cpu_sys_seconds", "max_rss_kib",
    "watchdog_limit_seconds", "watchdog_fired", "termination", "exit_code",
    "mps_sha256", "store_path", "raw",
)


@dataclass(frozen=True)
class Campaign:
    """Everything fixed for the whole campaign, so one row only needs itself.

    Loaded once in _prepare and passed to each cell; the design rows, the resume
    set and the manifest are loop state and stay in _run_campaign.
    """

    nix: list[str]
    run_dir: Path
    catalog: dict[str, SolverTarget]
    instances: InstanceSet
    gnu_time: Path
    watchdog_grace: float
    log: Logger


def main(argv: list[str] | None = None) -> int:
    # Read the command-line arguments.
    parser = _build_parser()
    args = parser.parse_args(argv)

    # Decide where the campaign lives. A fresh campaign gets a new directory; a
    # --resume campaign reuses the one that was given.
    nix = _nix_base()
    run_dir = _campaign_dir(args)
    resuming = args.resume is not None

    # Create the campaign directory and the raw/ folder inside it. When we are
    # resuming they already exist, so that is allowed.
    if resuming:
        run_dir.mkdir(parents=True, exist_ok=True)
    else:
        run_dir.mkdir(parents=True, exist_ok=False)
    raw_dir = run_dir / "raw"
    raw_dir.mkdir(exist_ok=True)

    # Open the event log. A fresh campaign starts a new file ("w"); a resumed one
    # appends to the existing file ("a") so earlier events are kept.
    events_path = run_dir / "events.jsonl"
    if resuming:
        log_mode = "a"
    else:
        log_mode = "w"
    log_file = events_path.open(log_mode, encoding="utf-8")

    with log_file:
        log = Logger(log_file, sys.stderr)
        log.info("campaign.opened", out_dir=str(run_dir), resuming=resuming)

        # Load everything the campaign needs. If this fails the design is never
        # run: the error goes to the log and then argparse prints it and exits.
        try:
            campaign, design = _prepare(args, nix, run_dir, log)
        except Exception as error:  # noqa: BLE001 - surface any setup failure to the record
            log.error("harness.failed", reason=str(error))
            parser.error(str(error))

        # Start the manifest (provenance + host + state) and write it once.
        manifest = _new_manifest(args, design, nix)
        _write_manifest(run_dir, manifest, log, status="running")

        # Work out which runs are already finished, so a resumed campaign skips
        # them. A fresh campaign has nothing to skip.
        if resuming:
            already_done = _completed_run_ids(run_dir)
            log.info("harness.resumed", skipped_run_ids=sorted(already_done))
        else:
            already_done = set()

        log.info("harness.started", design=str(args.design), out_dir=str(run_dir),
                 cells=len(design.rows), watchdog_grace=args.watchdog_grace)

        # Run every row of the design and return the process exit code.
        return _run_campaign(campaign, design, manifest, already_done)


def _run_campaign(campaign: Campaign, design: Design, manifest: dict,
                  already_done: set[str]) -> int:
    """Run every design row, append each to runs.csv, keep the manifest current.

    An interrupted campaign leaves status ``interrupted`` and a complete
    runs.csv/raw for every cell that finished, so --resume can continue. One
    bad cell is logged and counted, not fatal (P6).
    """
    log = campaign.log

    # Remember which builds we have already resolved, so each target is built
    # once and reused across its repetitions. Count the runs and the errors.
    builds: dict[str, SolverBuild] = {}
    runs = 0
    errors = 0

    # Open runs.csv for appending, so a resumed campaign keeps the rows it
    # already wrote. Write the header only when the file is still empty.
    results = campaign.run_dir / "runs.csv"
    handle = results.open("a", newline="", encoding="utf-8")
    with handle:
        writer = csv.DictWriter(handle, fieldnames=list(RESULT_COLUMNS))
        if _is_empty(results):
            writer.writeheader()

        try:
            for row in design.rows:
                # Skip a row that a previous (resumed) campaign already finished.
                if row.run_id in already_done:
                    log.info("run.skipped", run_id=row.run_id, reason="already recorded")
                    continue

                # Run the one cell. A failure here is recorded and counted, but
                # it does not stop the campaign (P6): the next row still runs.
                try:
                    build = _resolve_once(builds, campaign, row)
                    result = _run_one(campaign, build, row)

                    record = _result_record(row, build, campaign.instances, result)
                    writer.writerow(record)
                    handle.flush()          # runs.csv on disk tracks what finished

                    runs = runs + 1
                    log.info("run.recorded", run_id=row.run_id, order=row.order, runs=runs)
                except Exception as error:  # noqa: BLE001 - one bad cell is data, not fatal
                    errors = errors + 1
                    log.error("run_cell.failed", run_id=row.run_id, attr=row.build_attr,
                              instance=row.instance, reason=str(error))

                # Keep the manifest's running tally up to date after every row.
                manifest["counts"] = {"runs": runs, "errors": errors}
                _write_manifest(campaign.run_dir, manifest, log, status="running")
        except KeyboardInterrupt:
            # Ctrl-C: record that we stopped early, then leave. --resume can
            # continue from here because every finished row is already on disk.
            log.warn("harness.interrupted", runs=runs, errors=errors)
            _write_manifest(campaign.run_dir, manifest, log, status="interrupted")
            return 130

    # Every row has been handled. Mark the campaign done and report the totals.
    _write_manifest(campaign.run_dir, manifest, log, status="completed")
    log.info("harness.finished", runs=runs, errors=errors, out_dir=str(campaign.run_dir))
    print(f"\n{runs} runs, {errors} errors. Campaign: {campaign.run_dir}")

    if errors > 0:
        return 1
    return 0


# --- setup, before any cell is measured --------------------------------------


def _prepare(args: argparse.Namespace, nix: list[str], run_dir: Path,
             log: Logger) -> tuple[Campaign, Design]:
    """Load everything the campaign needs: catalogue, instances, design, GNU time.

    Each sub-step logs its own progress and failure; a problem here raises before
    any cell is measured, so an inconsistent design never runs (R9b, P6).
    """
    catalog = load_catalog(nix=nix, log=log)

    # Verify every built instance's hash up front (nine small files); the design
    # is then validated against this same set.
    instances = load_instance_set(_nix_build_path(nix, ".#instances", log),
                                  read_expected().keys(), log=log)
    design = load_design(args.design, catalog, instances.models, log=log)
    gnu_time = _gnu_time_binary(nix, log)

    campaign = Campaign(nix=nix, run_dir=run_dir, catalog=catalog, instances=instances,
                        gnu_time=gnu_time, watchdog_grace=args.watchdog_grace, log=log)
    return campaign, design


def _resolve_once(builds: dict[str, SolverBuild], campaign: Campaign,
                  row: DesignRow) -> SolverBuild:
    """Resolve a target's binary the first time it is needed, and reuse it after.

    resolve logs resolve_build.started/.finished/.failed itself; here we only
    note when a cached build is reused so the log shows no second resolve.
    """
    if row.build_attr in builds:
        campaign.log.info("resolve_build.reused", attr=row.build_attr, run_id=row.run_id)
        return builds[row.build_attr]

    build = resolve(row.build_attr, campaign.catalog, nix=campaign.nix, log=campaign.log)
    builds[row.build_attr] = build
    return build


# --- running one cell and recording it ---------------------------------------


def _run_one(campaign: Campaign, build: SolverBuild, row: DesignRow) -> Measurement:
    """Build the command, run the cell in its own raw/<run_id>/, record the run.

    The cell runs in raw/<run_id>/, so the solver's stdout, stderr, GNU time
    output and solution land there; this writes command.txt and run.json beside
    them. The solver's log is read only to catch a silently ignored option (R2).
    """
    log = campaign.log

    # Each cell runs in its own folder, raw/<run_id>/, so its artefacts never
    # collide with another cell's.
    raw = campaign.run_dir / "raw" / row.run_id
    raw.mkdir(parents=True, exist_ok=True)
    model = campaign.instances.models[row.instance]

    # Build the exact command line for this solver, and save it so the run is
    # reproducible by hand later.
    command = build_command(row.solver, build.executable, model, raw,
                            row.time_limit_seconds, row.solver_seed, log=log)
    command_line = shlex.join(command.argv) + "\n"
    (raw / "command.txt").write_text(command_line, encoding="utf-8")

    # Run the solver under GNU time and the watchdog. This writes stdout, stderr,
    # gnu-time.txt and the solution file into raw/.
    result = run_cell(build, command, raw, row.time_limit_seconds, campaign.watchdog_grace,
                      campaign.gnu_time, row.run_id, log=log)

    # Check the solver did not silently drop an option (R2). Different HiGHS
    # versions write to stdout, stderr or HiGHS.log, so read all of them.
    solver_output = _solver_output(raw)
    rejected_options(row.solver, solver_output, log=log)

    # Write run.json last: once it exists, the cell counts as finished (resume
    # uses this), so it must come after every other artefact.
    _write_run_json(raw, row, build, campaign.instances, result)
    log.info("run_record.written", run_id=row.run_id, path=str(raw))
    return result


def _solver_output(raw: Path) -> str:
    """All the text a solver printed, joined, for the option-acceptance check.

    HiGHS writes its messages to different places across versions — stdout,
    stderr, or a HiGHS.log file it opens in the working directory — so we read
    whichever of these exist and concatenate them.
    """
    parts = []
    for name in ("stdout.txt", "stderr.txt", "HiGHS.log"):
        path = raw / name
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def _write_run_json(raw: Path, row: DesignRow, build: SolverBuild,
                    instances: InstanceSet, result: Measurement) -> None:
    """The per-run identity and measurements, so P10 (compare only equals) is
    auditable later. No status or objective — that is derived in analysis (D7)."""
    record = {
        "run_id": row.run_id,
        "order": row.order,
        "design": {
            "solver": row.solver, "version": row.version, "build_attr": row.build_attr,
            "instance": row.instance, "repetition": row.repetition,
            "solver_seed": row.solver_seed, "time_limit_seconds": row.time_limit_seconds,
        },
        "identity": build.identity(),
        "mps_sha256": instances.mps_sha256[row.instance],
        "measurements": {
            "wall_seconds": result.wall_seconds,
            "cpu_user_seconds": result.cpu_user_seconds,
            "cpu_sys_seconds": result.cpu_sys_seconds,
            "max_rss_kib": result.max_rss_kib,
            "time_limit_seconds": result.time_limit_seconds,
            "watchdog_limit_seconds": result.watchdog_limit_seconds,
            "watchdog_fired": result.watchdog_fired,
            "termination": result.termination,
            "exit_code": result.exit_code,
        },
    }
    _write_atomic(raw / "run.json", json.dumps(record, indent=2) + "\n")


def _result_record(row: DesignRow, build: SolverBuild, instances: InstanceSet,
                   result: Measurement) -> dict[str, object]:
    """One runs.csv row: the design columns, the measurements, and the raw path."""
    # GLPK has no seed, so its cell carries None; write that as an empty cell.
    if row.solver_seed is None:
        seed = ""
    else:
        seed = row.solver_seed

    return {
        "run_id": row.run_id, "order": row.order, "solver": row.solver,
        "version": row.version, "build_attr": row.build_attr, "instance": row.instance,
        "repetition": row.repetition,
        "solver_seed": seed,
        "time_limit_seconds": row.time_limit_seconds,
        "wall_seconds": round(result.wall_seconds, 3),
        "cpu_user_seconds": result.cpu_user_seconds,
        "cpu_sys_seconds": result.cpu_sys_seconds,
        "max_rss_kib": result.max_rss_kib,
        "watchdog_limit_seconds": result.watchdog_limit_seconds,
        "watchdog_fired": result.watchdog_fired,
        "termination": result.termination,
        "exit_code": result.exit_code,
        "mps_sha256": instances.mps_sha256[row.instance],
        "store_path": str(build.store_path),
        "raw": f"raw/{row.run_id}",
    }


# --- resume: which run_ids are already finished ------------------------------


def _completed_run_ids(run_dir: Path) -> set[str]:
    """run_ids whose raw record is complete, so resume can skip them.

    A run is complete when its run.json exists: the runner writes run.json last,
    after the solve and every other artefact, so its presence means the cell
    finished and was recorded. A half-written cell (no run.json) is re-run.
    """
    raw = run_dir / "raw"
    if not raw.is_dir():
        return set()

    done = set()
    for child in raw.iterdir():
        run_json = child / "run.json"
        if child.is_dir() and run_json.is_file():
            done.add(child.name)
    return done


# --- runs.csv ----------------------------------------------------------------


def _is_empty(path: Path) -> bool:
    """True when runs.csv needs a header: it is absent or has no bytes yet."""
    if not path.is_file():
        return True
    return path.stat().st_size == 0


# --- Nix: build an attr and locate GNU time ----------------------------------


def _gnu_time_binary(nix: list[str], log: Logger) -> Path:
    """Build .#gnu-time and return the GNU time executable under it."""
    store_path = _nix_build_path(nix, ".#gnu-time", log)
    binary = store_path / "bin" / "time"
    if not binary.is_file():
        log.error("gnu_time.missing", store_path=str(store_path))
        raise RuntimeError(f"gnu-time has no bin/time under {store_path}")
    log.info("gnu_time.ready", binary=str(binary))
    return binary


def _nix_build_path(nix: list[str], attr: str, log: Logger) -> Path:
    """Build a flake attr (cached after prepare) and return its store path."""
    log.info("nix_build.started", attr=attr)
    command = nix + ["build", "--no-update-lock-file", "--no-link", "--print-out-paths", attr]
    result = subprocess.run(command, cwd=ROOT, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        log.error("nix_build.failed", attr=attr, stderr=result.stderr.strip())
        raise RuntimeError(f"nix build {attr} failed: {result.stderr.strip()}")

    # `nix build --print-out-paths` prints one store path per line; the attr we
    # asked for is the last line.
    printed_lines = result.stdout.strip().splitlines()
    path = Path(printed_lines[-1])
    log.info("nix_build.finished", attr=attr, store_path=str(path))
    return path


def _nix_base() -> list[str]:
    # NIX may hold a wrapper command for rootless setups; default to plain "nix".
    nix = shlex.split(os.environ.get("NIX", "nix"))
    features = " ".join(NIX_FEATURES)
    nix = nix + ["--extra-experimental-features", features]
    return nix


# --- arguments and the campaign directory ------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True,
                        help="the design CSV to run (pipeline.design.design schema)")
    parser.add_argument("--resume", type=Path, default=None, metavar="DIR",
                        help="continue the campaign in DIR, skipping completed run_ids")
    parser.add_argument("--watchdog-grace", type=float, default=15.0,
                        help="seconds past the native time limit before the watchdog kills (default 15)")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="campaign directory (default: data/runs/harness-<stamp>)")
    return parser


def _campaign_dir(args: argparse.Namespace) -> Path:
    # Resuming: reuse the directory we were told to continue.
    if args.resume is not None:
        return _absolute(args.resume)

    # Fresh campaign: use --out-dir if given, otherwise a timestamped directory
    # under data/runs/.
    if args.out_dir is not None:
        chosen = args.out_dir
    else:
        chosen = ROOT / "data" / "runs" / f"harness-{_stamp()}"
    return _absolute(chosen)


def _absolute(path: Path) -> Path:
    if path.is_absolute():
        return path
    return Path.cwd() / path


def _stamp() -> str:
    """A filesystem- and log-friendly local timestamp, e.g. 20261106T121332-0300."""
    return dt.datetime.now().astimezone().strftime("%Y%m%dT%H%M%S%z")


# --- manifest: provenance, host, campaign state ------------------------------


def _new_manifest(args: argparse.Namespace, design: Design, nix: list[str]) -> dict:
    stamp = _stamp()
    return {
        "format_version": 1,
        "purpose": "measure the experimental design; raw output only, no normalised result",
        "status": "running",
        "started": stamp,
        "updated": stamp,
        "design": str(args.design),
        "design_summary": design.summary(),
        "watchdog_grace": args.watchdog_grace,
        "counts": {"runs": 0, "errors": 0},
        "provenance": _provenance(nix),
        "host": _host(),
    }


def _write_manifest(run_dir: Path, manifest: dict, log: Logger, status: str) -> None:
    manifest["status"] = status
    manifest["updated"] = _stamp()
    _write_atomic(run_dir / "manifest.json", json.dumps(manifest, indent=2) + "\n")
    log.info("manifest.written", path=str(run_dir / "manifest.json"), status=status)


def _provenance(nix: list[str]) -> dict:
    """Commit, whether the instrument files are clean, Nix version, flake hashes.

    Mirrors prepare_solvers: the instrument is flake.nix, flake.lock and the
    pipeline source; a dirty instrument is recorded, not refused.
    """
    def git(*a: str) -> str:
        return subprocess.run(["git", *a], cwd=ROOT, text=True, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, check=False).stdout.strip()

    # The "instrument" is the code and config that defines how we measure. We
    # record whether git reports any of it as changed (uncommitted).
    instrument = ["flake.nix", "flake.lock", "etapa2/src"]
    status_lines = git("status", "--porcelain", *instrument).splitlines()
    changed = []
    for line in status_lines:
        if line:
            changed.append(line)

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


def _host() -> dict:
    """CPU, kernel and memory of the measuring machine, for the record (R12)."""
    return {
        "node": platform.node(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "kernel": platform.platform(),
        "cpu_model": _cpu_model(),
        "mem_total_kib": _mem_total_kib(),
    }


def _cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def _mem_total_kib() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1])
    except (OSError, ValueError):
        pass
    return None


# --- small file helpers ------------------------------------------------------


def _sha256(path: Path) -> str:
    """The SHA-256 of a file, read in 1 MiB blocks so a big file is not loaded
    into memory all at once."""
    digest = hashlib.sha256()
    block_size = 1 << 20     # 1 MiB
    with path.open("rb") as stream:
        while True:
            block = stream.read(block_size)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _write_atomic(path: Path, text: str) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


if __name__ == "__main__":
    raise SystemExit(main())
