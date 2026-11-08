"""Tests for pipeline.design (feature 003 T2): read and validate the DOE directive.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from pipeline.design.design import (
    COLUMNS,
    Design,
    DesignError,
    load_design,
    parse_design,
    validate,
)
from pipeline.logger import Logger
from pipeline.solvers.solvers import parse_catalog

HEADER = ",".join(COLUMNS)


def _catalog():
    return parse_catalog(json.dumps({
        "glpk-5_0": {
            "attr": "glpk-5_0", "solver": "GLPK", "version": "5.0",
            "release_date": "2020-12-16", "toolchain": "current", "nixpkgs": "13e53762c5af",
            "compiler": "16.2.0", "executable": "glpsol", "reported_version": "5.0",
            "out_path": "/nix/store/aaa-glpk-5.0",
        },
        "cbc-2_10_8": {
            "attr": "cbc-2_10_8", "solver": "CBC", "version": "2.10.8",
            "release_date": "2022-05-05", "toolchain": "current", "nixpkgs": "13e53762c5af",
            "compiler": "16.2.0", "executable": "cbc", "reported_version": "2.10.8",
            "out_path": "/nix/store/bbb-cbc-2.10.8",
        },
    }))


INSTANCES = ["scp41", "scpa1", "scpnre1"]


def _row(order, run_id, solver, version, attr, instance, rep, seed, limit):
    return f"{run_id},{order},{solver},{version},{attr},{instance},{rep},{seed},{limit}"


def _csv(*rows):
    return HEADER + "\n" + "\n".join(rows) + "\n"


# A valid two-row design: GLPK (no seed) and CBC (seeded), out of order to test sorting.
VALID = _csv(
    _row(2, "r2", "CBC", "2.10.8", "cbc-2_10_8", "scp41", 1, 1337, 60),
    _row(1, "r1", "GLPK", "5.0", "glpk-5_0", "scpa1", 1, "", 60),
)


class ParseTests(unittest.TestCase):
    def test_parses_valid_rows(self):
        rows = parse_design(VALID)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0].run_id, "r2")  # file order preserved by parse
        self.assertIsNone(rows[1].solver_seed)  # GLPK
        self.assertEqual(rows[0].solver_seed, 1337)  # CBC

    def test_empty_text_fails(self):
        with self.assertRaises(DesignError):
            parse_design("")

    def test_wrong_header_fails(self):
        with self.assertRaises(DesignError):
            parse_design("a,b,c\n1,2,3\n")

    def test_header_but_no_rows_fails(self):
        with self.assertRaises(DesignError):
            parse_design(HEADER + "\n")

    def test_glpk_with_seed_fails(self):
        bad = _csv(_row(1, "r1", "GLPK", "5.0", "glpk-5_0", "scp41", 1, 99, 60))
        with self.assertRaises(DesignError):
            parse_design(bad)

    def test_cbc_without_seed_fails(self):
        bad = _csv(_row(1, "r1", "CBC", "2.10.8", "cbc-2_10_8", "scp41", 1, "", 60))
        with self.assertRaises(DesignError):
            parse_design(bad)

    def test_non_integer_order_fails(self):
        bad = _csv(_row("x", "r1", "GLPK", "5.0", "glpk-5_0", "scp41", 1, "", 60))
        with self.assertRaises(DesignError):
            parse_design(bad)

    def test_non_positive_time_limit_fails(self):
        bad = _csv(_row(1, "r1", "GLPK", "5.0", "glpk-5_0", "scp41", 1, "", 0))
        with self.assertRaises(DesignError):
            parse_design(bad)


class ValidateTests(unittest.TestCase):
    def setUp(self):
        self.catalog = _catalog()

    def test_valid_design_sorted_by_order(self):
        rows = validate(parse_design(VALID), self.catalog, INSTANCES)
        self.assertEqual([r.order for r in rows], [1, 2])
        self.assertEqual([r.run_id for r in rows], ["r1", "r2"])

    def test_unknown_build_attr_fails(self):
        bad = _csv(_row(1, "r1", "GLPK", "5.0", "glpk-9_9", "scp41", 1, "", 60))
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)

    def test_solver_mismatch_with_catalogue_fails(self):
        # build_attr is GLPK in the catalogue, but the row claims CBC.
        bad = _csv(_row(1, "r1", "CBC", "5.0", "glpk-5_0", "scp41", 1, 1, 60))
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)

    def test_version_mismatch_with_catalogue_fails(self):
        bad = _csv(_row(1, "r1", "GLPK", "4.99", "glpk-5_0", "scp41", 1, "", 60))
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)

    def test_unknown_instance_fails(self):
        bad = _csv(_row(1, "r1", "GLPK", "5.0", "glpk-5_0", "nope", 1, "", 60))
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)

    def test_duplicate_run_id_fails(self):
        bad = _csv(
            _row(1, "dup", "GLPK", "5.0", "glpk-5_0", "scp41", 1, "", 60),
            _row(2, "dup", "CBC", "2.10.8", "cbc-2_10_8", "scp41", 1, 1, 60),
        )
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)

    def test_duplicate_order_fails(self):
        bad = _csv(
            _row(1, "r1", "GLPK", "5.0", "glpk-5_0", "scp41", 1, "", 60),
            _row(1, "r2", "CBC", "2.10.8", "cbc-2_10_8", "scp41", 1, 1, 60),
        )
        with self.assertRaises(DesignError):
            validate(parse_design(bad), self.catalog, INSTANCES)


class LoadDesignTests(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = Path(tempfile.mkdtemp())
        self.catalog = _catalog()

    def _write(self, text: str) -> Path:
        path = self.dir / "design.csv"
        path.write_text(text, encoding="utf-8")
        return path

    def test_load_valid(self):
        design = load_design(self._write(VALID), self.catalog, INSTANCES)
        self.assertIsInstance(design, Design)
        self.assertEqual(design.run_ids, ["r1", "r2"])

    def test_missing_file_fails(self):
        with self.assertRaises(DesignError):
            load_design(self.dir / "nope.csv", self.catalog, INSTANCES)

    def test_logs_design_loaded(self):
        stream = io.StringIO()
        load_design(self._write(VALID), self.catalog, INSTANCES, log=Logger(stream, timestamps=False))
        loaded = [json.loads(line) for line in stream.getvalue().splitlines()
                  if json.loads(line)["event_kind"] == "design.loaded"]
        self.assertEqual(len(loaded), 1)
        self.assertEqual(loaded[0]["data"]["cells"], 2)
        self.assertEqual(loaded[0]["data"]["solvers"], ["CBC", "GLPK"])

    def test_summary_reports_factor_levels(self):
        design = load_design(self._write(VALID), self.catalog, INSTANCES)
        summary = design.summary()
        self.assertEqual(summary["cells"], 2)
        self.assertEqual(summary["solvers"], ["CBC", "GLPK"])
        self.assertEqual(summary["instances"], ["scp41", "scpa1"])
        self.assertEqual(summary["max_repetition"], 1)

    def test_logs_design_invalid_on_error(self):
        stream = io.StringIO()
        bad = self._write(_csv(_row(1, "r1", "GLPK", "5.0", "glpk-9_9", "scp41", 1, "", 60)))
        with self.assertRaises(DesignError):
            load_design(bad, self.catalog, INSTANCES, log=Logger(stream, timestamps=False))
        lines = [json.loads(line) for line in stream.getvalue().splitlines()]
        invalid = [e for e in lines if e["event_kind"] == "design.invalid"]
        self.assertEqual(len(invalid), 1)
        self.assertEqual(invalid[0]["level"], "error")


if __name__ == "__main__":
    unittest.main()
