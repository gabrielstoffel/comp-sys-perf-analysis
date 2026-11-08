"""Solver catalogue, probe (does it solve?) and compiler check (which GCC built it?).

The catalogue is read from the flake (`nix eval --json .#solverTargets`), the
single source of every target's attributes; the Python side keeps no parallel
list, so Nix and Python cannot drift (etapa2/features/002-solver-targets.md).

Two checks the earlier code did not do (see that feature doc, E4 and E6):

* **Probe that actually solves.** The old probe used a malformed MPS with
  ``MARKER INTORG`` lines no solver could parse, so it only scraped the version
  banner out of a parse-error message. Here the probe model is written by the
  project's own MPS writer (:func:`pipeline.instances.orlib_scp_to_mps.to_mps`), the exact
  format the real instances use, and the probe requires the optimal objective.

* **Compiler verified in the binary.** The expected GCC per target is the
  ``compiler`` field of the catalogue, which the flake EVALUATES from the
  toolchain that builds the target (``stdenv.cc.cc.version``): current builds
  report 16.2.0, era builds 5.3.0 / 7.3.0 / 9.3.0 / 10.3.0
  (specs/decisions/004-toolchain.md). The check reads ``GCC: (GNU) x.y.z`` from
  the ELF ``.comment`` section of the binary and the solver's own shared
  libraries and requires the expected version to be present.
"""

from __future__ import annotations

import json
import re
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from pipeline.logger import Logger, NullLogger
from pipeline.instances.orlib_scp_to_mps import SetCoverInstance, to_mps

NIX_FEATURES = ["nix-command", "flakes"]
KNOWN_SOLVERS = ("GLPK", "CBC", "HiGHS")


class CatalogError(RuntimeError):
    """A catalogue entry is missing a field, has a wrong type, or is inconsistent."""


class SolverBuildError(RuntimeError):
    """A resolved binary differs from the catalogue (version, objective, compiler)."""


@dataclass(frozen=True)
class SolverTarget:
    """One validated catalogue entry."""

    attr: str
    solver: str
    version: str
    release_date: date
    toolchain: str
    nixpkgs: str
    compiler: str          # expected GCC version, evaluated from the build toolchain
    executable: str
    reported_version: str  # banner string; == version except HiGHS 1.2.2 -> 1.2.1
    out_path: Path

    @property
    def is_era(self) -> bool:
        return self.toolchain != "current"


@dataclass(frozen=True)
class ProbeResult:
    ok: bool
    banner_version: str | None
    objective: float | None
    exit_code: int
    output: str


@dataclass(frozen=True)
class CompilerResult:
    expected: str
    found: dict[str, list[str]]  # inspected file (relative) -> GCC versions in its .comment
    ok: bool


# --- catalogue ---------------------------------------------------------------

_REQUIRED_FIELDS = {
    "attr": str, "solver": str, "version": str, "release_date": str,
    "toolchain": str, "nixpkgs": str, "compiler": str,
    "executable": str, "reported_version": str, "out_path": str,
}


def _validate_entry(attr: str, raw: dict) -> SolverTarget:
    for field, kind in _REQUIRED_FIELDS.items():
        if field not in raw:
            raise CatalogError(f"{attr}: missing field {field!r}")
        if not isinstance(raw[field], kind):
            raise CatalogError(f"{attr}: field {field!r} must be {kind.__name__}, "
                               f"got {type(raw[field]).__name__}")
    if raw["attr"] != attr:
        raise CatalogError(f"{attr}: entry's attr field is {raw['attr']!r}")
    if raw["solver"] not in KNOWN_SOLVERS:
        raise CatalogError(f"{attr}: unknown solver {raw['solver']!r}; known {KNOWN_SOLVERS}")
    try:
        release = date.fromisoformat(raw["release_date"])
    except ValueError as error:
        raise CatalogError(f"{attr}: bad release_date {raw['release_date']!r}: {error}") from error
    is_era = raw["toolchain"] != "current"
    if is_era != attr.endswith("-era"):
        raise CatalogError(f"{attr}: toolchain {raw['toolchain']!r} and the -era suffix disagree")
    if not raw["out_path"].startswith("/nix/store/"):
        raise CatalogError(f"{attr}: out_path {raw['out_path']!r} is not under /nix/store/")
    return SolverTarget(
        attr=attr, solver=raw["solver"], version=raw["version"], release_date=release,
        toolchain=raw["toolchain"], nixpkgs=raw["nixpkgs"], compiler=raw["compiler"],
        executable=raw["executable"], reported_version=raw["reported_version"],
        out_path=Path(raw["out_path"]),
    )


