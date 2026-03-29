# davlog

`davlog` is a small structured JSON logger for Python projects.

It is designed for the usage pattern you wanted:

- configure once at application startup
- import it anywhere in the project
- call `logger.info(...)` directly
- optionally bind request or job context once at the entry point

## Features

- JSON line logs
- hourly log files split by level
- request or job context via `ContextVar`
- automatic exception traceback capture
- caller metadata
- no framework dependency

## Install

### Local development

```bash
uv sync
```

### Use from another project

If this repo is on GitHub:

```bash
uv add git+https://github.com/your-name/davlog.git
```

Or after publishing to PyPI:

```bash
uv add davlog
```

## Quick Start

### 1. Configure once at startup

```python
import davlog as logger

logger.configure(
    app_name="docmind",
    log_dir="logs",
    level="info",
)
```

### 2. Use anywhere in the project

```python
import davlog as logger

logger.info("user_created", {"user_id": 123})
logger.warning("quota_near_limit", {"user_id": 123, "used": 92})
```

### 3. Capture exceptions

```python
import davlog as logger

try:
    1 / 0
except Exception as exc:
    logger.error("division_failed", {"input": "1/0"}, exc=exc)
```

## Context Binding

Bind request, job, or tenant context once at the entry point. All log records in
the same async context will automatically include it.

```python
import davlog as logger

logger.bind_context(request_id="req-123", user_id=42)
logger.info("chat_started", {"kb_id": 8})
logger.clear_context()
```

## FastAPI Example

```python
import uuid

import davlog as logger
from fastapi import FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex
        logger.bind_context(request_id=request_id)

        try:
            response = await call_next(request)
        finally:
            logger.clear_context()

        response.headers["X-Request-Id"] = request_id
        return response


app = FastAPI()


@app.on_event("startup")
async def startup() -> None:
    logger.configure(app_name="docmind", log_dir="logs", level="info")


app.add_middleware(RequestContextMiddleware)
```

## Output Shape

Example JSON line:

```json
{
  "level": "info",
  "topic": "http_request",
  "data": {
    "path": "/chat"
  },
  "app": "docmind",
  "ts": "2026-03-29T12:00:00.123+08:00",
  "context": {
    "request_id": "req-123"
  },
  "caller": {
    "file": "chat.py",
    "line": 42,
    "func": "create_chat"
  }
}
```

## Notes

- Business files should not call `configure()` repeatedly.
- Configure once in the app entry point.
- In project files, just `import davlog as logger`.

## Suggested Layout In Your App

```python
# app startup
import davlog as logger

logger.configure(app_name="my-app", log_dir="logs", level="info")
```

```python
# business file
import davlog as logger

logger.info("order_created", {"order_id": 1})
```
