"""In-process fallback scheduler for the nightly data refresh.

The primary trigger is an external cron (Supabase pg_cron + pg_net, or any
HTTP cron service) calling POST /api/refresh. This thread is the safety
net: once an hour it asks DashboardServices to start a refresh, and the
claim in Postgres (db.claim_scheduled_run) turns that into a no-op unless
the last run is older than REFRESH_MIN_INTERVAL_HOURS. So whichever trigger
fires first does the work and the other one skips — no double runs, even
across restarts or multiple instances.
"""
from __future__ import annotations

import logging
import os
import threading
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .services import DashboardServices

logger = logging.getLogger(__name__)

SCHEDULER_ENV = "REFRESH_SCHEDULER"
CHECK_MINUTES_ENV = "REFRESH_SCHEDULER_CHECK_MINUTES"
INITIAL_DELAY_SECONDS = 300  # let the app finish booting / health-checking first


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


def scheduler_enabled() -> bool:
    """On by default, except on Vercel: serverless instances are frozen
    between requests and recycled, so a long-lived thread there would
    neither fire reliably nor finish a multi-minute refresh. Set
    REFRESH_SCHEDULER=on explicitly to override."""
    value = os.environ.get(SCHEDULER_ENV, "").strip().lower()
    if value:
        return value not in {"0", "off", "false", "no"}
    return not os.environ.get("VERCEL")


class RefreshScheduler:
    def __init__(
        self,
        services: "DashboardServices",
        *,
        check_interval_seconds: float | None = None,
        initial_delay_seconds: float = INITIAL_DELAY_SECONDS,
    ) -> None:
        self._services = services
        self._check_interval = (
            check_interval_seconds
            if check_interval_seconds is not None
            else max(60.0, _env_float(CHECK_MINUTES_ENV, 60.0) * 60)
        )
        self._initial_delay = initial_delay_seconds
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._loop, name="refresh-scheduler", daemon=True)
        self._thread.start()
        logger.info("Refresh scheduler started (checking every %.0fs)", self._check_interval)

    def stop(self, timeout: float = 5.0) -> None:
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)
            self._thread = None

    def tick(self) -> str | None:
        """One scheduling check. Runs the refresh inline (we're already on
        our own thread) and returns the job id if one was started."""
        try:
            outcome = self._services.start_refresh_job(force=False, trigger="in-app scheduler")
        except Exception:
            logger.exception("Refresh scheduler could not claim a run")
            return None
        job_id = outcome.get("job_id")
        if outcome.get("status") != "started" or not job_id:
            return None
        logger.info("Refresh scheduler starting nightly refresh (job %s)", job_id)
        self._services.run_refresh_job(job_id)
        return job_id

    def _loop(self) -> None:
        if self._stop.wait(self._initial_delay):
            return
        while not self._stop.is_set():
            self.tick()
            if self._stop.wait(self._check_interval):
                return
