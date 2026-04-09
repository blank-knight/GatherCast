from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.core.config import settings
from app.core.redis import close_redis, init_redis
from app.core.scheduler import start_scheduler, stop_scheduler
from app.routers import ai, feed, platforms, posts, preferences, publish, search, sources


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting GatherCast API...")
    await init_redis()
    logger.info("Redis connected.")
    await start_scheduler()
    yield
    logger.info("Shutting down GatherCast API...")
    await stop_scheduler()
    await close_redis()


app = FastAPI(
    title="GatherCast API",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(sources.router)
app.include_router(feed.router)
app.include_router(search.router)
app.include_router(posts.router)
app.include_router(ai.router)
app.include_router(platforms.router)
app.include_router(publish.router)
app.include_router(preferences.router)


@app.get("/health")
async def health():
    return {"status": "ok", "environment": settings.environment}
