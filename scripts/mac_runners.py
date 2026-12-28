#!/usr/bin/env python3
"""Get by with GitHub's few free Macs (from raptaboard's script of the same name).

GitHub often has no Mac free. A job then waits about 15 minutes, GitHub
gives up ("The job was not acquired by Runner of type hosted"), and the
whole run counts as failed though nothing was tested. That wait is
GitHub's own: no setting makes it longer (`timeout-minutes` only counts
from when a job has a computer). Two commands help:

    mac_runners.py retry RUN_ID ATTEMPT
        Run a finished run's failed jobs again, if all that went wrong is
        that they never got a computer. A real failure is left alone.
        Used by .github/workflows/retry-mac.yml.

    mac_runners.py will-retry RUN_ID
        Succeeds if a CI run that didn't pass is one `retry` starts again
        (or already has), so its result isn't final. release.yml keeps
        waiting for CI then.

Both ask GitHub through the `gh` program, which needs GH_TOKEN.

Written by Claude.
"""

import json
import os
import subprocess
import sys
from urllib.parse import quote

# With about 15 minutes a try, up to two and a half hours of waiting.
MAX_ATTEMPTS = 10
NO_RUNNER = "was not acquired by Runner"


def gh(path):
    """What GitHub's API answers for `path`; an error if it says no."""
    done = subprocess.run(["gh", "api", path], check=True, capture_output=True, text=True)
    return json.loads(done.stdout)


def retry_reason(run, attempt, newest_commit, jobs, messages):
    """Whether to run a run's failed jobs again, and why (or why not).

    `run` and `jobs` are as GitHub's API gives them. `newest_commit` is the
    commit its branch or tag is at now, None if that's gone. `messages(id)`
    gives GitHub's messages on one job.
    """
    if run["status"] != "completed" or run["run_attempt"] != attempt:
        return False, "it has been started again already"
    if attempt >= MAX_ATTEMPTS:
        return False, f"it has had {attempt} tries"
    # Starting an old commit's run again would cancel the newer one's.
    if newest_commit != run["head_sha"]:
        return False, "its branch has a newer commit, or is gone"
    failed = [j for j in jobs if j["conclusion"] not in ("success", "skipped", "neutral")]
    if not failed:
        return False, "no job failed"
    for job in failed:
        # A job someone cancelled while it waited has no steps either; only
        # GitHub's message tells the two apart.
        if job["steps"] or not any(NO_RUNNER in m for m in messages(job["id"])):
            return False, f"{job['name']} failed or was cancelled, not just left waiting"
    return True, "no computer was free for " + ", ".join(j["name"] for j in failed)


def ask(repo, run_id, attempt=None):
    """The run, its try (the newest unless given), and retry_reason's answer."""
    run = gh(f"repos/{repo}/actions/runs/{run_id}")
    attempt = attempt or run["run_attempt"]
    jobs = gh(f"repos/{repo}/actions/runs/{run_id}/attempts/{attempt}/jobs?per_page=100")["jobs"]
    try:
        # A fork's pull request has its branch in the fork.
        home = run["head_repository"]["full_name"]
        newest = gh(f"repos/{home}/commits/{quote(run['head_branch'], safe='')}")["sha"]
    except (subprocess.CalledProcessError, TypeError):
        newest = None

    def messages(job_id):
        return [a["message"] or "" for a in gh(f"repos/{repo}/check-runs/{job_id}/annotations")]

    return run, attempt, *retry_reason(run, attempt, newest, jobs, messages)


def retry(repo, run_id, attempt):
    run, attempt, again, why = ask(repo, run_id, attempt)
    print(f"{run['name']} on {run['head_branch']}, try {attempt}: ", end="")
    print(("running it again: " if again else "leaving it: ") + why, flush=True)
    if again:
        subprocess.run(["gh", "run", "rerun", str(run_id), "--failed", "--repo", repo], check=True)


def will_retry(repo, run_id):
    run, attempt, again, why = ask(repo, run_id)
    # Not finished: started again since the caller looked.
    again = again or run["status"] != "completed"
    print(f"Try {attempt} {'gets' if again else 'does not get'} another: {why}")
    return again


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["retry", run_id, attempt]:
            retry(os.environ["GITHUB_REPOSITORY"], int(run_id), int(attempt))
        case ["will-retry", run_id]:
            sys.exit(0 if will_retry(os.environ["GITHUB_REPOSITORY"], int(run_id)) else 1)
        case _:
            sys.exit(__doc__)
