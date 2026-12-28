"""Starts the API: creates the tables and plugs in the routers."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registers the tables)
from app.db.base import Base
from app.db.session import engine
from app.routers import applications, auth, dashboard, matches, resumes


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Creates missing tables only. It never changes or drops existing ones.
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="HireTrack AI", lifespan=lifespan)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(applications.router, prefix="/api/v1")
app.include_router(resumes.router, prefix="/api/v1")
app.include_router(matches.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")


@app.get("/api/v1/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
