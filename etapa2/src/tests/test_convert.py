"""Tests for MPS writing and the convert/build commands.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from pipeline.logger import Logger
from pipeline.instances.orlib_scp_to_mps import (RawDataError, SetCoverInstance, build, main, read_checksums,
                                       read_orlib, to_mps)

REPO = Path(__file__).resolve().parents[3]
RAW = REPO / "data" / "raw" / "orlib"
EXPECTED_MPS = REPO / "data" / "expected" / "orlib-mps.sha256"
# Every instance the study registers (data/raw/orlib/SHA256SUMS), in the order `build` writes them.
# Adding an instance means adding it here too: this test is the guard against an unreviewed change.
# The first eight are the instances of campaigns 1 and 2; the rest were added for campaign 3.
STUDY = [
    "scp41",
    "scpa1",
    "scpa2",
    "scpa3",
    "scpa4",
    "scpb1",
    "scpb2",
    "scpb3",
    "scpb4",
    "scpc1",
    "scpc2",
    "scpc3",
    "scpc4",
    "scpd1",
    "scpd2",
    "scpd3",
    "scpd4",
    "scpd5",
    "scpe1",
    "scpnre1",
    "scpnre2",
    "scpnre3",
    "scpnre4",
    "scpnre5",
    "scpnrf1",
    "scpnrf2",
    "scpnrf3",
    "scpnrf4",
    "scpnrf5",
    "syn400d06s1",
    "syn400d06s2",
    "syn400d06s3",
    "syn400d06s4",
    "syn400d07s1",
    "syn400d09s1",
    "syn500d05s1",
    "syn500d07s1",
]


def expected_hashes() -> dict[str, str]:
    """{instance: expected MPS SHA-256} from data/expected/orlib-mps.sha256."""
    return {Path(name).stem: digest for digest, name in
            (line.split("  ") for line in EXPECTED_MPS.read_text().splitlines())}

# 3 rows, 4 columns. Row 1 is covered by columns 1 and 2, row 2 by 2 and 3, row 3 by 4.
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


def quiet() -> Logger:
    return Logger(io.StringIO(), timestamps=False)


def sha256_line(text: str, name: str) -> str:
    return f"{hashlib.sha256(text.encode()).hexdigest()}  data/raw/orlib/{name}\n"


class ToMpsTests(unittest.TestCase):
    def test_tiny_instance_exact_text(self):
        instance = SetCoverInstance(name="tiny", costs=(5, 1, 2, 7), rows=((1, 2), (2, 3), (4,)))
        self.assertEqual(to_mps(instance), TINY_MPS)

    def test_column_covering_no_row_has_only_its_cost(self):
        instance = SetCoverInstance(name="t", costs=(3, 9), rows=((1,),))
        self.assertIn("    X000002 OBJ 9\n", to_mps(instance))
        self.assertNotIn("X000002 OBJ 9 R", to_mps(instance))

    def test_study_models_have_the_expected_hashes(self):
        for name, digest in expected_hashes().items():
            with self.subTest(instance=name):
                generated = to_mps(read_orlib(RAW / f"{name}.txt")).encode("ascii")
                self.assertEqual(hashlib.sha256(generated).hexdigest(), digest)


class ReadChecksumsTests(unittest.TestCase):
    def write(self, text: str) -> Path:
        path = Path(tempfile.mkdtemp()) / "SHA256SUMS"
        path.write_text(text)
        return path

    def test_study_checksums(self):
        self.assertEqual(sorted(read_checksums(RAW / "SHA256SUMS")), [f"{name}.txt" for name in STUDY])

    def test_binary_marker_and_blank_lines(self):
        digest = "a" * 64
        self.assertEqual(read_checksums(self.write(f"\n{digest} *dir/x.txt\n")), {"x.txt": digest})

    def test_malformed_files_are_rejected(self):
        digest = "a" * 64
        cases = {"short hash": "abc  x.txt\n", "upper case": "A" * 64 + "  x.txt\n", "no file": digest + "  \n",
                 "listed twice": f"{digest}  x.txt\n{digest}  other/x.txt\n", "empty": "\n"}
        for label, text in cases.items():
            with self.subTest(case=label), self.assertRaises(RawDataError):
                read_checksums(self.write(text))


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.raw = Path(tempfile.mkdtemp())
        self.out = Path(tempfile.mkdtemp()) / "instances"

    def tiny_raw(self, checksums: str | None = None) -> None:
        (self.raw / "tiny.txt").write_text(TINY)
        (self.raw / "SHA256SUMS").write_text(checksums if checksums is not None else sha256_line(TINY, "tiny.txt"))

    def test_study_instances(self):
        entries = build(RAW, self.out, quiet())
        self.assertEqual([entry["name"] for entry in entries], STUDY)
        self.assertEqual((self.out / "SHA256SUMS").read_text(), EXPECTED_MPS.read_text())
        for name, digest in expected_hashes().items():
            self.assertEqual(hashlib.sha256((self.out / f"{name}.mps").read_bytes()).hexdigest(), digest)

    def test_manifest_contents(self):
        build(RAW, self.out, quiet())
        manifest = json.loads((self.out / "instances.json").read_text())
        self.assertEqual(manifest["format_version"], 1)
        self.assertEqual(manifest["converter"], "etapa2/src/pipeline/orlib_scp_to_mps.py")
        self.assertRegex(manifest["converter_sha256"], r"^[0-9a-f]{64}$")
        scp41 = manifest["instances"][0]
        self.assertEqual(scp41, {
            "name": "scp41", "source_file": "scp41.txt",
            "source_sha256": "85788fe18b2af8034fea25619a8ce0e8db1c870935854f73d9be4bb721ae445e",
            "rows": 200, "columns": 1000, "nonzeros": 4009, "density": 0.020045, "cost_min": 1, "cost_max": 100,
            "mps_file": "scp41.mps", "mps_sha256": "50bd53014edd658ef10a5c3aea96051a677625622cd4d78f94bfa19584a0883b",
        })

    def test_output_is_deterministic(self):
        build(RAW, self.out, quiet())
        again = Path(tempfile.mkdtemp()) / "again"
        build(RAW, again, quiet())
        for path in sorted(self.out.iterdir()):
            self.assertEqual(path.read_bytes(), (again / path.name).read_bytes(), path.name)

    def test_only_listed_files_are_converted(self):
        self.tiny_raw()
        (self.raw / "unlisted.txt").write_text(TINY)
        build(self.raw, self.out, quiet())
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["SHA256SUMS", "instances.json", "tiny.mps"])

    def test_modified_raw_file_is_refused_before_anything_is_written(self):
        self.tiny_raw(checksums="0" * 64 + "  data/raw/orlib/tiny.txt\n")
        stream = io.StringIO()
        with self.assertRaises(RawDataError):
            build(self.raw, self.out, Logger(stream, timestamps=False))
        self.assertFalse(self.out.exists())
        kinds = [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]
        self.assertEqual(kinds, ["build_instances.started", "raw_file.mismatch", "build_instances.failed"])

    def test_listed_file_missing(self):
        self.tiny_raw(checksums=sha256_line(TINY, "tiny.txt") + sha256_line(TINY, "gone.txt"))
        with self.assertRaisesRegex(RawDataError, "gone.txt"):
            build(self.raw, self.out, quiet())

    def test_non_empty_output_directory_is_refused(self):
        self.tiny_raw()
        self.out.mkdir()
        (self.out / "old.mps").write_text("stale")
        with self.assertRaisesRegex(RawDataError, "not empty"):
            build(self.raw, self.out, quiet())

    def test_event_sequence(self):
        self.tiny_raw()
        stream = io.StringIO()
        build(self.raw, self.out, Logger(stream, timestamps=False))
        events = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual([e["event_kind"] for e in events], [
            "build_instances.started", "raw_file.verified", "convert_instance.started",
            "convert_instance.finished", "build_instances.finished"])
        self.assertEqual(events[3]["data"]["mps_sha256"], hashlib.sha256(TINY_MPS.encode()).hexdigest())
        self.assertEqual(events[-1]["data"]["instances"], ["tiny"])


class CommandLineTests(unittest.TestCase):
    def run_main(self, *args: str) -> tuple[int, str]:
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code = main(["--no-timestamps", *args])
        return code, stderr.getvalue()

    def test_convert(self):
        directory = Path(tempfile.mkdtemp())
        (directory / "tiny.txt").write_text(TINY)
        code, stderr = self.run_main("convert", str(directory / "tiny.txt"), str(directory / "tiny.mps"))
        self.assertEqual(code, 0)
        self.assertEqual((directory / "tiny.mps").read_text(), TINY_MPS)
        self.assertIn('"event_kind": "convert_instance.finished"', stderr)

    def test_error_gives_exit_code_1_and_a_message(self):
        directory = Path(tempfile.mkdtemp())
        (directory / "bad.txt").write_text("1 2\n 1 1\n 1 3\n")
        code, stderr = self.run_main("convert", str(directory / "bad.txt"), str(directory / "bad.mps"))
        self.assertEqual(code, 1)
        self.assertIn("error: bad.txt, line 3: row 1 refers to column 3", stderr)
        self.assertIn('"event_kind": "convert_instance.failed"', stderr)

    def test_build(self):
        out = Path(tempfile.mkdtemp()) / "instances"
        code, _ = self.run_main("build", "--raw-dir", str(RAW), "--out", str(out))
        self.assertEqual(code, 0)
        self.assertTrue((out / "instances.json").is_file())


if __name__ == "__main__":
    unittest.main()
