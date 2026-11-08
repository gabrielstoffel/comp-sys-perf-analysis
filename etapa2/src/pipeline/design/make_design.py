#!/usr/bin/env python3
"""Generate an experimental design (DOE) that the harness then runs.

This is the "code that produces the project" the course asks for (ENUNCIADO
Etapa 2, criterion DOE): instead of writing a design CSV by hand, we generate it
from explicit parameters, so the whole plan is reproducible and auditable. The
harness (pipeline.harness.run_harness) only consumes the file; it never decides factors,
levels, order or seeds.

The design follows the design-of-experiments principles from the course
(aulas/09-projeto-de-experimentos.md):

* **Full factorial, not one-factor-at-a-time.** Every selected solver version is
  crossed with every instance, so the version x instance interaction can be seen
  (a new version may help on one instance and not another). OFAT would miss it.
* **Replication.** Each cell is measured r times to estimate the random
  variation; r is a parameter.
* **Randomise the whole campaign.** All rows (every cell x every repetition) are
  shuffled with a recorded seed. Repetitions of one cell are NOT kept together:
  consecutive runs of the same cell share thermal and cache state and would be
  pseudo-replicas. The harness runs the file in order, so the shuffled order is
  exactly the order measured.
* **Record everything.** A sidecar JSON next to the CSV records the factors,
  levels, repetitions, seed mode, the order seed, the commit and this generator's
  version, so the design is regenerable and traceable.

The factor `version` is nested in `solver` and the counts are unequal (GLPK 3,
CBC 3, HiGHS 3 in the Etapa 2 subset): that is the honest reflection of each
project's real release history (specs/decisions/008-version-selection.md), not
an imbalance to hide.

Seeds (CBC and HiGHS take one; GLPK has none in its branch-and-cut):

* ``fixed``   — every repetition of a cell uses the master seed. Repeating the
  same computation measures only time noise.
* ``varying`` — repetition k uses ``master_seed + k``. Different seeds measure
  the algorithm's own variability too. The same repetition number gives the same
  seed across solvers, so a repetition is comparable between them.

    python3 -m pipeline.design.make_design --name pilot --targets current \\
        --instances scp41,scpa1 --repetitions 5 --seed-mode varying \\
        --master-seed 20261106 --order-seed 20261106 --time-limit 60

writes ``designs/pilot.csv`` and ``designs/pilot.json``.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import os
import random
import shlex
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from pipeline.design.design import COLUMNS, SOLVERS_WITHOUT_SEED
from pipeline.instances.instances import read_expected
from pipeline.logger import Logger
from pipeline.solvers.solvers import NIX_FEATURES, SolverTarget, load_catalog, select_targets

ROOT = Path(__file__).resolve().parents[4]

# Bump when the generated file's meaning changes, so a design records which
# generator produced it.
GENERATOR_VERSION = 1


@dataclass(frozen=True)
class DesignParams:
    """Everything that decides the design, recorded so it can be regenerated."""

    name: str
    targets_spec: str            # how targets were selected: current / era / list ...
    instances: tuple[str, ...]
    repetitions: int
    seed_mode: str               # "fixed" | "varying"
    master_seed: int
    order_seed: int
    time_limit_seconds: int
    # Per-instance overrides of the two defaults above. An instance absent from
    # a map uses the global default. Lets a hard instance run with its own
    # (longer) time limit and fewer repetitions without changing the easy ones.
    repetitions_per_instance: tuple[tuple[str, int], ...] = ()
    time_limit_per_instance: tuple[tuple[str, int], ...] = ()

    def repetitions_for(self, instance: str) -> int:
        """The repetition count for one instance: its override, else the default."""
        overrides = dict(self.repetitions_per_instance)
        if instance in overrides:
            return overrides[instance]
        return self.repetitions

    def time_limit_for(self, instance: str) -> int:
        """The time limit for one instance: its override, else the default."""
        overrides = dict(self.time_limit_per_instance)
        if instance in overrides:
            return overrides[instance]
        return self.time_limit_seconds


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    nix = _nix_base()
    log = Logger(sys.stderr)

    # Load the catalogue and pick the targets (the version levels). The catalogue
    # is the single source, so there is no second list to drift from Nix.
    catalog = load_catalog(nix=nix, log=log)
    targets = select_targets(catalog, args.targets, log=log)

    # The instances the design measures, checked against the known set.
    instances = _instances(args.instances)

    # Per-instance overrides (empty by default). Validated against the chosen
    # instances, so a typo fails loudly instead of being silently ignored.
    repetitions_per_instance = _per_instance(args.repetitions_for, instances, "repetitions-for")
    time_limit_per_instance = _per_instance(args.time_limit_for, instances, "time-limit-for")

    params = DesignParams(
        name=args.name,
        targets_spec=args.targets,
        instances=tuple(instances),
        repetitions=args.repetitions,
        seed_mode=args.seed_mode,
        master_seed=args.master_seed,
        order_seed=args.order_seed,
        time_limit_seconds=args.time_limit,
        repetitions_per_instance=repetitions_per_instance,
        time_limit_per_instance=time_limit_per_instance,
    )

    rows = build_design(targets, params, log=log)

    out_dir = _designs_dir(args)
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{params.name}.csv"
    json_path = out_dir / f"{params.name}.json"

    csv_path.write_text(rows_to_csv(rows), encoding="utf-8")
    json_path.write_text(_sidecar(params, targets, nix), encoding="utf-8")

    log.info("make_design.written", csv=str(csv_path), json=str(json_path),
             cells=len(targets) * len(instances), rows=len(rows))
    print(f"wrote {len(rows)} rows to {csv_path}")
    print(f"wrote design parameters to {json_path}")
    return 0


# --- building the rows -------------------------------------------------------


def build_design(targets: list[SolverTarget], params: DesignParams,
                 log: Logger | None = None) -> list[dict[str, object]]:
    """Build the design rows: the full factorial of targets x instances, each
    repeated r times, then shuffled by the order seed.

    Returns a list of dicts keyed by the design columns, with ``order`` already
    assigned 1..N in the shuffled order. Logging is optional.
    """
    # Full factorial x replication: one entry per (target, instance, repetition).
    # Each instance may have its own repetition count (a hard instance can run
    # fewer times); an instance with no override uses the default.
    cells = []
    for target in targets:
        for instance in params.instances:
            repetitions = params.repetitions_for(instance)
            for repetition in range(1, repetitions + 1):
                cells.append((target, instance, repetition))

    # Shuffle the whole campaign with the recorded seed, so repetitions of one
    # cell are spread out, not run back to back (no pseudo-replication).
    shuffler = random.Random(params.order_seed)
    shuffler.shuffle(cells)

    rows = []
    for position, (target, instance, repetition) in enumerate(cells, start=1):
        rows.append(_row(target, instance, repetition, position, params))

    if log is not None:
        log.info("make_design.built", targets=[t.attr for t in targets],
                 instances=list(params.instances), repetitions=params.repetitions,
                 seed_mode=params.seed_mode, order_seed=params.order_seed, rows=len(rows))
    return rows


def _row(target: SolverTarget, instance: str, repetition: int, order: int,
         params: DesignParams) -> dict[str, object]:
    seed = _seed_for(target.solver, repetition, params)
    time_limit = params.time_limit_for(instance)
    # GLPK has no seed, written as an empty cell; CBC/HiGHS write their integer.
    if seed is None:
        seed_cell = ""
    else:
        seed_cell = seed
    return {
        "run_id": f"{target.attr}__{instance}__r{repetition}",
        "order": order,
        "solver": target.solver,
        "version": target.version,
        "build_attr": target.attr,
        "instance": instance,
        "repetition": repetition,
        "solver_seed": seed_cell,
        "time_limit_seconds": time_limit,
    }


def _seed_for(solver: str, repetition: int, params: DesignParams) -> int | None:
    """The seed for one run, or None for a solver that has no seed (GLPK).

    fixed:   every repetition uses the master seed (measures time noise only).
    varying: repetition k uses master_seed + k, so seeds differ per repetition
             but match across solvers for the same repetition number.
    """
    if solver in SOLVERS_WITHOUT_SEED:
        return None
    if params.seed_mode == "fixed":
        return params.master_seed
    return params.master_seed + repetition


def rows_to_csv(rows: list[dict[str, object]]) -> str:
    """Serialise the rows as the design CSV the harness reads (COLUMNS order)."""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(COLUMNS))
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


# --- the sidecar with the design's provenance --------------------------------


def _sidecar(params: DesignParams, targets: list[SolverTarget], nix: list[str]) -> str:
    """The design's parameters and provenance, so it can be regenerated and
    audited (REPRO). Written next to the CSV as <name>.json."""
    record = {
        "format_version": 1,
        # Logical identity of the generator, recorded as provenance in every
        # design JSON. Kept as the flat name (not the import path) so designs
        # generated before and after the package reorg compare equal.
        "generator": "pipeline.make_design",
        "generator_version": GENERATOR_VERSION,
        "created": _stamp(),
        "commit": _git_commit(),
        "parameters": {
            "name": params.name,
            "targets_spec": params.targets_spec,
            "instances": list(params.instances),
            "repetitions": params.repetitions,
            "repetitions_per_instance": dict(params.repetitions_per_instance),
            "seed_mode": params.seed_mode,
            "master_seed": params.master_seed,
            "order_seed": params.order_seed,
            "time_limit_seconds": params.time_limit_seconds,
            "time_limit_per_instance": dict(params.time_limit_per_instance),
        },
        "factors": {
            "solver": sorted({t.solver for t in targets}),
            "version_per_solver": _versions_per_solver(targets),
            "instance": list(params.instances),
        },
        "targets": [
            {"attr": t.attr, "solver": t.solver, "version": t.version}
            for t in targets
        ],
    }
    return json.dumps(record, indent=2) + "\n"


def _versions_per_solver(targets: list[SolverTarget]) -> dict[str, list[str]]:
    by_solver: dict[str, list[str]] = {}
    for target in targets:
        by_solver.setdefault(target.solver, []).append(target.version)
    for solver in by_solver:
        by_solver[solver] = sorted(by_solver[solver])
    return by_solver


# --- inputs: instances, arguments, environment -------------------------------


def _instances(spec: str) -> list[str]:
    """The instance names from a comma-separated list, each known to the instance
    set. Keeps the given order, drops repeats, and rejects an unknown name."""
    known = set(read_expected().keys())
    wanted = []
    for name in spec.split(","):
        name = name.strip()
        if name and name not in wanted:
            wanted.append(name)

    if not wanted:
        raise ValueError("no instances given; pass --instances scp41,scpa1,...")
    unknown = [name for name in wanted if name not in known]
    if unknown:
        raise ValueError(f"unknown instances {unknown}; known {sorted(known)}")
    return wanted


def _per_instance(spec: str, allowed: list[str], what: str) -> tuple[tuple[str, int], ...]:
    """Parse a per-instance override list like ``scpd1=300,scpnre1=60``.

    Returns a tuple of (instance, value) pairs. An empty spec gives no overrides.
    Every named instance must be one the design actually measures, and every
    value a positive integer; otherwise raises ValueError.
    """
    if not spec.strip():
        return ()
    pairs = []
    for item in spec.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"--{what} entry {item!r} is not instance=value")
        name, raw_value = item.split("=", 1)
        name = name.strip()
        if name not in allowed:
            raise ValueError(f"--{what}: instance {name!r} is not in --instances {allowed}")
        try:
            value = int(raw_value.strip())
        except ValueError:
            raise ValueError(f"--{what}: value for {name!r} is not an integer: {raw_value!r}")
        if value < 1:
            raise ValueError(f"--{what}: value for {name!r} must be >= 1, got {value}")
        pairs.append((name, value))
    return tuple(pairs)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--name", required=True,
                        help="design name; writes designs/<name>.csv and designs/<name>.json")
    parser.add_argument("--targets", default="current",
                        help="which solver versions: current (default), era, solver:<NAME>, or attrs")
    parser.add_argument("--instances", required=True,
                        help="comma-separated instance names, e.g. scp41,scpa1")
    parser.add_argument("--repetitions", type=int, default=5,
                        help="runs per cell (default 5)")
    parser.add_argument("--repetitions-for", default="",
                        help="per-instance repetition overrides, e.g. scpd1=5,scpnre1=5")
    parser.add_argument("--seed-mode", choices=("fixed", "varying"), default="varying",
                        help="fixed: same seed each repetition; varying: master_seed + repetition")
    parser.add_argument("--master-seed", type=int, default=20261106,
                        help="base solver seed (CBC/HiGHS); GLPK has none")
    parser.add_argument("--order-seed", type=int, default=20261106,
                        help="seed of the campaign-wide order shuffle")
    parser.add_argument("--time-limit", type=int, default=60,
                        help="native time limit in seconds passed to each solver (default 60)")
    parser.add_argument("--time-limit-for", default="",
                        help="per-instance time-limit overrides, e.g. scpd1=300,scpnre1=60")
    parser.add_argument("--out-dir", type=Path, default=None,
                        help="where to write (default: designs/)")
    return parser


def _designs_dir(args: argparse.Namespace) -> Path:
    if args.out_dir is not None:
        chosen = args.out_dir
    else:
        chosen = ROOT / "designs"
    if chosen.is_absolute():
        return chosen
    return Path.cwd() / chosen


def _nix_base() -> list[str]:
    nix = shlex.split(os.environ.get("NIX", "nix"))
    features = " ".join(NIX_FEATURES)
    nix = nix + ["--extra-experimental-features", features]
    return nix


def _git_commit() -> str:
    result = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False)
    return result.stdout.strip()


def _stamp() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


if __name__ == "__main__":
    raise SystemExit(main())