def parse_catalog(text: str, log: Logger | None = None) -> dict[str, SolverTarget]:
    """Validate the JSON produced by ``nix eval --json .#solverTargets``.

    On the first invalid entry, logs ``load_catalog.invalid`` at error level (if
    a logger is given) and raises :class:`CatalogError`.
    """
    log = log or NullLogger()

    def fail(message: str) -> CatalogError:
        log.error("load_catalog.invalid", reason=message)
        return CatalogError(message)

    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise fail(f"catalogue is not valid JSON: {error}") from error
    if not isinstance(data, dict) or not data:
        raise fail("catalogue must be a non-empty object")
    try:
        catalog = {attr: _validate_entry(attr, raw) for attr, raw in data.items()}
    except CatalogError as error:
        raise fail(str(error)) from None
    # No repeated version within the same (solver, toolchain).
    seen: dict[tuple[str, str, str], str] = {}
    for target in catalog.values():
        key = (target.solver, target.toolchain, target.version)
        if key in seen:
            raise fail(f"{target.attr}: duplicates {seen[key]} for {key}")
        seen[key] = target.attr
    return catalog


def load_catalog(nix: list[str] | None = None, log: Logger | None = None,
                 flake: str = ".") -> dict[str, SolverTarget]:
    """Read and validate the catalogue (``.#solverTargets``) from the flake."""
    log = log or NullLogger()
    command = (nix or ["nix"]) + ["--extra-experimental-features", " ".join(NIX_FEATURES),
                                  "eval", "--json", f"{flake}#solverTargets"]
    log.info("load_catalog.started", source=" ".join(command))
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if result.returncode != 0:
        log.error("load_catalog.failed", exit_code=result.returncode, stderr=result.stderr)
        raise CatalogError(f"nix eval failed ({result.returncode}): {result.stderr.strip()}")
    catalog = parse_catalog(result.stdout, log=log)
    log.info("load_catalog.finished", count=len(catalog), targets=sorted(catalog))
    return catalog


def select_targets(catalog: dict[str, SolverTarget], spec: str,
                   log: Logger | None = None) -> list[SolverTarget]:
    """Pick targets by ``current``, ``era``, ``all``, ``solver:<name>``, or a
    comma-separated list of attrs. An unknown spec raises ValueError."""
    log = log or NullLogger()
    log.info("select_targets.started", spec=spec or "all")

    def fail(message: str) -> ValueError:
        log.error("select_targets.invalid", spec=spec, reason=message)
        return ValueError(message)

    selected = _select(catalog, spec, fail)
    log.info("select_targets.finished", spec=spec or "all",
             selected=[t.attr for t in selected])
    return selected


def _select(catalog: dict[str, SolverTarget], spec: str, fail) -> list[SolverTarget]:
    spec = (spec or "all").strip()
    if spec == "all":
        return [catalog[a] for a in sorted(catalog)]
    if spec == "current":
        return [catalog[a] for a in sorted(catalog) if not catalog[a].is_era]
    if spec == "era":
        return [catalog[a] for a in sorted(catalog) if catalog[a].is_era]
    if spec.startswith("solver:"):
        name = spec.split(":", 1)[1]
        if name not in KNOWN_SOLVERS:
            raise fail(f"unknown solver {name!r}; known {KNOWN_SOLVERS}")
        return [catalog[a] for a in sorted(catalog) if catalog[a].solver == name]
    wanted = [item.strip() for item in spec.split(",") if item.strip()]
    unknown = [name for name in wanted if name not in catalog]
    if unknown:
        raise fail(f"unknown targets {unknown}; known {sorted(catalog)}")
    seen: set[str] = set()
    ordered: list[SolverTarget] = []
    for name in wanted:  # preserve given order, drop repeats
        if name not in seen:
            seen.add(name)
            ordered.append(catalog[name])
    return ordered


