"""The typed API client: shipped schema.d.ts must match what the backend generates."""

import subprocess

import pytest

from tests.conftest import MINIMAL, run_checked


@pytest.mark.parametrize("answers", [{}, MINIMAL], ids=["examples", "minimal"])
def test_shipped_schema_matches_generated(render, tmp_path, answers):
    project = render(tmp_path, **answers)
    run_checked(["uv", "sync", "--locked"], project / "backend")
    run_checked(["bun", "install", "--frozen-lockfile"], project / "frontend")
    run_checked(["git", "init", "-q"], project)
    run_checked(["git", "add", "-A"], project)
    run_checked(
        [
            "git",
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.com",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-q",
            "-m",
            "render",
        ],
        project,
    )
    run_checked(["./scripts/gen-api.sh"], project)
    diff = subprocess.run(
        ["git", "-C", str(project), "diff", "--exit-code", "frontend/src/lib/api/schema.d.ts"],
        check=False,
        capture_output=True,
        text=True,
    )
    assert diff.returncode == 0, diff.stdout
    assert not (project / "backend/openapi.json").exists()


def test_ci_has_api_types_drift_job(render, tmp_path):
    ci = (render(tmp_path) / ".github/workflows/ci.yml").read_text()
    assert "  api-types:" in ci
    job = ci.split("  api-types:")[1]
    assert "./scripts/gen-api.sh" in job
    assert "git diff --exit-code frontend/src/lib/api/schema.d.ts" in job
    assert job.index("./scripts/gen-api.sh") < job.index("git diff --exit-code")
