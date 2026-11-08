"""Built instance sets: integrity check and the comparability rule.

The models come from the Nix package ``.#instances``. Two things pin them:

* ``data/expected/orlib-mps.sha256``: the SHA-256 of every model, committed.
  ``load_instance_set`` recomputes each hash and refuses any difference.
* ``mps_sha256`` in each run's manifest: the exact models that run solved.

Runs are comparable only when they solved byte-identical models
(``require_same_models``). The store path is recorded for provenance but is not
the comparison key: it also changes when only a comment in the converter changes.

Design: etapa2/features/001-instances-pipeline.md, sections 7.6 and 7.7.
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path

from pipeline.logger import Logger
from pipeline.instances.orlib_scp_to_mps import read_checksums, sha256_hex

REPO = Path(__file__).resolve().parents[4]
EXPECTED_MPS_SHA256 = REPO / "data" / "expected" / "orlib-mps.sha256"


class InstanceIntegrityError(RuntimeError):
    """Built models differ from the expected hashes, or runs solved different models."""


@dataclass(frozen=True)
class InstanceSet:
    store_path: Path
    models: dict[str, Path]          # instance name -> MPS file
    mps_sha256: dict[str, str]       # instance name -> hash recomputed from that file
    manifest: dict[str, object]      # contents of instances.json


def read_expected(path: Path = EXPECTED_MPS_SHA256) -> dict[str, str]:
    """{instance name: expected MPS SHA-256} from a ``sha256sum``-format list of ``.mps`` files."""
    expected = {}
    for file_name, digest in read_checksums(path).items():
        if not file_name.endswith(".mps"):
            raise InstanceIntegrityError(f"{path.name}: {file_name} is not an .mps file")
        expected[Path(file_name).stem] = digest
    return expected


def load_instance_set(store_path: Path, wanted: Iterable[str], log: Logger,
                      expected_path: Path = EXPECTED_MPS_SHA256) -> InstanceSet:
    """Recompute the hash of each wanted model and require it to equal the expected one.

    Raises InstanceIntegrityError, after logging ``instance.mismatch`` where a
    hash differs, if a model is missing, has no expected hash, or differs.
    """
    wanted = list(dict.fromkeys(wanted))  # keep order, drop repeats
    log.info("verify_instances.started", store_path=store_path, instances=wanted)
    try:
        expected = read_expected(expected_path)
        log.info("expected_hashes.loaded", path=expected_path, instances=sorted(expected))
        manifest = json.loads((store_path / "instances.json").read_text(encoding="ascii"))
        models, hashes = {}, {}
        for name in wanted:
            if name not in expected:
                raise InstanceIntegrityError(f"{name}: no expected hash in {expected_path.name}")
            model = store_path / f"{name}.mps"
            if not model.is_file():
                raise InstanceIntegrityError(f"{name}: {model} was not built")
            actual = sha256_hex(model.read_bytes())
            if actual != expected[name]:
                log.error("instance.mismatch", instance=name,
                          expected_sha256=expected[name], actual_sha256=actual)
                raise InstanceIntegrityError(
                    f"{name}: built model has SHA-256 {actual}, {expected_path.name} expects {expected[name]}")
            log.info("instance.verified", instance=name, mps_sha256=actual)
            models[name], hashes[name] = model, actual
    except Exception as error:  # noqa: BLE001 - log then re-raise
        log.error("verify_instances.failed", store_path=store_path, error=str(error))
        raise
    log.info("verify_instances.finished", store_path=store_path,
             converter_sha256=manifest.get("converter_sha256"))
    return InstanceSet(store_path=store_path, models=models, mps_sha256=hashes, manifest=manifest)


def require_same_models(manifests: Mapping[str, Mapping[str, object]], log: Logger) -> dict[str, str]:
    """Comparability rule: all runs that solved an instance solved the same model.

    ``manifests`` maps a run name to its manifest. Returns the common
    ``{instance: mps_sha256}``. Raises InstanceIntegrityError naming both runs
    and both hashes when an instance was solved from different models, and when
    a run does not record which models it solved; each case is logged first.
    """
    runs = sorted(manifests)
    log.info("check_comparability.started", runs=runs)
    try:
        seen: dict[str, tuple[str, str]] = {}  # instance -> (hash, first run that solved it)
        for run in runs:
            recorded = manifests[run].get("mps_sha256")
            if not isinstance(recorded, Mapping) or not recorded:
                log.error("comparability.unrecorded_models", run=run)
                raise InstanceIntegrityError(f"run {run} does not record mps_sha256; it cannot be compared")
            for instance, digest in sorted(recorded.items()):
                if instance not in seen:
                    seen[instance] = (digest, run)
                    continue
                first_digest, first_run = seen[instance]
                if digest != first_digest:
                    log.error("comparability.conflict", instance=instance,
                              first_run=first_run, first_sha256=first_digest, run=run, sha256=digest)
                    raise InstanceIntegrityError(
                        f"{instance}: run {first_run} solved model {first_digest[:12]}…, run {run} solved "
                        f"{digest[:12]}…; results from different models must not be compared")
        common = {instance: digest for instance, (digest, _) in sorted(seen.items())}
    except Exception as error:  # noqa: BLE001 - log then re-raise
        log.error("check_comparability.failed", error=str(error))
        raise
    log.info("check_comparability.finished", mps_sha256=common)
    return common
