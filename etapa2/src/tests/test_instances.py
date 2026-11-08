"""Tests for pipeline.instances (feature 001, task T5).

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.logger import Logger
from pipeline.instances.instances import (EXPECTED_MPS_SHA256, InstanceIntegrityError, load_instance_set,
                                read_expected, require_same_models)
from pipeline.instances.orlib_scp_to_mps import build

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "raw" / "orlib"
TINY = "3 4\n 5 1 2 7\n 2 1 2\n 2 2 3\n 1 4\n"


def quiet() -> Logger:
    return Logger(io.StringIO(), timestamps=False)


def event_kinds(stream: io.StringIO) -> list[str]:
    return [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]


class TinySetTests(unittest.TestCase):
    """A one-instance set built by the real converter, with its own expected list."""

    def setUp(self):
        raw = Path(tempfile.mkdtemp())
        (raw / "tiny.txt").write_text(TINY)
        (raw / "SHA256SUMS").write_text(f"{hashlib.sha256(TINY.encode()).hexdigest()}  tiny.txt\n")
        self.store = Path(tempfile.mkdtemp()) / "instances"
        build(raw, self.store, quiet())
        self.expected = Path(tempfile.mkdtemp()) / "expected.sha256"
        self.expected.write_text((self.store / "SHA256SUMS").read_text())

    def test_matching_models_load(self):
        stream = io.StringIO()
        loaded = load_instance_set(self.store, ["tiny"], Logger(stream, timestamps=False), self.expected)
        self.assertEqual(loaded.models, {"tiny": self.store / "tiny.mps"})
        self.assertEqual(loaded.mps_sha256, read_expected(self.expected))
        self.assertEqual(loaded.manifest["instances"][0]["name"], "tiny")
        self.assertEqual(event_kinds(stream), ["verify_instances.started", "expected_hashes.loaded",
                                               "instance.verified", "verify_instances.finished"])

    def test_changed_model_is_refused(self):
        (self.store / "tiny.mps").write_text("NAME TINY\nENDATA\n")
        stream = io.StringIO()
        with self.assertRaisesRegex(InstanceIntegrityError, "tiny: built model has SHA-256"):
            load_instance_set(self.store, ["tiny"], Logger(stream, timestamps=False), self.expected)
        self.assertEqual(event_kinds(stream), ["verify_instances.started", "expected_hashes.loaded",
                                               "instance.mismatch", "verify_instances.failed"])

    def test_instance_without_expected_hash_is_refused(self):
        with self.assertRaisesRegex(InstanceIntegrityError, "scp41: no expected hash"):
            load_instance_set(self.store, ["scp41"], quiet(), self.expected)

    def test_model_not_built_is_refused(self):
        self.expected.write_text(self.expected.read_text() + "a" * 64 + "  other.mps\n")
        with self.assertRaisesRegex(InstanceIntegrityError, "other: .* was not built"):
            load_instance_set(self.store, ["other"], quiet(), self.expected)

    def test_expected_list_must_name_mps_files(self):
        self.expected.write_text("a" * 64 + "  tiny.txt\n")
        with self.assertRaisesRegex(InstanceIntegrityError, "not an .mps file"):
            read_expected(self.expected)

    def test_repeated_names_are_checked_once(self):
        loaded = load_instance_set(self.store, ["tiny", "tiny"], quiet(), self.expected)
        self.assertEqual(list(loaded.models), ["tiny"])


class StudySetTests(unittest.TestCase):
    def test_study_set_built_by_the_converter_passes_the_committed_expected_hashes(self):
        store = Path(tempfile.mkdtemp()) / "instances"
        build(RAW, store, quiet())
        names = list(read_expected(EXPECTED_MPS_SHA256))
        loaded = load_instance_set(store, names, quiet())
        self.assertEqual(sorted(loaded.models), sorted(names))


class RequireSameModelsTests(unittest.TestCase):
    def test_same_models_are_comparable(self):
        manifests = {"run-a": {"mps_sha256": {"scp41": "aa", "scpa1": "bb"}},
                     "run-b": {"mps_sha256": {"scp41": "aa"}}}
        stream = io.StringIO()
        self.assertEqual(require_same_models(manifests, Logger(stream, timestamps=False)),
                         {"scp41": "aa", "scpa1": "bb"})
        started, finished = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(started, {"level": "info", "event_kind": "check_comparability.started",
                                   "data": {"runs": ["run-a", "run-b"]}})
        self.assertEqual(finished["event_kind"], "check_comparability.finished")
        self.assertEqual(finished["data"]["mps_sha256"], {"scp41": "aa", "scpa1": "bb"})

    def test_different_models_are_refused_naming_both_runs(self):
        manifests = {"run-a": {"mps_sha256": {"scp41": "a" * 64}}, "run-b": {"mps_sha256": {"scp41": "c" * 64}}}
        stream = io.StringIO()
        with self.assertRaises(InstanceIntegrityError) as raised:
            require_same_models(manifests, Logger(stream, timestamps=False))
        message = str(raised.exception)
        for fragment in ["scp41", "run-a", "run-b", "a" * 12, "c" * 12]:
            self.assertIn(fragment, message)
        events = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual([e["event_kind"] for e in events], ["check_comparability.started",
                                                             "comparability.conflict", "check_comparability.failed"])
        self.assertEqual(events[1]["data"], {"instance": "scp41", "first_run": "run-a", "first_sha256": "a" * 64,
                                             "run": "run-b", "sha256": "c" * 64})

    def test_run_without_recorded_models_is_refused(self):
        for manifest in [{}, {"mps_sha256": {}}, {"mps_sha256": "aa"}]:
            stream = io.StringIO()
            with self.subTest(manifest=manifest), self.assertRaisesRegex(InstanceIntegrityError, "run-b"):
                require_same_models({"run-a": {"mps_sha256": {"scp41": "aa"}}, "run-b": manifest},
                                    Logger(stream, timestamps=False))
            self.assertIn("comparability.unrecorded_models", event_kinds(stream))

    def test_result_does_not_depend_on_order(self):
        first = {"run-a": {"mps_sha256": {"scpa1": "bb", "scp41": "aa"}}, "run-b": {"mps_sha256": {"scp41": "aa"}}}
        second = dict(reversed(list(first.items())))
        self.assertEqual(require_same_models(first, quiet()), require_same_models(second, quiet()))


if __name__ == "__main__":
    unittest.main()