# --- version banner ----------------------------------------------------------

# Banners observed in the pinned builds:
#   GLPK 4.x  "GLPSOL: GLPK LP/MIP Solver, v4.60"
#   GLPK 5.0  "GLPSOL--GLPK LP/MIP Solver 5.0"
#   CBC       "Version: 2.10.13"
#   HiGHS 1.2 "Running HiGHS 1.2.1 [date: ...]"
#   HiGHS 1.x "Running HiGHS 1.15.1 (git hash: n/a)"
_BANNER = {
    "GLPK": re.compile(r"GLPK LP/MIP Solver,?\s+v?(\d+\.\d+(?:\.\d+)?)"),
    "CBC": re.compile(r"Version:\s*(\d+\.\d+(?:\.\d+)?)"),
    "HiGHS": re.compile(r"(?:Running HiGHS|HiGHS version)\s+(\d+\.\d+\.\d+)"),
}


def banner_version(solver: str, text: str) -> str | None:
    match = _BANNER[solver].search(text)
    return match.group(1) if match else None


# --- probe model and objective ----------------------------------------------

# Minimal Set Covering: two binary columns of cost 1, one row both cover.
# Optimum = pick either column, objective 1. Written by the project's own MPS
# writer so the probe uses the same format the real instances do.
PROBE_INSTANCE = SetCoverInstance(name="probe", costs=(1, 1), rows=((1, 2),))


def probe_model_text() -> str:
    return to_mps(PROBE_INSTANCE)


# The probe only confirms the solver reached the optimum (objective 1). The
# final-objective line differs by solver AND changes between versions, so each
# pattern is anchored to a stable, unambiguous marker (verified against the real
# probe output of every version in scope, data/runs/prepare-20261106T121332):
#   GLPK  (4.60/4.65/5.0): "+  N: mip = <obj> >= tree is empty"  (final incumbent)
#   CBC   (2.9.10/2.10.x): "Objective value: <obj>"  (not the earlier
#         "Continuous objective value" / "changed objective from" lines)
#   HiGHS (1.2.2/1.9.0/1.15.1): the "Primal bound <obj>" line of Solving report
# The full study objective is read from the solution file at analysis time, not
# from the log (feature 003 §2.3); this is only the build-verification probe.
_OBJECTIVE = {
    "GLPK": re.compile(r"mip =\s*([-\d.eE+]+)\s*>=\s*tree is empty"),
    "CBC": re.compile(r"Objective value:\s*([-\d.eE+]+)"),
    "HiGHS": re.compile(r"Primal bound\s+([-\d.eE+]+)"),
}


def objective_value(solver: str, text: str) -> float | None:
    """Objective of a solved probe, or None. Returns the last match (GLPK prints
    intermediate 'mip =' lines before the final one)."""
    matches = _OBJECTIVE[solver].findall(text)
    return float(matches[-1]) if matches else None


def _probe_command(solver: str, binary: Path, model: Path, workdir: Path) -> list[str]:
    if solver == "GLPK":
        return [str(binary), "--freemps", str(model), "-o", str(workdir / "probe.sol")]
    if solver == "CBC":
        return [str(binary), str(model), "-solve", "-solution", str(workdir / "probe.sol")]
    return [str(binary), "--solution_file", str(workdir / "probe.sol"), str(model)]


def probe(target: SolverTarget, binary: Path, log: Logger | None = None,
          timeout: float = 60.0) -> ProbeResult:
    """Solve the probe model and check the banner version and the objective (== 1).

    This is the build-verification probe (a trivial model), not a measured run.
    """
    log = log or NullLogger()
    log.info("probe.started", attr=target.attr, expected_version=target.reported_version)
    with tempfile.TemporaryDirectory(prefix="solver-probe-") as tmp:
        workdir = Path(tmp)
        model = workdir / "probe.mps"
        model.write_text(probe_model_text(), encoding="ascii")
        try:
            run = subprocess.run(
                _probe_command(target.solver, binary, model, workdir),
                cwd=workdir, text=True, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, timeout=timeout, check=False,
            )
            output = run.stdout
            exit_code = run.returncode
        except subprocess.TimeoutExpired as error:
            # A timed-out probe still carries whatever the solver printed before
            # it was killed; keep that for the logs and mark the exit as -1.
            if error.output is None:
                output = ""
            else:
                output = error.output
            exit_code = -1
    found = banner_version(target.solver, output)
    objective = objective_value(target.solver, output)
    ok = (found == target.reported_version and objective is not None
          and abs(objective - 1.0) < 1e-6)
    log.info("probe.finished", attr=target.attr, banner_version=found,
             expected_version=target.reported_version, objective=objective, ok=ok)
    return ProbeResult(ok=ok, banner_version=found, objective=objective,
                       exit_code=exit_code, output=output)


