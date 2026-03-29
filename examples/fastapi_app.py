from contextlib import asynccontextmanager

import davlog as logger
from fastapi import APIRouter, FastAPI


@asynccontextmanager
async def lifespan(_app: FastAPI):
    logger.configure(log_dir="logs", level="info")
    yield


app = FastAPI(lifespan=lifespan)
router = APIRouter()


@router.post("/chat")
async def create_chat() -> dict[str, bool]:
    logger.info("chat_created", {"ok": True})
    return {"ok": True}


app.include_router(router)
