"""Instance set built by Nix (``.#instances``): integrity check and comparability rule.

The converted models are a Nix build output, not committed files. Two things
pin them:

* ``data/expected/orlib-mps.sha256``: the SHA-256 of every MPS file, committed.
  ``nix flake check`` and every harness run require the built files to match it.
* ``mps_sha256`` in each run's ``manifest.json``: the exact models that run solved.

Runs are comparable only when they solved byte-identical models. The store path
of ``.#instances`` is recorded for provenance, but it is not the comparison key:
it also changes when only a comment in the converter changes.

Design: etapa2/features/001-instances-pipeline.md.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from event_log import EventLog

ROOT = Path(__file__).resolve().parents[1]
EXPECTED_MPS_SHA256 = ROOT / "data" / "expected" / "orlib-mps.sha256"


class InstanceIntegrityError(RuntimeError):
    """Built models differ from the expected hashes, or runs solved different models."""


@dataclass(frozen=True)
class InstanceSet:
    store_path: Path
    models: dict[str, Path]       # instance name -> MPS file
    mps_sha256: dict[str, str]    # instance name -> hash of that file, recomputed
    manifest: dict[str, object]   # contents of instances.json


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def read_expected(path: Path = EXPECTED_MPS_SHA256) -> dict[str, str]:
    """{instance name: expected MPS hash} from a ``sha256sum``-format file."""
    expected = {}
    for line in path.read_text(encoding="ascii").splitlines():
        if line.strip():
            digest, _, name = line.partition("  ")
            expected[Path(name).stem] = digest
    return expected


def load_instance_set(store_path: Path, wanted: list[str], events: EventLog,
                      expected_path: Path = EXPECTED_MPS_SHA256) -> InstanceSet:
    """Recompute the hash of each wanted model and require it to equal the expected one."""
    with events.step("verify_instances", store_path=store_path, instances=wanted) as result:
        manifest = json.loads((store_path / "instances.json").read_text(encoding="ascii"))
        expected = read_expected(expected_path)
        models, hashes = {}, {}
        for name in wanted:
            model = store_path / f"{name}.mps"
            if name not in expected:
                raise InstanceIntegrityError(f"{name}: no expected hash in {expected_path.name}")
            if not model.is_file():
                raise InstanceIntegrityError(f"{name}: {model} was not built")
            actual = file_sha256(model)
            if actual != expected[name]:
                events.emit("instance.mismatch", instance=name, expected_sha256=expected[name],
                            actual_sha256=actual)
                raise InstanceIntegrityError(
                    f"{name}: built MPS {actual} differs from {expected_path.name} ({expected[name]})")
            events.emit("instance.verified", instance=name, mps_sha256=actual)
            models[name], hashes[name] = model, actual
        result.update(converter_sha256=manifest.get("converter_sha256"))
    return InstanceSet(store_path=store_path, models=models, mps_sha256=hashes, manifest=manifest)


def require_same_models(manifests: dict[str, dict]) -> dict[str, str]:
    """Comparability rule: every run that solved an instance solved the same bytes.

    ``manifests`` maps a run name to its ``manifest.json``. Returns the common
    {instance: mps_sha256}; raises if any instance was solved from different
    models, naming the runs on each side.
    """
    seen: dict[str, tuple[str, str]] = {}   # instance -> (hash, first run seen)
    for run, manifest in sorted(manifests.items()):
        for instance, digest in manifest.get("mps_sha256", {}).items():
            if instance not in seen:
                seen[instance] = (digest, run)
            elif seen[instance][0] != digest:
                first_hash, first_run = seen[instance]
                raise InstanceIntegrityError(
                    f"{instance}: run {run} solved MPS {digest[:12]}..., run {first_run} solved "
                    f"{first_hash[:12]}...; results from different models must not be compared")
    return {instance: digest for instance, (digest, _) in seen.items()}
