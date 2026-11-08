"""Tests for pipeline.run_harness (feature 003 T5): the campaign runner.

main() drives real Nix builds (catalogue, instances, gnu-time, resolve), which
need the campaign machine's binary cache, so it is not unit-tested here — the
i5 runs it. What runs without Nix is tested: running and recording one cell
(_run_one, with a puppet solver and a fake GNU time), the resume skip set
(_completed_run_ids), and the shape of the raw record and runs.csv row.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from pipeline.design.design import DesignRow
from pipeline.instances.instances import InstanceSet
from pipeline.logger import NullLogger
from pipeline.harness.run_harness import (
    Campaign,
    _completed_run_ids,
    _result_record,
    _run_one,
    _sha256,
)
from pipeline.solvers.solvers import SolverBuild, SolverTarget

# A puppet that ignores every argument (so it stands in for any solver's real
# argv), prints a line, and exits 0. It has a Python shebang so it runs directly
# as build.executable; _run_one builds a real GLPK command whose binary happens
# to be this puppet, which ignores the GLPK flags.
PUPPET = """\
import sys
print("puppet running")
sys.exit(0)
"""
# The fake GNU time from the executor tests: parse -f/-o, run the rest, write
# the five fields.
FAKE_GNU_TIME = """\
import subprocess, sys
args = sys.argv[1:]
out = None
i = 0
while i < len(args):
    if args[i] == "-f":
        i += 2
    elif args[i] == "-o":
        out = args[i + 1]
        i += 2
    else:
        break
code = subprocess.call(args[i:])
with open(out, "w") as f:
    f.write("4936 0.12 0.10 0.02 %d\\n" % code)
sys.exit(code)
"""


def _build(puppet: Path, solver="GLPK") -> SolverBuild:
    target = SolverTarget(
        attr="glpk-5_0", solver=solver, version="5.0", release_date=date(2020, 12, 6),
        toolchain="current", nixpkgs="13e53762c5af", compiler="16.2.0",
        executable=puppet.name, reported_version="5.0", out_path=Path("/nix/store/x-glpk"),
    )
    return SolverBuild(target=target, store_path=Path("/nix/store/x-glpk"),
                       executable=puppet, banner_version="5.0",
                       compiler_found={"bin/glpsol": ["16.2.0"]})


def _row(run_id="r1", instance="scp41", seed=None) -> DesignRow:
    return DesignRow(run_id=run_id, order=1, solver="GLPK", version="5.0",
                     build_attr="glpk-5_0", instance=instance, repetition=1,
                     solver_seed=seed, time_limit_seconds=10)


class CompletedRunIdsTests(unittest.TestCase):
    def test_counts_only_run_ids_with_run_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            run_dir = Path(tmp)
            raw = run_dir / "raw"
            (raw / "done").mkdir(parents=True)
            (raw / "done" / "run.json").write_text("{}", encoding="utf-8")
            (raw / "half").mkdir()                 # started, no run.json -> re-run
            (raw / "half" / "stdout.txt").write_text("partial", encoding="utf-8")
            self.assertEqual(_completed_run_ids(run_dir), {"done"})

    def test_empty_when_no_raw_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_completed_run_ids(Path(tmp)), set())


class RunOneFixture(unittest.TestCase):
    """A puppet solver, a fake GNU time, a built instance, and a campaign dir."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.tmp = Path(self._dir.name)

        self.puppet = self.tmp / "puppet"
        self.puppet.write_text(f"#!{sys.executable}\n" + PUPPET, encoding="utf-8")
        self.puppet.chmod(0o755)

        fake = self.tmp / "gnu_time.py"
        fake.write_text(FAKE_GNU_TIME, encoding="utf-8")
        self.gnu_time = self.tmp / "gnu_time"
        self.gnu_time.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n',
                                 encoding="utf-8")
        self.gnu_time.chmod(0o755)

        model = self.tmp / "scp41.mps"
        model.write_text("NAME probe\nENDATA\n", encoding="utf-8")
        self.instances = InstanceSet(store_path=self.tmp, models={"scp41": model},
                                     mps_sha256={"scp41": "abc123"}, manifest={})

        self.run_dir = self.tmp / "campaign"
        (self.run_dir / "raw").mkdir(parents=True)

        self.campaign = Campaign(
            nix=["nix"], run_dir=self.run_dir, catalog={}, instances=self.instances,
            gnu_time=self.gnu_time, watchdog_grace=5, log=NullLogger())

    def tearDown(self):
        self._dir.cleanup()

    def _run(self, row):
        return _run_one(self.campaign, _build(self.puppet), row)


class RunOneTests(RunOneFixture):
    def test_writes_every_raw_artefact(self):
        result = self._run(_row())
        raw = self.run_dir / "raw" / "r1"
        self.assertTrue((raw / "command.txt").is_file())
        self.assertTrue((raw / "stdout.txt").is_file())
        self.assertTrue((raw / "gnu-time.txt").is_file())
        self.assertTrue((raw / "run.json").is_file())
        self.assertFalse(result.watchdog_fired)

    def test_run_json_has_identity_and_measurements_but_no_result(self):
        self._run(_row())
        record = json.loads((self.run_dir / "raw" / "r1" / "run.json").read_text())
        self.assertEqual(record["run_id"], "r1")
        self.assertEqual(record["identity"]["attr"], "glpk-5_0")
        self.assertEqual(record["mps_sha256"], "abc123")
        self.assertIn("wall_seconds", record["measurements"])
        self.assertNotIn("objective", record)
        self.assertNotIn("status", record)

    def test_result_record_shape(self):
        result = self._run(_row(seed=None))
        record = _result_record(_row(seed=None), _build(self.puppet), self.instances, result)
        self.assertEqual(record["solver_seed"], "")
        self.assertEqual(record["raw"], "raw/r1")
        self.assertEqual(record["mps_sha256"], "abc123")
        self.assertNotIn("objective", record)


class HelperTests(unittest.TestCase):
    def test_sha256_of_a_known_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f"
            path.write_bytes(b"hello")
            self.assertEqual(
                _sha256(path),
                "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824")


if __name__ == "__main__":
    unittest.main()