# --- compiler from the ELF .comment section ----------------------------------

_GCC_COMMENT = re.compile(rb"GCC: \([^)]*\) (\d+\.\d+\.\d+)")


def comment_gcc_versions(path: Path) -> list[str]:
    """GCC versions in an ELF file's ``.comment`` section, in order, de-duplicated.

    Minimal ELF64 reader: header -> section header table -> the section named
    ``.comment`` (found via the section-header string table). No external tool.
    Returns [] for a non-ELF file or one without a ``.comment`` section.
    """
    data = path.read_bytes()
    if data[:4] != b"\x7fELF" or len(data) < 64:
        return []
    if data[4] != 2:  # EI_CLASS: only ELF64 is produced by these builds
        return []
    little = data[5] == 1
    end = "<" if little else ">"
    # ELF64 header fields we need: e_shoff (0x28, 8), e_shentsize (0x3a, 2),
    # e_shnum (0x3c, 2), e_shstrndx (0x3e, 2).
    e_shoff = struct.unpack_from(end + "Q", data, 0x28)[0]
    e_shentsize = struct.unpack_from(end + "H", data, 0x3A)[0]
    e_shnum = struct.unpack_from(end + "H", data, 0x3C)[0]
    e_shstrndx = struct.unpack_from(end + "H", data, 0x3E)[0]
    if e_shoff == 0 or e_shnum == 0 or e_shstrndx >= e_shnum:
        return []

    def section(i: int) -> tuple[int, int, int]:
        base = e_shoff + i * e_shentsize
        sh_name = struct.unpack_from(end + "I", data, base + 0x00)[0]
        sh_offset = struct.unpack_from(end + "Q", data, base + 0x18)[0]
        sh_size = struct.unpack_from(end + "Q", data, base + 0x20)[0]
        return sh_name, sh_offset, sh_size

    _, shstr_off, shstr_size = section(e_shstrndx)
    shstrtab = data[shstr_off:shstr_off + shstr_size]

    def name_at(offset: int) -> bytes:
        stop = shstrtab.find(b"\x00", offset)
        return shstrtab[offset:stop if stop != -1 else None]

    for i in range(e_shnum):
        sh_name, sh_offset, sh_size = section(i)
        if name_at(sh_name) == b".comment":
            blob = data[sh_offset:sh_offset + sh_size]
            versions: list[str] = []
            for match in _GCC_COMMENT.finditer(blob):
                found = match.group(1).decode("ascii")
                if found not in versions:
                    versions.append(found)
            return versions
    return []


def _inspect_files(target: SolverTarget, store_path: Path) -> list[Path]:
    files = [store_path / "bin" / target.executable]
    lib = store_path / "lib"
    if lib.is_dir():
        files += sorted(p for p in lib.iterdir()
                        if p.is_file() and (".so" in p.name))
    return [p for p in files if p.is_file()]


def check_compiler(target: SolverTarget, store_path: Path,
                   log: Logger | None = None) -> CompilerResult:
    """Require the catalogue's expected GCC in every inspected ELF's .comment.

    A file whose .comment lists no GCC version (fully stripped, or non-ELF) makes
    the check fail: the expected compiler cannot be absent from a file we expect
    GCC to have built.
    """
    log = log or NullLogger()
    log.info("check_compiler.started", attr=target.attr, expected=target.compiler)
    found: dict[str, list[str]] = {}
    for path in _inspect_files(target, store_path):
        versions = comment_gcc_versions(path)
        found[str(path.relative_to(store_path))] = versions
        log.info("compiler.file_inspected", attr=target.attr,
                 file=str(path.relative_to(store_path)), gcc_versions=versions)
    ok = bool(found) and all(target.compiler in versions for versions in found.values())
    log.info("check_compiler.finished", attr=target.attr, expected=target.compiler,
             found=found, ok=ok)
    return CompilerResult(expected=target.compiler, found=found, ok=ok)


