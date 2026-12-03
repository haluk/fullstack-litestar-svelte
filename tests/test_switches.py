"""Generation-time switches: what each Copier answer adds or removes."""

import json
import os
import shutil
import subprocess

import pytest

from tests.conftest import MINIMAL, run_checked

EXAMPLE_PATHS = [
    "backend/src/acme_app/domain/items",
    "backend/src/acme_app/domain/dashboard",
    "backend/migrations/versions/996da65e9ea7_initial.py",
    "frontend/src/routes/items",
    "frontend/src/routes/dashboard",
    "frontend/src/lib/components/ItemList.svelte",
    "frontend/src/lib/components/dashboard",
]


def test_examples_on_by_default(render, tmp_path):
    project = render(tmp_path)
    for rel in EXAMPLE_PATHS:
        assert (project / rel).exists(), rel


def test_examples_off_removes_feature(render, tmp_path):
    project = render(tmp_path, include_examples=False)
    for rel in EXAMPLE_PATHS:
        assert not (project / rel).exists(), rel
    assert (project / "backend/migrations/versions/.gitkeep").is_file()
    leftovers = subprocess.run(
        [
            "grep",
            "-rnE",
            "--exclude-dir=.git",
            "ItemController|DashboardController|/dashboard|/items|ItemList",
            str(project),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert leftovers.stdout == ""


def test_i18n_locales_asked_only_with_i18n(render, tmp_path):
    project = render(tmp_path)
    answers = (project / ".copier-answers.yml").read_text()
    assert "include_examples" in answers
    assert "i18n_locales" not in answers


@pytest.mark.parametrize("locales", ["", "EN", "en_US", "en,"])
def test_invalid_locales_rejected(render, tmp_path, locales):
    with pytest.raises(ValueError, match="comma-separated locale codes"):
        render(tmp_path, i18n=True, i18n_locales=locales)


@pytest.mark.parametrize("locales", ["en", "en,pt-BR", "fr,en"])
def test_valid_locales_accepted(render, tmp_path, locales):
    project = render(tmp_path, i18n=True, i18n_locales=locales)
    assert f"i18n_locales: {locales}" in (project / ".copier-answers.yml").read_text()


@pytest.mark.parametrize(
    "combo",
    [{}, MINIMAL, {"i18n": True}, {"include_examples": False, "i18n": True}],
    ids=["default", "minimal", "i18n", "i18n-no-examples"],
)
def test_gates(render, tmp_path, combo):
    project = render(tmp_path, **combo)
    backend, frontend = project / "backend", project / "frontend"
    uv, bun = shutil.which("uv"), shutil.which("bun")
    assert uv and bun, "uv and bun must be installed to run the gates"
    run_checked([uv, "sync"], backend)
    run_checked([uv, "run", "ruff", "check", "."], backend)
    run_checked([uv, "run", "ruff", "format", "--check", "."], backend)
    run_checked([uv, "run", "ty", "check"], backend)
    run_checked([uv, "run", "deptry", "src", "tests", "migrations"], backend)
    run_checked([uv, "run", "python", "-m", "pytest"], backend)
    run_checked([bun, "install"], frontend)
    for script in ("check", "lint", "test:unit", "build"):
        run_checked([bun, "run", script], frontend)


def test_otel_off_has_no_traces(render, tmp_path):
    project = render(tmp_path, opentelemetry=False)
    backend = project / "backend"
    assert not list(backend.rglob("telemetry.py"))
    assert not list(backend.rglob("test_telemetry.py"))
    for rel in ("pyproject.toml", "src/acme_app/config.py", "src/acme_app/app.py"):
        assert "opentelemetry" not in (backend / rel).read_text(), rel
    leftovers = subprocess.run(
        [
            "grep",
            "-rniE",
            "--exclude-dir=.git",
            "opentelemetry|telemetry|trace_id|otel",
            str(backend),
        ],
        check=False,
        capture_output=True,
        text=True,
    )
    assert leftovers.stdout == ""
    assert not (project / "frontend/src/instrumentation.server.ts").exists()
    assert not (project / "frontend/src/instrumentation.server.test.ts").exists()
    assert "tracing" not in (project / "frontend/vite.config.ts").read_text()
    for rel in (
        "frontend/package.json",
        ".env.example",
        ".env",
        "compose.yaml",
        "compose.prod.yaml",
        "README.md",
    ):
        text = (project / rel).read_text()
        assert "@opentelemetry" not in text, rel
        assert "OTEL_" not in text, rel
        assert "jaeger" not in text.lower(), rel


def test_otel_on_wires_jaeger(render, tmp_path):
    project = render(tmp_path)
    docker = shutil.which("docker")
    assert docker
    r = subprocess.run(
        [docker, "compose", "-f", "compose.yaml", "config", "--format", "json"],
        cwd=project,
        check=True,
        capture_output=True,
        text=True,
        env={"PATH": os.environ["PATH"]},
    )
    services = json.loads(r.stdout)["services"]
    assert services["jaeger"]["image"] == "jaegertracing/jaeger:2.23.0"
    for name in ("api", "web"):
        env = services[name]["environment"]
        assert env["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://jaeger:4318"
        assert env["OTEL_SERVICE_NAME"] == f"acme-app-{'api' if name == 'api' else 'web'}"
    assert (project / "frontend/src/instrumentation.server.ts").is_file()
    assert "tracing" in (project / "frontend/vite.config.ts").read_text()
    assert "OTEL_EXPORTER_OTLP_ENDPOINT" in (project / ".env.example").read_text()
    assert "## Tracing" in (project / "README.md").read_text()


def test_otel_on_by_default(render, tmp_path):
    project = render(tmp_path)
    assert (project / "backend/src/acme_app/lib/telemetry.py").is_file()
