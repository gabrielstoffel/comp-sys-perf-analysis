"""Structured event log: one JSON object per line.

Every line has exactly two keys:

    {"event_kind": "convert_instance.started", "data": {"instance": "scp41"}}

``event_kind`` names what happened as ``<step>.<phase>``: lower-case words
joined by ``_``, then one or more dot-separated parts. A step uses the phases
``started``, ``finished`` and ``failed``; a single fact uses a descriptive phase
(``raw_file.verified``). ``data`` holds the event's fields.

Unless turned off, the logger adds ``data.timestamp``: local time, ISO 8601 with
milliseconds and UTC offset.

    events = EventLog(sys.stderr)
    events.emit("raw_file.verified", file="scp41.txt")

    with events.step("convert_instance", instance="scp41") as result:
        ...                       # logs convert_instance.started
        result["rows"] = 200      # added to convert_instance.finished
    # an exception logs convert_instance.failed and is re-raised

Design: etapa2/features/001-instances-pipeline.md, section 7.8.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import IO, Any

EVENT_KIND = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")


class EventLog:
    """Writes each event as one JSON line to every given text stream."""

    def __init__(self, *streams: IO[str], timestamps: bool = True):
        if not streams:
            raise ValueError("EventLog needs at least one stream")
        self.streams = streams
        self.timestamps = timestamps

    def emit(self, event_kind: str, **data: Any) -> dict[str, Any]:
        """Write one event and return it."""
        return self._write(event_kind, data)

    @contextmanager
    def step(self, name: str, **data: Any) -> Iterator[dict[str, Any]]:
        """Log ``<name>.started``, then ``<name>.finished`` or ``<name>.failed``.

        Fields the caller puts in the yielded dict are added to the closing
        event. ``finished`` and ``failed`` carry ``duration_seconds``; ``failed``
        also carries ``error_type`` and ``error``, and the exception propagates.
        """
        self._write(f"{name}.started", data)
        result: dict[str, Any] = {}
        started = time.perf_counter()
        try:
            yield result
        except BaseException as error:  # also log interruptions (KeyboardInterrupt)
            self._write(f"{name}.failed", {
                **data, **result,
                "duration_seconds": _seconds_since(started),
                "error_type": type(error).__name__,
                "error": str(error),
            })
            raise
        self._write(f"{name}.finished", {**data, **result, "duration_seconds": _seconds_since(started)})

    def _write(self, event_kind: str, data: Mapping[str, Any]) -> dict[str, Any]:
        if not EVENT_KIND.match(event_kind):
            raise ValueError(f"invalid event_kind {event_kind!r}: expected '<step>.<phase>' "
                             "in lower case, words joined by '_'")
        if self.timestamps:
            data = {"timestamp": _now(), **data}
        event = {"event_kind": event_kind, "data": dict(data)}
        line = json.dumps(event, ensure_ascii=False, default=_to_json)
        for stream in self.streams:
            stream.write(line + "\n")
            stream.flush()
        return event


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="milliseconds")


def _seconds_since(start: float) -> float:
    return round(time.perf_counter() - start, 6)


def _to_json(value: Any) -> Any:
    """JSON form of the non-JSON types the pipeline logs; anything else is an error."""
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (tuple, set, frozenset)):
        return sorted(value) if isinstance(value, (set, frozenset)) else list(value)
    raise TypeError(f"cannot log a value of type {type(value).__name__}")