# --- resolve: a verified binary and its identity for the harness (R1) --------


@dataclass(frozen=True)
class SolverBuild:
    """A target resolved to a built, probed, compiler-checked binary.

    The harness obtains one of these per target before measuring, and records
    its identity (store path, compiler, nixpkgs, banner) on every run so that
    comparability (P10: only compare runs of the same store path) is auditable.
    """

    target: SolverTarget
    store_path: Path
    executable: Path          # store_path / "bin" / target.executable
    banner_version: str       # from the probe just run
    compiler_found: dict[str, list[str]]  # inspected file -> GCC versions

    def identity(self) -> dict[str, object]:
        """The fields every run record stores to pin this build's identity."""
        return {
            "attr": self.target.attr,
            "solver": self.target.solver,
            "version": self.target.version,
            "toolchain": self.target.toolchain,
            "nixpkgs": self.target.nixpkgs,
            "compiler": self.target.compiler,
            "store_path": str(self.store_path),
            "executable": str(self.executable),
            "banner_version": self.banner_version,
        }


def resolve(attr: str, catalog: dict[str, SolverTarget],
            nix: list[str] | None = None, log: Logger | None = None,
            flake: str = ".") -> SolverBuild:
    """Build and verify one target, returning a usable binary and its identity.

    The binary is built (reusing the cache from prepare-solvers), then its store
    path, the version and objective it prints on the probe model, and the GCC in
    its ELF ``.comment`` are all checked against the catalogue. Anything that
    disagrees raises SolverBuildError and the harness will not measure it (P6).
    """
    log = log or NullLogger()
    log.info("resolve_build.started", attr=attr)

    def fail(reason: str) -> SolverBuildError:
        log.error("resolve_build.failed", attr=attr, reason=reason)
        return SolverBuildError(f"{attr}: {reason}")

    if attr not in catalog:
        raise fail(f"there is no target {attr!r}")
    target = catalog[attr]

    # Build the store path. --no-link because we only want the path, not a
    # symlink in the tree; it is already in the store after prepare-solvers.
    base = (nix or ["nix"]) + ["--extra-experimental-features", " ".join(NIX_FEATURES)]
    build = subprocess.run(
        base + ["build", "--no-update-lock-file", "--no-link", "--print-out-paths",
                f"{flake}#{attr}"],
        text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    if build.returncode != 0:
        raise fail(f"the build failed ({build.returncode}): {build.stderr.strip()}")

    # `nix build` prints the store path on its last line. Read that line, or
    # treat empty output as "no store path".
    output = build.stdout.strip()
    if output:
        last_line = output.splitlines()[-1]
        store_path = Path(last_line)
    else:
        store_path = None
    if store_path is None or not store_path.exists():
        raise fail("the build produced no store path")
    if str(store_path) != str(target.out_path):
        raise fail(f"the build gave {store_path}, but the catalogue expects {target.out_path}")

    binary = store_path / "bin" / target.executable
    if not binary.is_file():
        raise fail(f"the build has no {target.executable} under bin/")

    # Does it actually solve, and report the version we expect?
    probe_result = probe(target, binary, log=log)
    if not probe_result.ok:
        raise fail(f"the probe did not pass: it reported version "
                   f"{probe_result.banner_version!r} (expected {target.reported_version!r}) "
                   f"and objective {probe_result.objective}")

    # Was it built by the compiler the catalogue says?
    compiler_result = check_compiler(target, store_path, log=log)
    if not compiler_result.ok:
        raise fail(f"the compiler does not match: expected {compiler_result.expected}, "
                   f"found {compiler_result.found}")

    result = SolverBuild(
        target=target,
        store_path=store_path,
        executable=binary,
        banner_version=probe_result.banner_version or "",
        compiler_found=compiler_result.found,
    )
    log.info("resolve_build.finished", attr=attr, store_path=str(store_path),
             banner_version=result.banner_version, compiler=target.compiler)
    return result
