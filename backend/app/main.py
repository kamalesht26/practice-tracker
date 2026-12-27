import asyncio
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import SessionLocal
from app.routers import admin, auth, tasks, tree
from app.services.notifications import run_reminder_cycle

logger = logging.getLogger(__name__)


async def _reminder_loop():
    while True:
        try:
            with SessionLocal() as db:
                run_reminder_cycle(db)
        except Exception as exc:
            logger.warning("Reminder cycle error: %s", exc)
        await asyncio.sleep(max(60, settings.reminder_poll_seconds))


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(_reminder_loop())
    try:
        yield
    finally:
        task.cancel()


app = FastAPI(title="Practice Tracker API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(tree.router)
app.include_router(tasks.router)
app.include_router(admin.router)


@app.get("/health")
def health():
    return {"status": "ok"}
