from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

_scheduler: AsyncIOScheduler | None = None


def get_scheduler() -> AsyncIOScheduler:
    global _scheduler
    if _scheduler is None:
        _scheduler = AsyncIOScheduler()
    return _scheduler


async def start_scheduler() -> None:
    from app.services.fetcher_service import fetch_all_active_sources
    from app.services.ai_service import process_pending_summaries

    scheduler = get_scheduler()

    scheduler.add_job(
        fetch_all_active_sources,
        trigger=IntervalTrigger(minutes=5),
        id="fetch_all_sources",
        name="Fetch all active sources",
        replace_existing=True,
        misfire_grace_time=60,
    )

    scheduler.add_job(
        process_pending_summaries,
        trigger=IntervalTrigger(minutes=10),
        id="ai_summaries",
        name="Generate AI summaries",
        replace_existing=True,
        misfire_grace_time=120,
    )

    scheduler.start()
    logger.info("Scheduler started (fetch every 5min, AI summaries every 10min)")


async def stop_scheduler() -> None:
    scheduler = get_scheduler()
    if scheduler.running:
        scheduler.shutdown(wait=False)
        logger.info("Scheduler stopped")
