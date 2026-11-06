"""Tests for the instance pipeline: event log, OR-Library conversion, integrity rules.

Design: etapa2/features/001-instances-pipeline.md (section "Verificação").
Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from event_log import EventLog  # noqa: E402
from instances import (InstanceIntegrityError, load_instance_set, read_expected,  # noqa: E402
                       require_same_models)
from orlib_scp_to_mps import (InstanceFormatError, SetCoverInstance, build, read_orlib,  # noqa: E402
                              to_mps)

RAW = ROOT / "data" / "raw" / "orlib"
EXPECTED = ROOT / "data" / "expected" / "orlib-mps.sha256"

# 3 rows, 4 columns: row 1 covered by columns 1 and 2, row 2 by 2 and 3, row 3 by 4.
TINY = "3 4\n 5 1 2 7\n 2 1 2\n 2 2 3\n 1 4\n"
TINY_MPS = """NAME          TINY
ROWS
 N  OBJ
 G  R000001
 G  R000002
 G  R000003
COLUMNS
    X000001 OBJ 5 R000001 1
    X000002 OBJ 1 R000001 1
    X000002 R000002 1
    X000003 OBJ 2 R000002 1
    X000004 OBJ 7 R000003 1
RHS
 RHS1 R000001 1
 RHS1 R000002 1
 RHS1 R000003 1
BOUNDS
 BV BND1 X000001
 BV BND1 X000002
 BV BND1 X000003
 BV BND1 X000004
