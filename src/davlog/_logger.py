from __future__ import annotations

import inspect
import json
import os
import sys
import traceback
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

LogLevel = Literal["debug", "info", "warning", "error"]

_LEVELS: dict[LogLevel, int] = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "error": 40,
}
_context_var: ContextVar[dict[str, Any] | None] = ContextVar(
    "davlog_context",
    default=None,
)


@dataclass(frozen=True)
class LoggerConfig:
    app_name: str = ""
    log_dir: str = "logs"
    level: LogLevel = "info"
    include_caller: bool = True
    include_timestamp: bool = True


_config = LoggerConfig()


def configure(
    *,
    app_name: str = "",
    log_dir: str = "logs",
    level: LogLevel = "info",
    include_caller: bool = True,
    include_timestamp: bool = True,
) -> None:
    if level not in _LEVELS:
        raise ValueError(f"Unsupported log level: {level!r}")

    global _config
    _config = LoggerConfig(
        app_name=app_name,
        log_dir=log_dir,
        level=level,
        include_caller=include_caller,
        include_timestamp=include_timestamp,
    )


def get_config() -> LoggerConfig:
    return _config


def bind_context(**values: Any) -> None:
    current = get_context()
    current.update(values)
    _context_var.set(current)


def clear_context(*keys: str) -> None:
    if not keys:
        _context_var.set({})
        return

    current = get_context()
    for key in keys:
        current.pop(key, None)
    _context_var.set(current)


def get_context() -> dict[str, Any]:
    current = _context_var.get()
    if current is None:
        return {}
    return dict(current)


def set_context(values: dict[str, Any]) -> None:
    _context_var.set(dict(values))


def child(**values: Any) -> "BoundLogger":
    return BoundLogger(values)


class BoundLogger:
    def __init__(self, context: dict[str, Any]):
        self._context = dict(context)

    def bind(self, **values: Any) -> "BoundLogger":
        merged = dict(self._context)
        merged.update(values)
        return BoundLogger(merged)

    def debug(
        self,
        topic: str,
        data: dict[str, Any],
        *,
        exc: BaseException | None = None,
    ) -> None:
        _write("debug", topic, data, exc=exc, extra_context=self._context)

    def info(
        self,
        topic: str,
        data: dict[str, Any],
        *,
        exc: BaseException | None = None,
    ) -> None:
        _write("info", topic, data, exc=exc, extra_context=self._context)

    def warning(
        self,
        topic: str,
        data: dict[str, Any],
        *,
        exc: BaseException | None = None,
    ) -> None:
        _write("warning", topic, data, exc=exc, extra_context=self._context)

    def error(
        self,
        topic: str,
        data: dict[str, Any],
        *,
        exc: BaseException | None = None,
    ) -> None:
        _write("error", topic, data, exc=exc, extra_context=self._context)


def _resolve_log_dir() -> Path:
    return Path(_config.log_dir).expanduser().resolve()


def _caller() -> dict[str, Any]:
    frame = inspect.stack()[3]
    return {
        "file": os.path.basename(frame.filename),
        "line": frame.lineno,
        "func": frame.function,
    }


def _timestamp() -> str:
    now = datetime.now().astimezone()
    return now.isoformat(timespec="milliseconds")


def _enrich_error(data: dict[str, Any], exc: BaseException) -> dict[str, Any]:
    enriched = dict(data)
    enriched["error_type"] = type(exc).__name__
    enriched["error"] = str(exc)
    enriched["traceback"] = "".join(
        traceback.format_exception(type(exc), exc, exc.__traceback__)
    )

    root = exc
    seen: set[int] = set()
    while True:
        seen.add(id(root))
        nxt = root.__cause__ or root.__context__
        if nxt is None or id(nxt) in seen:
            break
        root = nxt
    if root is not exc:
        enriched["root_cause"] = {
            "error_type": type(root).__name__,
            "error": str(root),
        }
    return enriched


def _should_log(level: LogLevel) -> bool:
    return _LEVELS[level] >= _LEVELS[_config.level]


def _record(
    level: LogLevel,
    topic: str,
    data: dict[str, Any],
    *,
    exc: BaseException | None,
    extra_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "level": level,
        "topic": topic,
        "data": dict(data),
    }

    if _config.app_name:
        record["app"] = _config.app_name
    if _config.include_timestamp:
        record["ts"] = _timestamp()

    context = get_context()
    if extra_context:
        context.update(extra_context)
    if context:
        record["context"] = context
    if _config.include_caller:
        record["caller"] = _caller()

    active_exc = exc or sys.exc_info()[1]
    if active_exc is not None:
        record["data"] = _enrich_error(record["data"], active_exc)

    return record


def _write(
    level: LogLevel,
    topic: str,
    data: dict[str, Any],
    *,
    exc: BaseException | None = None,
    extra_context: dict[str, Any] | None = None,
) -> None:
    if not _should_log(level):
        return

    log_dir = _resolve_log_dir()
    log_dir.mkdir(parents=True, exist_ok=True)

    now = datetime.now().astimezone()
    filename = f"{now.strftime('%Y%m%d%H')}.{level}.log"
    record = _record(level, topic, data, exc=exc, extra_context=extra_context)

    filepath = log_dir / filename
    try:
        with filepath.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError as write_err:
        sys.stderr.write(
            f"[DAVLOG FALLBACK] Failed to write log ({write_err}): "
            f"{json.dumps(record, ensure_ascii=False)}\n"
        )


def debug(
    topic: str,
    data: dict[str, Any],
    *,
    exc: BaseException | None = None,
) -> None:
    _write("debug", topic, data, exc=exc)


def info(topic: str, data: dict[str, Any], *, exc: BaseException | None = None) -> None:
    _write("info", topic, data, exc=exc)


def warning(
    topic: str, data: dict[str, Any], *, exc: BaseException | None = None
) -> None:
    _write("warning", topic, data, exc=exc)


def error(
    topic: str,
    data: dict[str, Any],
    *,
    exc: BaseException | None = None,
) -> None:
    _write("error", topic, data, exc=exc)
