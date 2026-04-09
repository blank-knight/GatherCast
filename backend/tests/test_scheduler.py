"""Tests for APScheduler integration."""
from unittest.mock import AsyncMock, patch

import pytest


@pytest.fixture(scope="session")
def anyio_backend():
    return "asyncio"


async def test_scheduler_starts_and_stops():
    """Scheduler starts, has expected jobs, then stops cleanly."""
    from app.core.scheduler import get_scheduler, start_scheduler, stop_scheduler

    # Reset singleton for test isolation
    import app.core.scheduler as sched_module
    sched_module._scheduler = None

    with patch("app.services.fetcher_service.fetch_all_active_sources", new_callable=AsyncMock), \
         patch("app.services.ai_service.process_pending_summaries", new_callable=AsyncMock):
        await start_scheduler()
        scheduler = get_scheduler()

        assert scheduler.running
        job_ids = {job.id for job in scheduler.get_jobs()}
        assert "fetch_all_sources" in job_ids
        assert "ai_summaries" in job_ids

        await stop_scheduler()
        # shutdown() may be async in AsyncIOScheduler; just verify no exception raised

    # Clean up for other tests
    sched_module._scheduler = None


async def test_scheduler_job_intervals():
    """fetch job runs every 5 min, AI job every 10 min."""
    import app.core.scheduler as sched_module
    sched_module._scheduler = None

    with patch("app.services.fetcher_service.fetch_all_active_sources", new_callable=AsyncMock), \
         patch("app.services.ai_service.process_pending_summaries", new_callable=AsyncMock):
        await sched_module.start_scheduler()
        scheduler = sched_module.get_scheduler()

        fetch_job = scheduler.get_job("fetch_all_sources")
        ai_job = scheduler.get_job("ai_summaries")

        # Verify trigger intervals
        assert fetch_job.trigger.interval.total_seconds() == 5 * 60
        assert ai_job.trigger.interval.total_seconds() == 10 * 60

        await sched_module.stop_scheduler()

    sched_module._scheduler = None


async def test_lifespan_starts_and_stops_scheduler():
    """App lifespan calls start_scheduler on enter and stop_scheduler on exit."""
    from app.main import app, lifespan

    with patch("app.main.start_scheduler", new_callable=AsyncMock) as mock_start, \
         patch("app.main.stop_scheduler", new_callable=AsyncMock) as mock_stop, \
         patch("app.main.init_redis", new_callable=AsyncMock), \
         patch("app.main.close_redis", new_callable=AsyncMock):

        async with lifespan(app):
            assert mock_start.called

        assert mock_stop.called
