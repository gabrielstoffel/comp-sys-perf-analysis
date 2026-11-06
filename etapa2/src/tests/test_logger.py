"""Tests for pipeline.logger.Logger (leveled structured logger).

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import unittest

from pipeline.logger import Logger, NullLogger


def lines(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines()]


class LoggerTests(unittest.TestCase):
    def test_info_line_shape(self):
        s = io.StringIO()
        Logger(s, timestamps=False).info("resolve_build.started", attr="glpk-4_60")
        self.assertEqual(lines(s), [{
            "level": "info",
            "event_kind": "resolve_build.started",
            "data": {"attr": "glpk-4_60"},
        }])

    def test_levels(self):
        s = io.StringIO()
        log = Logger(s, timestamps=False)
        log.info("a.started")
        log.warn("b.skipped", reason="x")
        log.error("c.failed", reason="y")
        got = [(e["level"], e["event_kind"]) for e in lines(s)]
        self.assertEqual(got, [("info", "a.started"), ("warn", "b.skipped"), ("error", "c.failed")])

    def test_timestamp_added_inside_data(self):
        s = io.StringIO()
        event = Logger(s).info("x.started", a=1)
        self.assertRegex(event["data"]["timestamp"],
                         r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$")

    def test_no_fields(self):
        s = io.StringIO()
        Logger(s, timestamps=False).info("build.started")
        self.assertEqual(lines(s), [{"level": "info", "event_kind": "build.started", "data": {}}])

    def test_one_line_per_call_even_with_newlines(self):
        s = io.StringIO()
        Logger(s, timestamps=False).error("x.failed", msg="line1\nline2")
        self.assertEqual(len(s.getvalue().splitlines()), 1)

    def test_writes_to_multiple_streams(self):
        a, b = io.StringIO(), io.StringIO()
        Logger(a, b, timestamps=False).info("x.started")
        self.assertEqual(a.getvalue(), b.getvalue())

    def test_invalid_event_kind_rejected(self):
        with self.assertRaises(ValueError):
            Logger(io.StringIO()).info("NotValid")  # no phase, upper case

    def test_requires_a_stream(self):
        with self.assertRaises(ValueError):
            Logger()

    def test_path_and_set_serialised(self):
        from pathlib import Path
        s = io.StringIO()
        Logger(s, timestamps=False).info("x.started", p=Path("/nix/store/x"), versions={"b", "a"})
        data = lines(s)[0]["data"]
        self.assertEqual(data["p"], "/nix/store/x")
        self.assertEqual(data["versions"], ["a", "b"])  # sets sorted


class NullLoggerTests(unittest.TestCase):
    def test_discards_everything(self):
        log = NullLogger()
        # Returns the line dict but writes nowhere; no exception.
        out = log.info("x.started", a=1)
        self.assertEqual(out["event_kind"], "x.started")

    def test_all_levels_are_noops(self):
        log = NullLogger()
        self.assertIsNotNone(log.warn("x.skipped"))
        self.assertIsNotNone(log.error("x.failed"))


if __name__ == "__main__":
    unittest.main()
