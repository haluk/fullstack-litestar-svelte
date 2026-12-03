"""Upgrade path: a project generated from a 1.x release updates to the current template."""

import shutil
import subprocess
from pathlib import Path

from tests.conftest import DEFAULT_ANSWERS, TEMPLATE_ROOT, run_checked


def test_update_from_v1_1_0(tmp_path_factory):
    copier, git = shutil.which("copier"), shutil.which("git")
    assert copier and git, "copier and git must be installed"
    dst = Path(tmp_path_factory.mktemp("update", numbered=True))
    project = dst / "project"
    data = [arg for k, v in DEFAULT_ANSWERS.items() for arg in ("--data", f"{k}={v}")]
    run_checked(
        [
            copier,
            "copy",
            "--vcs-ref",
            "v1.1.0",
            "--defaults",
            "--trust",
            *data,
            str(TEMPLATE_ROOT),
            str(project),
        ],
        dst,
    )
    for cmd in (
        ["init", "-q"],
        ["config", "user.name", "Test"],
        ["config", "user.email", "test@example.com"],
        ["config", "commit.gpgsign", "false"],
        ["add", "-A"],
        ["commit", "-q", "-m", "chore: initial render from v1.1.0"],
    ):
        run_checked([git, *cmd], project)

    result = subprocess.run(
        [copier, "update", "--defaults", "--vcs-ref", "HEAD", "--trust"],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"{result.stdout}\n{result.stderr}"
    assert not list(project.rglob("*.rej"))
    conflicted = subprocess.run(
        [git, "grep", "-l", "^<<<<<<< ", "--", "."],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    assert conflicted.stdout == "", f"merge conflicts in: {conflicted.stdout}"
    assert (project / "backend/uv.lock").is_file()
    assert (project / "frontend/bun.lock").is_file()
    answers = (project / ".copier-answers.yml").read_text()
    for key in ("include_examples", "opentelemetry", "i18n"):
        assert key in answers, key
