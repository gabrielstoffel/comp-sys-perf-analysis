"""Tests for pipeline.event_log (feature 001, task T1).

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from pipeline.event_log import EventLog


def read_events(stream: io.StringIO) -> list[dict]:
    return [json.loads(line) for line in stream.getvalue().splitlines()]


class EmitTests(unittest.TestCase):
    def test_line_has_exactly_event_kind_and_data(self):
        stream = io.StringIO()
        EventLog(stream, timestamps=False).emit("raw_file.verified", file="scp41.txt")
        self.assertEqual(read_events(stream),
                         [{"event_kind": "raw_file.verified", "data": {"file": "scp41.txt"}}])

    def test_timestamp_is_added_inside_data(self):
        stream = io.StringIO()
        event = EventLog(stream).emit("raw_file.verified", file="scp41.txt")
        self.assertEqual(list(event), ["event_kind", "data"])
        self.assertRegex(event["data"]["timestamp"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}[+-]\d\d:\d\d$")
        self.assertEqual(read_events(stream), [event])

    def test_event_without_fields(self):
        stream = io.StringIO()
        EventLog(stream, timestamps=False).emit("build_instances.started")
        self.assertEqual(read_events(stream), [{"event_kind": "build_instances.started", "data": {}}])

    def test_one_line_per_event_even_with_newlines_in_values(self):
        stream = io.StringIO()
        events = EventLog(stream, timestamps=False)
        events.emit("a.b", text="line one\nline two")
        events.emit("a.c")
        self.assertEqual(len(stream.getvalue().splitlines()), 2)
        self.assertEqual(read_events(stream)[0]["data"]["text"], "line one\nline two")

    def test_paths_tuples_and_sets_are_serialized(self):
        stream = io.StringIO()
        EventLog(stream, timestamps=False).emit("a.b", path=Path("/x/y"), pair=(1, 2), names={"b", "a"})
        self.assertEqual(read_events(stream)[0]["data"], {"path": "/x/y", "pair": [1, 2], "names": ["a", "b"]})

    def test_unserializable_value_is_an_error(self):
        with self.assertRaises(TypeError):
            EventLog(io.StringIO()).emit("a.b", value=object())

    def test_valid_event_kinds(self):
        for kind in ["a.b", "convert_instance.started", "raw_file.mismatch", "a1.b2.c3"]:
            with self.subTest(kind=kind):
                EventLog(io.StringIO()).emit(kind)

    def test_invalid_event_kinds_are_rejected(self):
        for kind in ["started", "Convert.started", "convert-instance.started", "convert.", ".started",
                     "convert..started", "1convert.started", "convert.Started", "convert started"]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                EventLog(io.StringIO()).emit(kind)

    def test_every_stream_receives_the_same_line(self):
        first, second = io.StringIO(), io.StringIO()
        EventLog(first, second).emit("a.b", x=1)
        self.assertEqual(first.getvalue(), second.getvalue())
        self.assertTrue(first.getvalue())

    def test_at_least_one_stream_is_required(self):
        with self.assertRaises(ValueError):
            EventLog()


class StepTests(unittest.TestCase):
    def test_success_logs_started_then_finished_with_results(self):
        stream = io.StringIO()
        with EventLog(stream, timestamps=False).step("convert_instance", instance="scp41") as result:
            result["rows"] = 200
        started, finished = read_events(stream)
        self.assertEqual(started, {"event_kind": "convert_instance.started", "data": {"instance": "scp41"}})
        self.assertEqual(finished["event_kind"], "convert_instance.finished")
        self.assertEqual(finished["data"]["instance"], "scp41")
        self.assertEqual(finished["data"]["rows"], 200)
        self.assertGreaterEqual(finished["data"]["duration_seconds"], 0)

    def test_failure_logs_failed_and_reraises(self):
        stream = io.StringIO()
        with self.assertRaises(ValueError):
            with EventLog(stream, timestamps=False).step("convert_instance", instance="x") as result:
                result["rows"] = 3
                raise ValueError("row 2 is not covered")
        started, failed = read_events(stream)
        self.assertEqual(started["event_kind"], "convert_instance.started")
        self.assertEqual(failed["event_kind"], "convert_instance.failed")
        self.assertEqual(failed["data"]["error_type"], "ValueError")
        self.assertEqual(failed["data"]["error"], "row 2 is not covered")
        self.assertEqual(failed["data"]["rows"], 3)
        self.assertIn("duration_seconds", failed["data"])

    def test_interruption_is_logged_as_failed(self):
        stream = io.StringIO()
        with self.assertRaises(KeyboardInterrupt):
            with EventLog(stream, timestamps=False).step("build_instances"):
                raise KeyboardInterrupt
        self.assertEqual(read_events(stream)[-1]["data"]["error_type"], "KeyboardInterrupt")

    def test_result_field_overrides_input_field_of_same_name(self):
        stream = io.StringIO()
        with EventLog(stream, timestamps=False).step("a", status="pending") as result:
            result["status"] = "done"
        self.assertEqual(read_events(stream)[-1]["data"]["status"], "done")

    def test_invalid_step_name_is_rejected_before_running(self):
        ran = False
        with self.assertRaises(ValueError):
            with EventLog(io.StringIO()).step("Bad-Name"):
                ran = True
        self.assertFalse(ran)


if __name__ == "__main__":
    unittest.main()
