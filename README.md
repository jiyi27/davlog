# davlog

`davlog` is a small structured JSON logger for Python projects.

It is designed for a simple usage pattern:

- JSON log output
- configure once at application startup
- import it anywhere and call `logger.info(...)` directly

It can also keep the same `request_id` across one full request chain so you can
trace a single request when debugging. See
[examples/fastapi_request_context.py](/Users/david/codes/python/davlog/examples/fastapi_request_context.py).

## Main Features

- JSON line output
- configure once at application startup
- import it anywhere and call `logger.info(...)` directly
- automatic exception traceback capture
- optional request-scoped context such as `request_id`

## Install

### From GitHub

```bash
uv add git+https://github.com/jiyi27/davlog.git
```

### From PyPI

```bash
uv add davlog
```

## Quick Start

Configure once at application startup:

```python
import davlog as logger

logger.configure(
    log_dir="logs",
    level="info",
)
```

Import and use it anywhere in the project:

```python
import davlog as logger

logger.info("user_created", {"user_id": 123})
logger.warning("quota_near_limit", {"user_id": 123, "used": 92})
```

Log exceptions with traceback details:

```python
import davlog as logger

try:
    1 / 0
except Exception as exc:
    logger.error("division_failed", {"input": "1/0"}, exc=exc)
```

More complete examples:

- [examples/basic_usage.py](/Users/david/codes/python/davlog/examples/basic_usage.py)
- [examples/fastapi_app.py](/Users/david/codes/python/davlog/examples/fastapi_app.py)
- [examples/context_binding.py](/Users/david/codes/python/davlog/examples/context_binding.py)
- [examples/fastapi_request_context.py](/Users/david/codes/python/davlog/examples/fastapi_request_context.py)

## FastAPI Example

See [examples/fastapi_app.py](/Users/david/codes/python/davlog/examples/fastapi_app.py) for a minimal FastAPI example using `lifespan`.
If you also want one request to keep the same `request_id` across the full call
chain, see [examples/fastapi_request_context.py](/Users/david/codes/python/davlog/examples/fastapi_request_context.py).

## Output Shape

Example JSON line:

```json
{
  "level": "info",
  "topic": "http_request",
  "data": {
    "path": "/chat"
  },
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

## Recommended Usage

- Call `configure()` once in your app entry point.
- In business code, just `import davlog as logger`.
- Use `bind_context()` and `clear_context()` only when you want shared context
  across multiple log entries.
- Avoid calling `configure()` repeatedly in business modules.

## Typical Project Pattern

```python
# app startup
import davlog as logger

logger.configure(log_dir="logs", level="info")
```

```python
# business file
import davlog as logger

logger.info("order_created", {"order_id": 1})
```

## Optional: Context Binding

`bind_context()` and `clear_context()` are optional helpers.

The most common use case is request-scoped logging in a web service.

If one HTTP request goes through middleware, router, service, and database code,
you usually want all related log entries to carry the same `request_id`. That
way, when something goes wrong, you can search the logs for that single request
ID and see the whole chain together.

For example, you can search logs like this:

```bash
grep "req-123" logs/*.log
```

Without context binding, you would need to repeat the same `request_id` in every
log call:

```python
logger.info("request_started", {"request_id": "req-123"})
logger.info("chat_loaded", {"request_id": "req-123", "chat_id": 8})
logger.error("chat_failed", {"request_id": "req-123"}, exc=exc)
```

With context binding, you set it once at the request boundary and later log
calls include it automatically:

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
            response.headers["X-Request-Id"] = request_id
            return response
        finally:
            logger.clear_context()
```

Then your route handlers and service code can log normally:

```python
import davlog as logger


def create_chat() -> None:
    logger.info("chat_started", {"chat_id": 8})
    logger.info("chat_saved", {"message_count": 3})
```

Those log entries will automatically include the same `request_id` in their
`context`, which makes it much easier to trace one request across the full call
chain.

If you do not need shared context, you can ignore these APIs and just use
`logger.info(...)`, `logger.warning(...)`, and `logger.error(...)` directly.
