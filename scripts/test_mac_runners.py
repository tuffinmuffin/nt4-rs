"""Tests for mac_runners.py: python3 -m unittest discover -s scripts -p 'test_*.py'

Tests written by Claude.
"""

import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mac_runners as mr  # noqa: E402

NO_MAC = "The job was not acquired by Runner of type hosted even after multiple attempts"


def job(name, conclusion, steps=0, job_id=1):
    return {"id": job_id, "name": name, "conclusion": conclusion, "steps": [{}] * steps}


LINUX = job("test (ubuntu-latest)", "success", 9)
MAC = job("test (macos-latest)", "cancelled", job_id=7)


class Retry(unittest.TestCase):
    def ask(self, jobs, attempt=1, newest="abc", messages=(NO_MAC,), **run):
        run = {"status": "completed", "run_attempt": attempt, "head_sha": "abc", **run}
        return mr.retry_reason(run, attempt, newest, jobs, lambda _id: messages)

    def test_a_job_that_got_no_mac_runs_again(self):
        again, why = self.ask([LINUX, MAC, job("release", "skipped")])
        self.assertTrue(again)
        self.assertIn("test (macos-latest)", why)

    def test_a_real_failure_is_left_alone(self):
        self.assertFalse(self.ask([job("test (macos-latest)", "failure", 9)])[0])
        # Also beside a Mac job that got no Mac.
        self.assertFalse(self.ask([MAC, job("lint", "failure", 5)])[0])

    def test_a_job_cancelled_while_waiting_is_left_alone(self):
        self.assertFalse(self.ask([MAC], messages=())[0])

    def test_nothing_failed(self):
        self.assertFalse(self.ask([LINUX])[0])

    def test_it_stops_after_the_last_try(self):
        self.assertTrue(self.ask([MAC], attempt=mr.MAX_ATTEMPTS - 1)[0])
        self.assertFalse(self.ask([MAC], attempt=mr.MAX_ATTEMPTS)[0])

    def test_an_old_commit_or_a_deleted_branch_is_left_alone(self):
        self.assertFalse(self.ask([MAC], newest="def")[0])
        self.assertFalse(self.ask([MAC], newest=None)[0])

    def test_a_run_started_again_by_hand_is_left_alone(self):
        self.assertFalse(self.ask([MAC], status="in_progress")[0])
        self.assertFalse(self.ask([MAC], run_attempt=2)[0])


class WillRetry(unittest.TestCase):
    def ask(self, jobs, messages=(NO_MAC,), **run):
        run = {
            "status": "completed",
            "run_attempt": 2,
            "head_sha": "abc",
            "head_branch": "main",
            "head_repository": {"full_name": "o/r"},
            **run,
        }

        def gh(path):
            if path.endswith("/annotations"):
                return [{"message": m} for m in messages]
            if "/commits/" in path:
                return {"sha": "abc"}
            return {"jobs": jobs} if "/attempts/2/" in path else run

        with mock.patch.object(mr, "gh", gh), mock.patch("builtins.print"):
            return mr.will_retry("o/r", 5)

    def test_no_mac(self):
        self.assertTrue(self.ask([LINUX, MAC]))

    def test_started_again_already(self):
        self.assertTrue(self.ask([LINUX, MAC], status="in_progress"))

    def test_a_real_failure(self):
        self.assertFalse(self.ask([job("lint", "failure", 5)]))

    def test_out_of_tries(self):
        with mock.patch.object(mr, "MAX_ATTEMPTS", 2):
            self.assertFalse(self.ask([MAC]))


if __name__ == "__main__":
    unittest.main()
