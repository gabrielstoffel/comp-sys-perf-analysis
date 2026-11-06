"""Leveled structured logger: one JSON object per line.

A plain logger object with severity methods — ``info``, ``warn``, ``error`` —
for observability of the parts of the pipeline that are not the measured run.

Every line has three keys:

    {"level": "info", "event_kind": "resolve_build.started", "data": {"attr": "glpk-4_60"}}

``level`` is ``info`` | ``warn`` | ``error``. ``event_kind`` names what happened
as ``<step>.<phase>`` (lower-case words joined by ``_``, then dot-separated
parts), e.g. ``resolve_build.started`` / ``.finished`` / ``.failed``. ``data``
holds the event's fields. Unless turned off, the logger adds ``data.timestamp``
(local time, ISO 8601 with milliseconds and UTC offset).

    log = Logger(sys.stderr)
    log.info("resolve_build.started", attr="glpk-4_60")
    log.warn("option.rejected", option="-threads", evidence="No match for threads")
    log.error("resolve_build.failed", attr="glpk-4_60", reason="nix build failed")

This is separate from pipeline.event_log.EventLog (feature 001): same JSON-lines
shape, but a leveled call style instead of a context manager.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from collections.abc import Mapping
from pathlib import Path
from typing import IO, Any

EVENT_KIND = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+$")
LEVELS = ("info", "warn", "error")


class Logger:
    """Writes each log line as one JSON object to every given text stream."""

    def __init__(self, *streams: IO[str], timestamps: bool = True):
        if not streams:
            raise ValueError("Logger needs at least one stream")
        self.streams = streams
        self.timestamps = timestamps

    def info(self, event_kind: str, **data: Any) -> dict[str, Any]:
        """Normal progress: a step started, finished, or a fact was recorded."""
        return self._write("info", event_kind, data)

    def warn(self, event_kind: str, **data: Any) -> dict[str, Any]:
        """Something unexpected that did not stop the operation."""
        return self._write("warn", event_kind, data)

    def error(self, event_kind: str, **data: Any) -> dict[str, Any]:
        """An operation failed."""
        return self._write("error", event_kind, data)

    def _write(self, level: str, event_kind: str, data: Mapping[str, Any]) -> dict[str, Any]:
        if level not in LEVELS:
            raise ValueError(f"invalid level {level!r}: expected one of {LEVELS}")
        if not EVENT_KIND.match(event_kind):
            raise ValueError(f"invalid event_kind {event_kind!r}: expected '<step>.<phase>' "
                             "in lower case, words joined by '_'")
        if self.timestamps:
            data = {"timestamp": _now(), **data}
        line = {"level": level, "event_kind": event_kind, "data": dict(data)}
        text = json.dumps(line, ensure_ascii=False, default=_to_json)
        for stream in self.streams:
            stream.write(text + "\n")
            stream.flush()
        return line


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="milliseconds")


class NullLogger(Logger):
    """A logger that discards everything. Lets callers accept an optional logger
    without scattering ``if log is not None`` checks: default to NullLogger()."""

    def __init__(self):  # no streams required
        self.streams = ()
        self.timestamps = False

    def _write(self, level: str, event_kind: str, data):  # noqa: ANN001
        return {"level": level, "event_kind": event_kind, "data": dict(data)}


def _to_json(value: Any) -> Any:
    """JSON form of the non-JSON types the pipeline logs; anything else is an error."""
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, (tuple, set, frozenset)):
        return sorted(value) if isinstance(value, (set, frozenset)) else list(value)
    raise TypeError(f"cannot log a value of type {type(value).__name__}")
