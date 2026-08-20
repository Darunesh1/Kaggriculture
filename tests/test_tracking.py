"""The ledger's job is to be right about which submissions are live and how they
are actually doing. Exercised against saved Kaggle JSON so it runs without
credentials."""

import csv
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURES = os.path.join(ROOT, "tests", "fixtures", "kaggle")


def sync(tmp_path, extra=()):
    """Run the sync against fixtures with tracking/ redirected into tmp_path."""
    env = {**os.environ, "KAGGLE_TEAM": "us"}
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", "sync_tracking.py"),
         "--fixtures", FIXTURES, "--tracking-dir", str(tmp_path), *extra],
        cwd=ROOT, text=True, capture_output=True, env=env,
    )
    return proc


def read(tmp_path, name):
    with open(os.path.join(str(tmp_path), name), newline="") as f:
        return list(csv.DictReader(f))


def test_only_newest_two_submissions_are_active(tmp_path):
    assert sync(tmp_path).returncode == 0
    rows = read(tmp_path, "submissions.csv")
    active = {r["kaggle_sub_id"]: r["active"] for r in rows}
    assert active == {"1001": "false", "1002": "true", "1003": "true"}


def test_tag_is_extracted_from_the_submission_description(tmp_path):
    sync(tmp_path)
    rows = {r["kaggle_sub_id"]: r for r in read(tmp_path, "submissions.csv")}
    assert rows["1001"]["tag"] == "sub/2026-08-21-a"


def test_episode_outcomes_are_counted_from_our_seat(tmp_path):
    sync(tmp_path)
    rows = {r["kaggle_sub_id"]: r for r in read(tmp_path, "submissions.csv")}
    assert (rows["1001"]["wins"], rows["1001"]["losses"], rows["1001"]["ties"]) == ("1", "1", "1")
    outcomes = {r["episode_id"]: r["outcome"] for r in read(tmp_path, "episodes.csv")}
    assert outcomes == {"9001": "win", "9002": "loss", "9003": "tie", "9101": "win"}


def test_errored_submission_can_fail_the_sync(tmp_path):
    proc = sync(tmp_path, extra=["--fail-on-error"])
    assert proc.returncode == 2
    assert "ERROR  1003" in proc.stderr
