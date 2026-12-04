import os
import shutil
import subprocess
from functools import partial
from pathlib import Path

import pytest
import yaml


def test_generation_creates_gitignore(render, tmp_path):
    project = render(tmp_path)
    assert (project / ".gitignore").is_file()


def test_generation_creates_justfile(render, tmp_path):
    project = render(tmp_path)
    assert (project / "justfile").is_file()


def test_readme_substitutes_project_name(render, tmp_path):
    project = render(tmp_path)
    readme = (project / "README.md").read_text()
    assert "# Acme App" in readme


def test_computed_slug_and_package_name(render, tmp_path):
    project = render(tmp_path)
    readme = (project / "README.md").read_text()
    # project_slug derived from "Acme App"
    assert "acme-app" in readme
    # package_name derived from the slug
    assert "acme_app" in readme


def test_env_example_has_expected_keys(render, tmp_path):
    project = render(tmp_path)
    env = (project / ".env.example").read_text()
    for key in (
        "POSTGRES_DB=",
        "POSTGRES_USER=",
        "POSTGRES_PASSWORD=",
        "BACKEND_PORT=",
        "FRONTEND_PORT=",
        "DOMAIN=",
        "DATABASE_URL=",
    ):
        assert key in env, f"missing {key}"


def test_env_example_uses_default_ports(render, tmp_path):
    project = render(tmp_path)
    env = (project / ".env.example").read_text()
    assert "BACKEND_PORT=8000" in env
    assert "FRONTEND_PORT=3000" in env


def test_copier_answers_file_exists(render, tmp_path):
    project = render(tmp_path)
    assert (project / ".copier-answers.yml").is_file()


def test_copier_answers_records_project_name(render, tmp_path):
    project = render(tmp_path)
    answers = yaml.safe_load((project / ".copier-answers.yml").read_text())
    assert answers["project_name"] == "Acme App"


def test_copier_answers_omits_secret_password(render, tmp_path):
    project = render(tmp_path)
    answers = yaml.safe_load((project / ".copier-answers.yml").read_text())
    for secret in ("db_password", "keycloak_admin_password", "keycloak_client_secret"):
        assert secret not in answers


def test_generation_initializes_git_repo(render, tmp_path):
    project = render(tmp_path)
    assert (project / ".git").is_dir()


def test_generation_stages_files_for_nix_flakes(render, tmp_path):
    # Regression: Nix flakes only see files git tracks, so `use flake` failed with
    # "Path 'flake.nix' ... is not tracked by Git" on a fresh project.
    project = render(tmp_path)
    staged = subprocess.run(
        ["git", "ls-files"], cwd=project, check=True, capture_output=True, text=True
    ).stdout.splitlines()
    for path in ("flake.nix", ".envrc", "backend/pyproject.toml", "backend/uv.lock"):
        assert path in staged, path
    assert ".env" not in staged  # gitignored secrets stay out of the index


def test_dotenv_contains_real_password(render, tmp_path):
    project = render(tmp_path)
    env = (project / ".env").read_text()
    assert "POSTGRES_PASSWORD=secret" in env
    assert "postgresql+asyncpg://acme_app:secret@localhost:5432/acme_app" in env


def test_env_example_uses_placeholder_password(render, tmp_path):
    project = render(tmp_path)
    example = (project / ".env.example").read_text()
    assert "POSTGRES_PASSWORD=changeme" in example
    # the real password must never be committed
    assert "POSTGRES_PASSWORD=secret" not in example
    assert ":secret@" not in example


def test_env_example_database_url_substitutes_user_and_db(render, tmp_path):
    project = render(tmp_path)
    example = (project / ".env.example").read_text()
    assert "postgresql+asyncpg://acme_app:changeme@localhost:5432/acme_app" in example


def test_db_host_and_port_are_questions(render, tmp_path):
    # defaults: localhost:5432
    project = render(tmp_path)
    env = (project / ".env").read_text()
    assert "@localhost:5432/" in env
    # overriding db_host/db_port flows into .env and config.py (host/external DB address)
    project2 = render(tmp_path / "custom", db_host="pg.internal", db_port=6543)
    env2 = (project2 / ".env").read_text()
    assert "@pg.internal:6543/" in env2
    config2 = (project2 / "backend" / "src" / "acme_app" / "config.py").read_text()
    assert "pg.internal:6543" in config2


