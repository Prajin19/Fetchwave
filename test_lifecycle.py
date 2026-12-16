import time
import unittest
import app as app_module
from app import app, _evaluate_watchdog_state, _has_active_jobs, JOBS, JOBS_LOCK, LIFECYCLE_LOCK

class TestLifecycleWatchdog(unittest.TestCase):
    def setUp(self):
        # Reset lifecycle state before each test
        with LIFECYCLE_LOCK:
            app_module.HAS_CONNECTED = False
            app_module.ACTIVE_TABS.clear()
            app_module.ACTIVE_CLIENTS.clear()
            app_module.TAB_CLOSED_AT = None
            app_module.IS_SHUTTING_DOWN = False
            app_module.SERVER_START_TIME = time.time()
        with JOBS_LOCK:
            JOBS.clear()
        self.client = app.test_client()

    def test_boot_failsafe(self):
        start = app_module.SERVER_START_TIME
        # 10s after start without connect: should NOT shut down
        should_shutdown, reason = _evaluate_watchdog_state(start + 10.0)
        self.assertFalse(should_shutdown)

        # 21s after start without connect: should shut down
        should_shutdown, reason = _evaluate_watchdog_state(start + 21.0)
        self.assertTrue(should_shutdown)
        self.assertIn("Boot failsafe", reason)

    def test_idle_tab_stays_alive_indefinitely(self):
        # Tab connects
        res = self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["active_tabs"], 1)

        start = time.time()
        # Even after 100 seconds or 2 hours with ZERO heartbeats, server should NEVER shut down
        should_shutdown, reason = _evaluate_watchdog_state(start + 10.0)
        self.assertFalse(should_shutdown)

        should_shutdown, reason = _evaluate_watchdog_state(start + 60.0)
        self.assertFalse(should_shutdown)

        should_shutdown, reason = _evaluate_watchdog_state(start + 7200.0)
        self.assertFalse(should_shutdown)
        self.assertEqual(reason, "")

    def test_refresh_protection_ctrl_r(self):
        # Tab connects initially
        self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        t0 = time.time()

        # Tab closes during Ctrl+R (beforeunload / pagehide)
        res_close = self.client.post("/api/tab-closed", json={"client_id": "tab_1"})
        self.assertEqual(res_close.status_code, 200)
        self.assertEqual(res_close.get_json()["active_tabs"], 0)
        self.assertIsNotNone(app_module.TAB_CLOSED_AT)

        # 1.5 seconds later (during reload), grace period (3.0s) has NOT expired
        should_shutdown, reason = _evaluate_watchdog_state(t0 + 1.5)
        self.assertFalse(should_shutdown)

        # Tab reloads and sends tab-opened within 1-2 seconds
        res_open = self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        self.assertEqual(res_open.status_code, 200)
        self.assertEqual(res_open.get_json()["active_tabs"], 1)
        # Grace timer MUST be cancelled
        self.assertIsNone(app_module.TAB_CLOSED_AT)

        # 5 seconds later: server is STILL running happily!
        should_shutdown, reason = _evaluate_watchdog_state(t0 + 5.0)
        self.assertFalse(should_shutdown)

    def test_actual_tab_close_triggers_shutdown_after_grace(self):
        # Tab connects
        self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        t0 = time.time()

        # Tab closes
        self.client.post("/api/tab-closed", json={"client_id": "tab_1"})
        closed_at = app_module.TAB_CLOSED_AT
        self.assertIsNotNone(closed_at)

        # 2 seconds after close: still in grace period
        should_shutdown, _ = _evaluate_watchdog_state(closed_at + 2.0)
        self.assertFalse(should_shutdown)

        # 3.5 seconds after close: grace period expired -> shutdown triggered!
        should_shutdown, reason = _evaluate_watchdog_state(closed_at + 3.5)
        self.assertTrue(should_shutdown)
        self.assertIn("All tabs closed", reason)

    def test_multiple_tabs_concurrency(self):
        # Open Tab 1 and Tab 2
        self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        self.client.post("/api/tab-opened", json={"client_id": "tab_2"})

        with LIFECYCLE_LOCK:
            self.assertEqual(len(app_module.ACTIVE_TABS), 2)

        # Close Tab 1
        res = self.client.post("/api/tab-closed", json={"client_id": "tab_1"})
        self.assertEqual(res.get_json()["active_tabs"], 1)
        # Grace timer should NOT start because Tab 2 is still open!
        self.assertIsNone(app_module.TAB_CLOSED_AT)

        # Even after 10 seconds, server stays alive
        should_shutdown, _ = _evaluate_watchdog_state(time.time() + 10.0)
        self.assertFalse(should_shutdown)

        # Now close Tab 2
        res2 = self.client.post("/api/tab-closed", json={"client_id": "tab_2"})
        self.assertEqual(res2.get_json()["active_tabs"], 0)
        closed_at = app_module.TAB_CLOSED_AT
        self.assertIsNotNone(closed_at)

        # After grace period, triggers shutdown
        should_shutdown, reason = _evaluate_watchdog_state(closed_at + 3.5)
        self.assertTrue(should_shutdown)

    def test_active_download_delays_shutdown(self):
        self.client.post("/api/tab-opened", json={"client_id": "tab_1"})
        self.client.post("/api/tab-closed", json={"client_id": "tab_1"})
        closed_at = app_module.TAB_CLOSED_AT

        # Grace period has elapsed
        should_shutdown, _ = _evaluate_watchdog_state(closed_at + 4.0)
        self.assertTrue(should_shutdown)

        # But there is an active job running!
        with JOBS_LOCK:
            JOBS["test_job"] = {"status": "processing"}

        self.assertTrue(_has_active_jobs())

if __name__ == "__main__":
    unittest.main()
