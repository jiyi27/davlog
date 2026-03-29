import uuid
from contextlib import asynccontextmanager

import davlog as logger
from fastapi import APIRouter, FastAPI, Request
from starlette.middleware.base import BaseHTTPMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Configure once at startup so all later imports can log directly.
    logger.configure(log_dir="logs", level="info")
    yield


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Reuse an incoming request ID when available so logs can be correlated
        # across upstream services. Generate one only when the request has no ID yet.
        request_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex

        # Bind the request ID at the request boundary so every log written during
        # this request can be found later with one grep/search.
        logger.bind_context(request_id=request_id)

        try:
            response = await call_next(request)
            response.headers["X-Request-Id"] = request_id
            return response
        finally:
            # Clear the context at the end of the request so the next request
            # cannot accidentally inherit the previous request's ID.
            logger.clear_context()


app = FastAPI(lifespan=lifespan)
app.add_middleware(RequestContextMiddleware)

router = APIRouter()


def save_chat(chat_id: int) -> None:
    # Downstream code does not need to know about request ID plumbing.
    logger.info("chat_saved", {"chat_id": chat_id})


@router.post("/chat/{chat_id}")
async def create_chat(chat_id: int) -> dict[str, bool]:
    # These logs and the logs inside save_chat() will all share the same request ID.
    logger.info("chat_started", {"chat_id": chat_id})
    save_chat(chat_id)
    logger.info("chat_finished", {"chat_id": chat_id})
    return {"ok": True}


app.include_router(router)
