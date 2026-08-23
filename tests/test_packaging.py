"""Packaging is the step that silently breaks submissions: the agent imports
fine from the repo root and then cannot find its own package on Kaggle."""

import os
import subprocess
import sys
import tarfile
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(tmpdir):
    out = os.path.join(tmpdir, "submission.tar.gz")
    proc = subprocess.run(
        [sys.executable, os.path.join(ROOT, "tools", "package.py"),
         "--out", out, "--allow-dirty", "--no-verify"],
        cwd=ROOT, text=True, capture_output=True,
    )
    assert proc.returncode == 0, proc.stderr
    return out


def test_tarball_has_main_at_root_and_no_junk():
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(build(tmp)) as tar:
            names = tar.getnames()
    assert "main.py" in names
    assert any(n.startswith("agent/") for n in names)
    assert not any("__pycache__" in n for n in names)
    # Tooling and tracking data have no business in a submission.
    assert not any(n.startswith(("tools/", "tests/", "tracking/", "baselines/")) for n in names)


def test_packaged_agent_plays_without_the_repo_on_syspath():
    with tempfile.TemporaryDirectory() as tmp:
        tar_path = build(tmp)
        unpacked = os.path.join(tmp, "unpacked")
        os.makedirs(unpacked)
        with tarfile.open(tar_path) as tar:
            tar.extractall(unpacked)
        proc = subprocess.run(
            [sys.executable, "-c",
             "from kaggle_environments import make;"
             "env=make('kaggriculture',configuration={'episodeSteps':48},debug=True);"
             "env.run(['main.py','pass']);"
             "print([s['status'] for s in env.steps[-1]])"],
            cwd=unpacked, text=True, capture_output=True,
            env={**os.environ, "PYTHONPATH": ""},
        )
        assert proc.returncode == 0, proc.stderr
        assert "['DONE', 'DONE']" in proc.stdout
        assert "[build] sha=" in proc.stdout


def test_build_stamp_is_not_left_behind():
    with tempfile.TemporaryDirectory() as tmp:
        build(tmp)
    assert not os.path.exists(os.path.join(ROOT, "agent", "_build_info.py"))
