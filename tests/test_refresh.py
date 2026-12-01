import os
import unittest
from unittest import mock

from fastapi.testclient import TestClient

from soccer_ratings.dashboard import create_dashboard_app
from soccer_ratings.scheduler import RefreshScheduler, scheduler_enabled
from soccer_ratings.services import DashboardServices

_SUMMARY = {
    "rankings": {"countries_imported": 3},
    "history": {"countries_processed": 1, "failure_count": 0, "failures": [], "countries": [{"big": "x"}]},
}


def _client() -> TestClient:
    return TestClient(create_dashboard_app())


@mock.patch.dict(os.environ, {"ADMIN_TOKEN": "secret"})
class RefreshEndpointTests(unittest.TestCase):
    def test_requires_admin(self) -> None:
        self.assertEqual(_client().post("/api/refresh").status_code, 401)
        self.assertEqual(_client().get("/api/refresh/status").status_code, 401)

    def test_get_not_allowed(self) -> None:
        self.assertEqual(_client().get("/api/refresh", headers={"X-Admin-Token": "secret"}).status_code, 405)

    @mock.patch("soccer_ratings.services.get_scheduled_run", return_value={"status": "success"})
    @mock.patch("soccer_ratings.services.finish_scheduled_run")
    @mock.patch("soccer_ratings.services.run_nightly_refresh", return_value=_SUMMARY)
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=True)
    def test_started_runs_refresh_and_records_success(self, claim, run, finish, _get) -> None:
        response = _client().post("/api/refresh", headers={"X-Admin-Token": "secret"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(response.json()["status"], "started")
        self.assertEqual(claim.call_args.kwargs["min_interval_seconds"], 20 * 3600)
        run.assert_called_once()
        finish.assert_called_once()
        self.assertEqual(finish.call_args.kwargs["status"], "success")
        self.assertNotIn("countries", finish.call_args.kwargs["result"]["history"])

    @mock.patch("soccer_ratings.services.finish_scheduled_run")
    @mock.patch("soccer_ratings.services.run_nightly_refresh", return_value=_SUMMARY)
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=True)
    def test_force_ignores_min_interval(self, claim, _run, _finish) -> None:
        response = _client().post("/api/refresh?force=1", headers={"X-Admin-Token": "secret"})
        self.assertEqual(response.status_code, 202)
        self.assertEqual(claim.call_args.kwargs["min_interval_seconds"], 0)

    @mock.patch("soccer_ratings.services.get_scheduled_run", return_value={"status": "success"})
    @mock.patch("soccer_ratings.services.run_nightly_refresh")
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=False)
    def test_skipped_when_recent(self, _claim, run, _get) -> None:
        response = _client().post("/api/refresh", headers={"X-Admin-Token": "secret"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "skipped")
        run.assert_not_called()

    @mock.patch("soccer_ratings.services.get_scheduled_run", return_value={"status": "running"})
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=False)
    def test_already_running(self, _claim, _get) -> None:
        response = _client().post("/api/refresh?force=1", headers={"X-Admin-Token": "secret"})
        self.assertEqual(response.json()["status"], "already_running")

    @mock.patch("soccer_ratings.services.claim_scheduled_run", side_effect=RuntimeError("DATABASE_URL is not set"))
    def test_db_unavailable_returns_503(self, _claim) -> None:
        response = _client().post("/api/refresh", headers={"X-Admin-Token": "secret"})
        self.assertEqual(response.status_code, 503)


class RefreshJobOutcomeTests(unittest.TestCase):
    @mock.patch("soccer_ratings.services.finish_scheduled_run")
    @mock.patch("soccer_ratings.services.run_nightly_refresh")
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=True)
    def test_partial_failures_recorded(self, _claim, run, finish) -> None:
        run.return_value = {"rankings": {}, "history": {"failure_count": 2, "failures": [{}, {}]}}
        svc = DashboardServices()
        job_id = svc.start_refresh_job(force=False, trigger="test")["job_id"]
        svc.run_refresh_job(job_id)
        self.assertEqual(finish.call_args.kwargs["status"], "partial")
        self.assertEqual(svc.get_job(job_id)["status"], "done")

    @mock.patch("soccer_ratings.services.finish_scheduled_run")
    @mock.patch("soccer_ratings.services.run_nightly_refresh", side_effect=RuntimeError("boom"))
    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=True)
    def test_exception_recorded_as_error(self, _claim, _run, finish) -> None:
        svc = DashboardServices()
        job_id = svc.start_refresh_job(force=False, trigger="test")["job_id"]
        svc.run_refresh_job(job_id)
        self.assertEqual(finish.call_args.kwargs["status"], "error")
        self.assertEqual(finish.call_args.kwargs["error"], "boom")
        self.assertEqual(svc.get_job(job_id)["status"], "error")

    @mock.patch("soccer_ratings.services.claim_scheduled_run", return_value=True)
    def test_running_job_reused_without_new_claim(self, claim) -> None:
        svc = DashboardServices()
        first = svc.start_refresh_job(force=False, trigger="test")
        second = svc.start_refresh_job(force=True, trigger="test")
        self.assertEqual(second, {"status": "already_running", "job_id": first["job_id"]})
        self.assertEqual(claim.call_count, 1)