ENDATA
"""


def write(directory: Path, name: str, text: str) -> Path:
    path = directory / name
    path.write_text(text, encoding="ascii")
    return path


def quiet() -> EventLog:
    return EventLog(io.StringIO())


class EventLogTests(unittest.TestCase):
    def lines(self, stream: io.StringIO) -> list[dict]:
        return [json.loads(line) for line in stream.getvalue().splitlines()]

    def test_format_is_exactly_event_kind_and_data(self):
        stream = io.StringIO()
        EventLog(stream).emit("raw_file.verified", file="scp41.txt")
        [event] = self.lines(stream)
        self.assertEqual(set(event), {"event_kind", "data"})
        self.assertEqual(event["event_kind"], "raw_file.verified")
        self.assertEqual(event["data"]["file"], "scp41.txt")
        self.assertIn("timestamp", event["data"])

    def test_one_line_per_event_and_no_timestamps_when_disabled(self):
        stream = io.StringIO()
        EventLog(stream, timestamps=False).emit("a.b", text="line one\nline two", path=Path("/x"))
        self.assertEqual(len(stream.getvalue().splitlines()), 1)
        self.assertEqual(self.lines(stream)[0]["data"], {"text": "line one\nline two", "path": "/x"})

    def test_invalid_event_kinds_are_rejected(self):
        for kind in ["started", "Convert.started", "convert-instance.started", "convert.", ".started"]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                EventLog(io.StringIO()).emit(kind)

    def test_step_logs_started_and_finished_with_results(self):
        stream = io.StringIO()
        with EventLog(stream, timestamps=False).step("convert_instance", instance="scp41") as result:
            result["rows"] = 200
        started, finished = self.lines(stream)
        self.assertEqual(started, {"event_kind": "convert_instance.started", "data": {"instance": "scp41"}})
        self.assertEqual(finished["event_kind"], "convert_instance.finished")
        self.assertEqual(finished["data"]["rows"], 200)
        self.assertGreaterEqual(finished["data"]["duration_seconds"], 0)

    def test_step_logs_failure_and_reraises(self):
        stream = io.StringIO()
        with self.assertRaises(KeyError):
            with EventLog(stream, timestamps=False).step("convert_instance", instance="x"):
                raise KeyError("missing")
        failed = self.lines(stream)[-1]
        self.assertEqual(failed["event_kind"], "convert_instance.failed")
        self.assertEqual(failed["data"]["error_type"], "KeyError")

    def test_every_stream_receives_the_event(self):
        first, second = io.StringIO(), io.StringIO()
        EventLog(first, second).emit("a.b")
        self.assertEqual(first.getvalue(), second.getvalue())


class ReadOrlibTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def test_tiny_instance(self):
        instance = read_orlib(write(self.tmp, "tiny.txt", TINY))
        self.assertEqual(instance, SetCoverInstance("tiny", (5, 1, 2, 7), ((1, 2), (2, 3), (4,))))
        self.assertEqual((instance.row_count, instance.column_count, instance.nonzeros), (3, 4, 5))

    def test_published_dimensions(self):
        for name, rows, columns in [("scp41", 200, 1000), ("scpa1", 300, 3000), ("scpnre1", 500, 5000)]:
            with self.subTest(name=name):
                instance = read_orlib(RAW / f"{name}.txt")
                self.assertEqual((instance.row_count, instance.column_count), (rows, columns))

    def test_malformed_files_are_rejected(self):
        cases = {
            "truncated": "3 4\n 5 1 2 7\n 2 1 2\n",
            "trailing data": TINY + " 9\n",
            "column out of range": "1 2\n 1 1\n 1 3\n",
            "repeated column": "1 2\n 1 1\n 2 1 1\n",
            "uncovered row": "1 2\n 1 1\n 0\n",
            "not an integer": "1 2\n 1 x\n 1 1\n",
            "non-positive size": "0 2\n 1 1\n",
        }
        for label, text in cases.items():
            with self.subTest(case=label), self.assertRaises(InstanceFormatError):
                read_orlib(write(self.tmp, "bad.txt", text))


class ToMpsTests(unittest.TestCase):
    def test_tiny_instance_layout(self):
        instance = read_orlib(write(Path(tempfile.mkdtemp()), "tiny.txt", TINY))
        self.assertEqual(to_mps(instance), TINY_MPS)

    def test_conversion_reproduces_the_expected_hashes(self):
        """The committed hashes are what the converter produces from the raw files."""
        out = Path(tempfile.mkdtemp())
        entries = build(RAW, out, quiet())
        self.assertEqual({entry["name"]: entry["mps_sha256"] for entry in entries}, read_expected(EXPECTED))
        self.assertEqual((out / "SHA256SUMS").read_text(), EXPECTED.read_text())

    def test_build_refuses_a_modified_raw_file(self):
        raw = Path(tempfile.mkdtemp())
        write(raw, "tiny.txt", TINY)
        write(raw, "SHA256SUMS", "0" * 64 + "  data/raw/orlib/tiny.txt\n")
        with self.assertRaises(InstanceFormatError):
            build(raw, Path(tempfile.mkdtemp()), quiet())


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.store = Path(tempfile.mkdtemp())
        raw = Path(tempfile.mkdtemp())
        write(raw, "tiny.txt", TINY)
        digest = hashlib.sha256(TINY.encode()).hexdigest()
        write(raw, "SHA256SUMS", f"{digest}  data/raw/orlib/tiny.txt\n")
        build(raw, self.store, quiet())
        self.expected = write(Path(tempfile.mkdtemp()), "expected.sha256", (self.store / "SHA256SUMS").read_text())

    def test_matching_models_load(self):
        loaded = load_instance_set(self.store, ["tiny"], quiet(), self.expected)
        self.assertEqual(loaded.models["tiny"], self.store / "tiny.mps")

    def test_changed_model_is_refused(self):
        (self.store / "tiny.mps").write_text("NAME TINY\nENDATA\n")
        with self.assertRaises(InstanceIntegrityError):
            load_instance_set(self.store, ["tiny"], quiet(), self.expected)

    def test_unknown_instance_is_refused(self):
        with self.assertRaises(InstanceIntegrityError):
            load_instance_set(self.store, ["scp41"], quiet(), self.expected)

    def test_runs_on_the_same_models_are_comparable(self):
        manifests = {"run-a": {"mps_sha256": {"scp41": "aa", "scpa1": "bb"}},
                     "run-b": {"mps_sha256": {"scp41": "aa"}}}
        self.assertEqual(require_same_models(manifests), {"scp41": "aa", "scpa1": "bb"})

    def test_runs_on_different_models_are_refused(self):
        manifests = {"run-a": {"mps_sha256": {"scp41": "aa"}}, "run-b": {"mps_sha256": {"scp41": "cc"}}}
        with self.assertRaisesRegex(InstanceIntegrityError, "run-a.*run-b|run-b.*run-a"):
            require_same_models(manifests)

    def test_recorded_runs_used_the_expected_models(self):
        """Every committed run record solved the models pinned in data/expected."""
        expected = read_expected(EXPECTED)
        manifests = {path.parent.name: json.loads(path.read_text())
                     for path in (ROOT / "data" / "runs").glob("smoke-*/manifest.json")}
        if not manifests:
            self.skipTest("no smoke runs in data/runs")
        for name, digest in require_same_models(manifests).items():
            self.assertEqual(digest, expected[name])


if __name__ == "__main__":
    unittest.main()