def test_compose_keeps_internal_db_service_regardless_of_db_host(render, tmp_path):
    # The compose api MUST reach Postgres via the internal 'db' service, never db_host;
    # db_port only maps the host-exposed port.
    project = render(tmp_path, db_host="pg.internal", db_port=6543)
    compose = (project / "compose.yaml").read_text()
    assert "@db:5432/" in compose  # api -> internal service, unaffected by db_host
    assert "pg.internal" not in compose  # db_host must not leak into container networking
    assert "6543:5432" in compose  # host port mapping uses db_port


def test_dotenv_is_gitignored(render, tmp_path):
    project = render(tmp_path)
    gitignore = (project / ".gitignore").read_text()
    assert ".env" in gitignore
    assert "!.env.example" in gitignore


def test_copier_answers_records_src_path(render, tmp_path):
    project = render(tmp_path)
    answers = yaml.safe_load((project / ".copier-answers.yml").read_text())
    assert "_src_path" in answers


def test_environment_and_editor_files_exist(render, tmp_path):
    project = render(tmp_path)
    for name in (
        "flake.nix",
        ".envrc",
        ".editorconfig",
        ".dir-locals.el",
    ):
        assert (project / name).is_file(), name
    assert not (project / ".vscode").exists()
    gitignore = (project / ".gitignore").read_text()
    assert ".direnv/" in gitignore
    assert "/result" in gitignore.splitlines()


def test_envrc_activates_venv_and_only_uses_flake_with_nix(render, tmp_path):
    # Not everybody has Nix: .envrc must always activate backend/.venv and only
    # load the flake when `nix` is on PATH.
    project = render(tmp_path)
    envrc = (project / ".envrc").read_text()
    assert "if has nix; then\n  use flake\nfi" in envrc
    assert 'export VIRTUAL_ENV="$PWD/backend/.venv"' in envrc
    assert "PATH_add backend/.venv/bin" in envrc

    direnv, bash = shutil.which("direnv"), shutil.which("bash")
    if not (direnv and bash):
        return  # direnv not installed in this env; skip the live check
    # a machine without Nix: no nix on PATH, and none of the user's direnv config/approvals
    path = os.pathsep.join(
        dict.fromkeys([str(Path(direnv).parent), str(Path(bash).parent), "/usr/bin", "/bin"])
    )
    assert not shutil.which("nix", path=path), "test PATH must not contain nix"
    env = {
        "HOME": str(tmp_path / "home"),
        "PATH": path,
        "XDG_CONFIG_HOME": str(tmp_path / "xdg-config"),
        "XDG_DATA_HOME": str(tmp_path / "xdg-data"),
    }
    run = partial(subprocess.run, cwd=project, env=env, capture_output=True, text=True)
    assert run([direnv, "allow", "."]).returncode == 0
    r = run([direnv, "exec", ".", "sh", "-c", 'echo "$VIRTUAL_ENV"; echo "$PATH"'])
    assert r.returncode == 0, r.stderr
    venv, exported_path = r.stdout.splitlines()
    assert venv == str(project / "backend" / ".venv")
    assert exported_path.split(os.pathsep)[0] == str(project / "backend" / ".venv" / "bin")


def test_flake_uses_selected_python_version(render, tmp_path):
    project = render(tmp_path, python_version="3.11")
    flake = (project / "flake.nix").read_text()
    assert "python311" in flake
    assert "python315" not in flake
    for tool in ("uv", "bun", "just", "trivy"):
        assert tool in flake
    assert "UV_PYTHON_DOWNLOADS" in flake


@pytest.mark.skipif(shutil.which("emacs") is None, reason="emacs not installed")
def test_dir_locals_parses_as_elisp(render, tmp_path):
    project = render(tmp_path)
    result = subprocess.run(
        [
            "emacs",
            "--batch",
            "--eval",
            '(with-temp-buffer (insert-file-contents ".dir-locals.el") (read (current-buffer)))',
        ],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
