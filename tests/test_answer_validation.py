"""Validators on the naming questions: bad names must be rejected before any task runs."""

import pytest
import yaml
from copier.errors import CopierAnswersInterrupt, UserMessageError


@pytest.mark.parametrize(
    "overrides",
    [
        {"project_name": ""},
        {"project_name": "   "},
        {"project_slug": "Acme App"},
        {"project_slug": "-acme"},
        {"project_slug": ""},
        {"package_name": "acme-app"},
        {"package_name": "1acme"},
        {"package_name": "acme_"},
        {"package_name": ""},
    ],
)
def test_invalid_names_are_rejected(render, tmp_path, overrides):
    with pytest.raises((ValueError, UserMessageError, CopierAnswersInterrupt)):
        render(tmp_path, **overrides)
    # Rejected before rendering, so no pyproject with an empty name ever reaches `uv lock`.
    assert not (tmp_path / "backend" / "pyproject.toml").exists()


def test_slug_default_strips_punctuation(render, tmp_path):
    project = render(tmp_path, project_name="Bob's  App_2")
    answers = yaml.safe_load((project / ".copier-answers.yml").read_text())
    assert answers["project_slug"] == "bob-s-app-2"
    assert answers["package_name"] == "bob_s_app_2"
