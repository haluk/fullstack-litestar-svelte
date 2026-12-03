"""The optional Paraglide i18n switch (`i18n`, `i18n_locales`)."""

import json
import shutil
import subprocess

import pytest

from tests.conftest import run_checked

PARAGLIDE_FILES = [
    "frontend/project.inlang/settings.json",
    "frontend/messages/en.json",
    "frontend/messages/de.json",
    "frontend/src/lib/components/LocaleSwitcher.svelte",
]


def test_default_render_has_no_i18n(render, tmp_path):
    project = render(tmp_path)
    for rel in PARAGLIDE_FILES:
        assert not (project / rel).exists(), rel
    assert not (project / "frontend/project.inlang").exists()
    assert not (project / "frontend/scripts").exists()
    frontend = project / "frontend"
    assert "paraglide" not in (frontend / "package.json").read_text()
    messages = (frontend / "src/lib/messages.ts").read_text()
    assert "paraglide" not in messages
    for path in frontend.rglob("*"):
        if path.is_file() and "node_modules" not in path.parts and ".git" not in path.parts:
            try:
                text = path.read_text().lower()
            except UnicodeDecodeError:
                continue
            assert "paraglide" not in text, path.relative_to(frontend)
    assert 'lang="en"' in (frontend / "src/app.html").read_text()


def test_i18n_render_ships_locales(render, tmp_path):
    project = render(tmp_path, i18n=True)
    frontend = project / "frontend"
    for rel in PARAGLIDE_FILES:
        assert (project / rel).is_file(), rel
    settings = json.loads((frontend / "project.inlang/settings.json").read_text())
    assert settings["baseLocale"] == "en"
    assert settings["locales"] == ["en", "de"]
    assert "@inlang/paraglide-js" in (frontend / "package.json").read_text()
    assert "paraglide/messages.js" in (frontend / "src/lib/messages.ts").read_text()
    assert 'lang="%paraglide.lang%"' in (frontend / "src/app.html").read_text()
    # the one-off init script removes itself
    assert not (frontend / "scripts/init-locales.mjs").exists()


def test_i18n_first_locale_is_the_base(render, tmp_path):
    project = render(tmp_path, i18n=True, i18n_locales="fr,en")
    frontend = project / "frontend"
    settings = json.loads((frontend / "project.inlang/settings.json").read_text())
    assert settings["baseLocale"] == "fr"
    assert settings["locales"] == ["fr", "en"]
    # the unlisted shipped translation is gone; listed ones that are missing start as copies
    assert not (frontend / "messages/de.json").exists()
    fr = json.loads((frontend / "messages/fr.json").read_text())
    en = json.loads((frontend / "messages/en.json").read_text())
    assert fr == en


@pytest.mark.parametrize("include_examples", [True, False])
def test_off_mode_messages_match_en_json(render, tmp_path, include_examples):
    bun = shutil.which("bun")
    assert bun, "bun must be installed"
    off = render(tmp_path / "off", include_examples=include_examples)
    on = render(tmp_path / "on", include_examples=include_examples, i18n=True)
    en = json.loads((on / "frontend/messages/en.json").read_text())
    en.pop("$schema", None)
    de = json.loads((on / "frontend/messages/de.json").read_text())
    de.pop("$schema", None)
    assert de.keys() == en.keys()
    # call every message with a proxy whose properties echo as `{name}` placeholders
    script = (
        "import { m } from './src/lib/messages.ts';"
        "const p = new Proxy({}, { get: (_, k) => `{${String(k)}}` });"
        "console.log(JSON.stringify(Object.fromEntries("
        "Object.entries(m).map(([k, f]) => [k, f(p)]))));"
    )
    result = subprocess.run(
        [bun, "-e", script],
        cwd=off / "frontend",
        check=True,
        capture_output=True,
        text=True,
    )
    assert json.loads(result.stdout) == en


def test_i18n_project_passes_frontend_gates(render, tmp_path):
    project = render(tmp_path, i18n=True)
    frontend = project / "frontend"
    bun = shutil.which("bun")
    assert bun, "bun must be installed to run the gates"
    run_checked([bun, "install"], frontend)
    for script in ("check", "lint", "test:unit", "build"):
        run_checked([bun, "run", script], frontend)