class SchedulerTests(unittest.TestCase):
    def test_tick_runs_job_when_claimed(self) -> None:
        svc = mock.Mock()
        svc.start_refresh_job.return_value = {"status": "started", "job_id": "abc"}
        self.assertEqual(RefreshScheduler(svc).tick(), "abc")
        svc.start_refresh_job.assert_called_once_with(force=False, trigger="in-app scheduler")
        svc.run_refresh_job.assert_called_once_with("abc")

    def test_tick_skips_when_not_claimed(self) -> None:
        svc = mock.Mock()
        svc.start_refresh_job.return_value = {"status": "skipped", "job_id": None}
        self.assertIsNone(RefreshScheduler(svc).tick())
        svc.run_refresh_job.assert_not_called()

    def test_tick_survives_db_errors(self) -> None:
        svc = mock.Mock()
        svc.start_refresh_job.side_effect = RuntimeError("db down")
        self.assertIsNone(RefreshScheduler(svc).tick())

    def test_thread_starts_and_stops_promptly(self) -> None:
        svc = mock.Mock()
        svc.start_refresh_job.return_value = {"status": "skipped", "job_id": None}
        scheduler = RefreshScheduler(svc, check_interval_seconds=3600, initial_delay_seconds=0)
        scheduler.start()
        scheduler.stop(timeout=2)
        self.assertIsNone(scheduler._thread)

    def test_enabled_flag(self) -> None:
        with mock.patch.dict(os.environ, {"REFRESH_SCHEDULER": "off"}):
            self.assertFalse(scheduler_enabled())
        with mock.patch.dict(os.environ, {"REFRESH_SCHEDULER": "", "VERCEL": ""}):
            self.assertTrue(scheduler_enabled())
        with mock.patch.dict(os.environ, {"REFRESH_SCHEDULER": "", "VERCEL": "1"}):
            self.assertFalse(scheduler_enabled())
        with mock.patch.dict(os.environ, {"REFRESH_SCHEDULER": "on", "VERCEL": "1"}):
            self.assertTrue(scheduler_enabled())


@unittest.skipUnless(os.environ.get("TEST_DATABASE_URL"), "set TEST_DATABASE_URL to run against Postgres")
class ScheduledRunClaimPostgresTests(unittest.TestCase):
    """Exercises the claim SQL against a real Postgres."""

    def setUp(self) -> None:
        from soccer_ratings import db

        self.db = db
        self.url = os.environ["TEST_DATABASE_URL"]
        with db.connect(self.url) as conn:
            conn.execute((db.SCHEMA_PATH).read_text(encoding="utf-8"))
            conn.execute("DELETE FROM scheduled_runs WHERE name = 'test_task'")
            conn.commit()

    def _claim(self, *, min_interval=3600, stale=7200) -> bool:
        return self.db.claim_scheduled_run(
            "test_task",
            min_interval_seconds=min_interval,
            stale_after_seconds=stale,
            trigger="test",
            database_url=self.url,
        )

    def _set_started(self, seconds_ago: int) -> None:
        with self.db.connect(self.url) as conn:
            conn.execute(
                "UPDATE scheduled_runs SET last_started_at = NOW() - make_interval(secs => %s) WHERE name = 'test_task'",
                (seconds_ago,),
            )
            conn.commit()

    def test_claim_lifecycle(self) -> None:
        self.assertTrue(self._claim())
        self.assertFalse(self._claim(min_interval=0), "must not overlap a running task even when forced")

        self.db.finish_scheduled_run("test_task", status="success", result={"n": 1}, database_url=self.url)
        record = self.db.get_scheduled_run("test_task", database_url=self.url)
        self.assertEqual(record["status"], "success")
        self.assertEqual(record["last_result"], {"n": 1})
        self.assertIsNotNone(record["last_success_at"])

        self.assertFalse(self._claim(), "too soon after the last run")
        self.assertTrue(self._claim(min_interval=0), "forced claim allowed once finished")

    def test_stale_running_claim_can_be_taken_over(self) -> None:
        self.assertTrue(self._claim())
        self._set_started(3 * 3600)
        self.assertTrue(self._claim(stale=7200))

    def test_error_does_not_update_last_success(self) -> None:
        self.assertTrue(self._claim())
        self.db.finish_scheduled_run("test_task", status="error", error="boom", database_url=self.url)
        record = self.db.get_scheduled_run("test_task", database_url=self.url)
        self.assertEqual(record["last_error"], "boom")
        self.assertIsNone(record["last_success_at"])

    def test_concurrent_claims_only_one_wins(self) -> None:
        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda _: self._claim(), range(8)))
        self.assertEqual(results.count(True), 1)


if __name__ == "__main__":
    unittest.main()
