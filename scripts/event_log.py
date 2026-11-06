"""Structured event log: one JSON object per line.

Every line has exactly two keys:

    {"event_kind": "convert_instance.started", "data": {...}}

``event_kind`` is ``<step>.<phase>``: lower-case words joined by ``_``, then one
or more dot-separated parts. Steps use the phases ``started``, ``finished`` and
``failed``; single facts use a descriptive phase (``raw_file.verified``).
``data`` holds the event's fields. The logger adds ``data.timestamp`` (local
time, ISO 8601 with offset) unless timestamps are turned off.

Usage:

    from event_log import EventLog

    events = EventLog()                      # writes to stderr
    with events.step("convert_instance", instance="scp41"):
        ...                                  # .started, then .finished or .failed
    events.emit("raw_file.verified", path="data/raw/orlib/scp41.txt")

Design: etapa2/features/001-instances-pipeline.md, section "Log de eventos".
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any, Iterator

EVENT_KIND = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


def _json_default(value: Any) -> Any:
    """Serialize the few non-JSON types the pipeline logs."""
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (set, frozenset, tuple)):
        return list(value)
    raise TypeError(f"cannot log value of type {type(value).__name__}")


class EventLog:
    """Writes events to one or more text streams, one JSON line per event."""

    def __init__(self, *streams: IO[str], timestamps: bool = True):
        self.streams: list[IO[str]] = list(streams) or [sys.stderr]
        self.timestamps = timestamps

    def add_stream(self, stream: IO[str]) -> None:
        self.streams.append(stream)

    def emit(self, event_kind: str, **data: Any) -> dict[str, Any]:
        """Write one event and return it (useful in tests)."""
        if not EVENT_KIND.match(event_kind):
            raise ValueError(f"invalid event_kind {event_kind!r}; expected '<step>.<phase>'")
        if self.timestamps:
            data = {"timestamp": dt.datetime.now().astimezone().isoformat(timespec="milliseconds"), **data}
        event = {"event_kind": event_kind, "data": data}
        line = json.dumps(event, ensure_ascii=False, default=_json_default)
        for stream in self.streams:
            stream.write(line + "\n")
            stream.flush()
        return event

    @contextmanager
    def step(self, name: str, **data: Any) -> Iterator[dict[str, Any]]:
        """Log ``<name>.started``, then ``<name>.finished`` or ``<name>.failed``.

        The caller may add result fields to the yielded dict; they are logged in
        ``.finished``. A failure is logged with the error and re-raised.
        """
        self.emit(f"{name}.started", **data)
        result: dict[str, Any] = {}
        started = time.perf_counter()
        try:
            yield result
        except BaseException as error:
            self.emit(f"{name}.failed", **data, **result,
                      duration_seconds=round(time.perf_counter() - started, 6),
                      error_type=type(error).__name__, error=str(error))
            raise
        self.emit(f"{name}.finished", **data, **result,
                  duration_seconds=round(time.perf_counter() - started, 6))
