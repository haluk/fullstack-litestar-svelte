import shutil
import subprocess
from pathlib import Path


def test_backend_dockerfile_renders(render, tmp_path):
    project = render(tmp_path)
    df = (project / "backend" / "Dockerfile").read_text()
    assert "uv sync --locked --no-editable" in df
    assert 'CMD ["litestar", "run"' in df


def test_backend_image_builds(render, tmp_path):
    project = render(tmp_path)
    backend = project / "backend"
    uv = shutil.which("uv")
    docker = shutil.which("docker")
    assert uv and docker, "uv and docker required"
    assert (backend / "uv.lock").exists()
    r = subprocess.run(
        [docker, "build", "-t", "acme-app-api:test", "."],
        cwd=backend,
        check=False,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise AssertionError(
            f"docker build (backend) failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
        )


def test_lockfiles_generated(render, tmp_path):
    project = render(tmp_path)
    assert (project / "backend" / "uv.lock").is_file()
    assert (project / "frontend" / "bun.lock").is_file()


def test_dockerfiles_require_lockfiles(render, tmp_path):
    project = render(tmp_path)
    backend = (project / "backend" / "Dockerfile").read_text()
    assert "uv.lock*" not in backend
    assert "COPY pyproject.toml uv.lock ./" in backend
    assert "uv sync --locked" in backend
    frontend = (project / "frontend" / "Dockerfile").read_text()
    assert "|| bun install" not in frontend
    assert "bun.lock*" not in frontend


def test_backend_image_builds_with_lockfile(render, tmp_path):
    project = render(tmp_path)
    backend = project / "backend"
    docker = shutil.which("docker")
    assert docker, "docker required"
    assert (backend / "uv.lock").exists()
    r = subprocess.run(
        [docker, "build", "-t", "acme-app-api:lock-test", "."],
        cwd=backend,
        check=False,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise AssertionError(
            f"docker build (backend, with lockfile) failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
        )


def test_frontend_dockerfile_renders(render, tmp_path):
    project = render(tmp_path)
    df = (project / "frontend" / "Dockerfile").read_text()
    assert 'CMD ["node", "build"]' in df


def test_frontend_image_builds(render, tmp_path):
    project = render(tmp_path)
    fe = project / "frontend"
    docker = shutil.which("docker")
    bun = shutil.which("bun")
    assert docker and bun
    assert (fe / "bun.lock").exists()
    r = subprocess.run(
        [docker, "build", "-t", "acme-app-web:test", "."],
        cwd=fe,
        check=False,
        capture_output=True,
        text=True,
    )
    if r.returncode != 0:
        raise AssertionError(
            f"docker build (frontend) failed:\n{r.stdout[-3000:]}\n{r.stderr[-3000:]}"
        )


def test_nginx_and_compose_render(render, tmp_path):
    project = render(tmp_path)
    nginx = (project / "deploy" / "nginx" / "nginx.conf").read_text()
    assert "proxy_pass http://api_backend;" in nginx
    assert "{{" not in nginx
    for f in ("compose.yaml", "compose.prod.yaml"):
        assert (project / f).is_file()


def test_compose_prod_config_valid(render, tmp_path):
    project = render(tmp_path)
    docker = shutil.which("docker")
    assert docker
    r = subprocess.run(
        [docker, "compose", "-f", "compose.prod.yaml", "config"],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
        env={
            "PATH": __import__("os").environ["PATH"],
            "POSTGRES_PASSWORD": "x",
            "KEYCLOAK_DB_PASSWORD": "y",
            "KEYCLOAK_ADMIN_PASSWORD": "z",
            "KEYCLOAK_CLIENT_SECRET": "w",
            "ORIGIN": "http://localhost",
        },
    )
    if r.returncode != 0:
        raise AssertionError(f"compose config failed:\n{r.stdout}\n{r.stderr}")
    assert "api_backend" not in r.stdout  # sanity: services present
    assert "nginx" in r.stdout
    assert "quay.io/keycloak/keycloak" in r.stdout
    assert "KC_HTTP_RELATIVE_PATH: /auth" in r.stdout


def test_compose_dev_config_valid(render, tmp_path):
    import os

    project = render(tmp_path)
    docker = shutil.which("docker")
    assert docker
    r = subprocess.run(
        [docker, "compose", "-f", "compose.yaml", "config"],
        cwd=project,
        check=False,
        capture_output=True,
        text=True,
        env={"PATH": os.environ["PATH"]},
    )
    if r.returncode != 0:
        raise AssertionError(f"dev compose config failed:\n{r.stdout}\n{r.stderr}")
    assert "quay.io/keycloak/keycloak" in r.stdout
    assert "KEYCLOAK_INTERNAL_URL: http://keycloak:8080" in r.stdout


def test_keycloak_realm_import_renders(render, tmp_path):
    import json

    project = render(tmp_path)
    realm = json.loads((project / "deploy" / "keycloak" / "realm.json").read_text())
    assert realm["realm"] == "acme-app"
    (client,) = realm["clients"]
    assert client["clientId"] == "acme-app-web"
    assert client["publicClient"] is False
    # secret and redirect origin are resolved by Keycloak from env at import time,
    # so no secret is ever written into the committed realm file
    assert client["secret"] == "${KEYCLOAK_CLIENT_SECRET}"
    assert client["redirectUris"] == ["${APP_ORIGIN}/login/callback"]
    assert client["attributes"]["pkce.code.challenge.method"] == "S256"
    (mapper,) = client["protocolMappers"]
    assert mapper["config"]["included.custom.audience"] == "acme-app-api"


def test_nginx_hardening(render, tmp_path):
    project = render(tmp_path)
    nginx = (project / "deploy" / "nginx" / "nginx.conf").read_text()
    assert "gzip on;" in nginx
    assert "limit_req_zone" in nginx and "limit_req_status 429;" in nginx
    assert "proxy_set_header X-Request-ID $request_id;" in nginx
    assert 'add_header X-Frame-Options "DENY" always;' in nginx


def _location(nginx: str, path: str) -> str:
    start = nginx.index(f"location {path} {{")
    end = nginx.find("\n\tlocation ", start + 1)
    return nginx[start : end if end != -1 else len(nginx)]


def test_nginx_security_headers(render, tmp_path):
    project = render(tmp_path)
    nginx = (project / "deploy" / "nginx" / "nginx.conf").read_text()
    assert "server_tokens off;" in nginx
    hsts = 'add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;'
    web = _location(nginx, "/")
    assert hsts in web
    for header in (
        'Permissions-Policy "camera=(), microphone=(), geolocation=(), payment=(), usb=()"',
        'Cross-Origin-Opener-Policy "same-origin"',
        'Cross-Origin-Resource-Policy "same-origin"',
    ):
        assert f"add_header {header} always;" in web
    api = _location(nginx, "/api/")
    assert hsts in api
    assert (
        "add_header Content-Security-Policy \"default-src 'none'; frame-ancestors 'none'\" always;"
        in api
    )
    auth = _location(nginx, "/auth/")
    assert "add_header" not in auth


def test_e2e_stack_checks_security_headers(render, tmp_path):
    project = render(tmp_path)
    script = (project / "scripts" / "e2e-stack.sh").read_text()
    assert "Permissions-Policy" in script and "Cross-Origin-Opener-Policy" in script
    assert "default-src 'none'" in script


def test_nginx_routes_keycloak_under_auth(render, tmp_path):
    project = render(tmp_path)
    nginx = (project / "deploy" / "nginx" / "nginx.conf").read_text()
    assert "location /auth/" in nginx
    assert "proxy_pass http://keycloak_backend;" in nginx


def test_dev_web_ssr_reaches_api_directly(render, tmp_path):
    # Regression: with a non-default frontend_port, SSR fetches to the page's own origin
    # (http://localhost:<port>/api) fail inside the container; they must target the api service.
    project = render(tmp_path, frontend_port=13000)
    compose = (project / "compose.yaml").read_text()
    web = compose[compose.index("  web:") :]
    assert "INTERNAL_API_URL: http://api:8000" in web


def test_compose_files_have_no_leftover_jinja(render, tmp_path):
    project = render(tmp_path)
    for f in ("compose.yaml", "compose.prod.yaml"):
        assert "{{" not in (project / f).read_text()


def test_fullstack_e2e_file_renders(render, tmp_path):
    project = render(tmp_path)
    e2e = (project / "frontend" / "e2e" / "fullstack.e2e.ts").read_text()
    assert "#password-confirm" in e2e  # registers through Keycloak's own form
    assert "E2E Widget" in e2e
    script = (project / "scripts" / "e2e-stack.sh").read_text()
    assert "/auth/realms/acme-app/" in script
    assert "{{" not in script
    assert (project / "scripts" / "e2e-stack.sh").is_file()


def test_justfile_renders_with_recipes(render, tmp_path):
    project = render(tmp_path)
    jf = (project / "justfile").read_text()
    assert "bootstrap:" in jf
    assert "docker compose -f compose.prod.yaml up" in jf
    # just interpolation survived Copier (raw), project_name substituted
    assert "{{ message }}" in jf  # just param, preserved
    assert "Acme App" in jf  # copier var, substituted


def test_fe_run_points_ssr_at_localhost_not_docker_host(render, tmp_path):
    # Regression: SvelteKit SSR (e.g. the items page load) fetches the API via
    # INTERNAL_API_URL. On a host run it must target localhost, not the
    # docker-internal 'api' host (which is unreachable off the compose network).
    project = render(tmp_path)
    for name in ("justfile", "Makefile"):
        text = (project / name).read_text()
        fe_run = next(
            (ln for ln in text.splitlines() if "bun run dev" in ln and "INTERNAL_API_URL" in ln),
            None,
        )
        assert fe_run is not None, f"{name}: fe-run must set INTERNAL_API_URL"
        assert "INTERNAL_API_URL=http://localhost:" in fe_run, f"{name}: {fe_run!r}"
        assert "api:8000" not in fe_run, f"{name}: must not use the docker host: {fe_run!r}"


def test_dev_stack_checks_backend_is_visible_to_docker(render, tmp_path):
    # Regression: with Colima/Lima, a project outside the VM's shared folders (e.g. /tmp)
    # is bind-mounted as an empty dir, and api/web die with "No pyproject.toml found".
    # dev/up must stop first with an explanation.
    project = render(tmp_path)
    check = "docker compose run --rm --no-deps --quiet-pull --entrypoint test api -f pyproject.toml"
    for name in ("justfile", "Makefile"):
        text = (project / name).read_text()
        assert check in text, f"{name}: missing mount check"
        for recipe in ("dev", "up"):
            header = next(ln for ln in text.splitlines() if ln.startswith(f"{recipe}:"))
            assert "check-mounts" in header, f"{name}: {recipe} must depend on check-mounts"


def test_justfile_lists_recipes(render, tmp_path):
    project = render(tmp_path)
    just = shutil.which("just")
    if not just:
        return  # just not installed in this env; skip gracefully
    r = subprocess.run([just, "--list"], cwd=project, check=False, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_makefile_renders_with_targets(render, tmp_path):
    project = render(tmp_path)
    mf = (project / "Makefile").read_text()
    assert "bootstrap:" in mf
    assert "be-run:" in mf
    assert "docker compose -f compose.prod.yaml up" in mf
    assert "Acme App" in mf  # copier var, substituted
    assert "acme_app.app:app" in mf  # package_name substituted


def test_makefile_lists_targets(render, tmp_path):
    project = render(tmp_path)
    make = shutil.which("make")
    if not make:
        return  # make not installed in this env; skip gracefully
    # help is the default goal; it must parse and exit cleanly
    r = subprocess.run(
        [make, "-n", "help"], cwd=project, check=False, capture_output=True, text=True
    )
    assert r.returncode == 0, r.stderr


def test_generated_root_has_commitizen(render, tmp_path):
    project = render(tmp_path)
    pyproject = (project / "pyproject.toml").read_text()
    assert "[tool.commitizen]" in pyproject
    assert 'version_provider = "pep621"' in pyproject
    assert (project / ".pre-commit-config.yaml").is_file()
    assert (project / ".github" / "workflows" / "ci.yml").is_file()


def test_bootstrap_defaults_off_skips_install(render, tmp_path):
    # default answers have bootstrap=false → no .venv/node_modules created by _tasks
    project = render(tmp_path)
    assert not (project / "backend" / ".venv").exists()
    assert not (project / "frontend" / "node_modules").exists()


def test_bootstrap_installs_the_playwright_browser(render, tmp_path):
    # Regression: e2e failed on a fresh clone because bootstrap never installed Chromium.
    project = render(tmp_path)
    for name in ("justfile", "Makefile"):
        text = (project / name).read_text()
        recipe = text.split("\nbootstrap:", 1)[1].split("\n\n", 1)[0]
        assert "bunx playwright install chromium" in recipe, f"{name}: {recipe!r}"


def test_copier_bootstrap_task_matches_just_bootstrap():
    import yaml

    copier_yml = yaml.safe_load((Path(__file__).resolve().parent.parent / "copier.yml").read_text())
    tasks = [
        t
        for t in copier_yml["_tasks"]
        if isinstance(t, dict) and t.get("when") == "{{ bootstrap }}"
    ]
    assert {
        "command": "bunx playwright install chromium",
        "working_directory": "frontend",
        "when": "{{ bootstrap }}",
    } in tasks


def test_ci_scans_images_with_trivy(render, tmp_path):
    import yaml

    project = render(tmp_path)
    ci = yaml.safe_load((project / ".github" / "workflows" / "ci.yml").read_text())
    job = ci["jobs"]["images"]
    steps = job["steps"]
    runs = " ".join(s.get("run", "") for s in steps)
    assert "backend" in runs
    assert "frontend" in runs
    trivy = [s for s in steps if s.get("uses", "").startswith("aquasecurity/trivy-action@")]
    assert trivy
    assert all(s["uses"] == "aquasecurity/trivy-action@0.36.0" for s in trivy)
    image_scans = [s for s in trivy if s["with"].get("scan-type", "image") == "image"]
    assert len(image_scans) == 2
    for s in image_scans:
        assert s["with"]["severity"] == "HIGH,CRITICAL"
        assert s["with"]["ignore-unfixed"] is True
        assert s["with"]["exit-code"] == "1"
    assert any(s["with"].get("scan-type") == "config" for s in trivy)


def test_scan_recipe(render, tmp_path):
    project = render(tmp_path)
    assert (project / ".trivyignore").is_file()
    just = shutil.which("just")
    if just:
        r = subprocess.run(
            [just, "--list"], cwd=project, check=False, capture_output=True, text=True
        )
        assert "scan" in r.stdout.split(), r.stdout
    make = shutil.which("make")
    if make:
        r = subprocess.run([make, "help"], cwd=project, check=False, capture_output=True, text=True)
        assert "scan" in r.stdout.split(), r.stdout


def test_runtime_images_are_hardened(render, tmp_path):
    project = render(tmp_path)
    for path in (project / "backend" / "Dockerfile", project / "frontend" / "Dockerfile"):
        runtime = path.read_text().split("AS runtime", 1)[1]
        assert "apt-get update && apt-get upgrade -y" in runtime, path
    backend = (project / "backend" / "Dockerfile").read_text().split("AS runtime", 1)[1]
    assert "pip uninstall -y pip setuptools wheel" in backend
    frontend = (project / "frontend" / "Dockerfile").read_text().split("AS runtime", 1)[1]
    for tool in ("npm", "corepack"):
        assert f"/usr/local/lib/node_modules/{tool}" in frontend
    for tool in ("npm", "npx", "corepack"):
        assert f"/usr/local/bin/{tool}" in frontend


def test_prod_compose_passes_otel_endpoint_through_empty_by_default(render, tmp_path):
    project = render(tmp_path)
    prod = (project / "compose.prod.yaml").read_text()
    assert prod.count("OTEL_EXPORTER_OTLP_ENDPOINT: ${OTEL_EXPORTER_OTLP_ENDPOINT:-}") == 2
    assert "jaeger" not in prod
