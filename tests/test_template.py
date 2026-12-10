"""Tests for the Copier template: render every variant and check what comes out."""

import os
import shutil
import subprocess
import tomllib
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from copier import run_copy

TYPES = ["library", "application", "internal"]
YEAR = datetime.now(tz=UTC).year
ROOT = Path(__file__).resolve().parent.parent


def run(command: list[str], cwd: Path) -> str:
    """Run a command and return its stdout, failing the test with full output otherwise."""
    # The generated project has its own .venv: do not leak this repository's into it.
    env = {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        message = f"{command} failed in {cwd}:\n{result.stdout}\n{result.stderr}"
        raise AssertionError(message)
    return result.stdout


@pytest.fixture(scope="session")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The working tree, committed to a throwaway repository.

    Copier renders a Git template from a commit, so this makes the tests see uncommitted
    edits too, without touching the real repository.
    """
    destination = tmp_path_factory.mktemp("template")
    shutil.copytree(
        ROOT,
        destination,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns(".git", ".venv", "*_cache", "__pycache__"),
    )
    run(["git", "init", "-q", "-b", "main"], cwd=destination)
    run(["git", "add", "-A"], cwd=destination)
    run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "t"],
        cwd=destination,
    )
    return destination


def generate(template: Path, destination: Path, **answers: str | bool) -> Path:
    """Render the template non-interactively; unspecified answers take their default."""
    data: dict[str, Any] = {"package_name": "my_project", "author_name": "Test Author"}
    data.update(answers)
    run_copy(str(template), destination, data=data, defaults=True, quiet=True, vcs_ref="HEAD")
    return destination


def pyproject(project: Path) -> dict[str, Any]:
    return tomllib.loads((project / "pyproject.toml").read_text())


@pytest.mark.parametrize("project_type", TYPES)
def test_no_template_syntax_or_scaffold_name_survives(
    template: Path, tmp_path: Path, project_type: str
) -> None:
    project = generate(template, tmp_path, project_type=project_type)

    for path in project.rglob("*"):
        assert "{{" not in path.name
        assert "{%" not in path.name
        if path.is_file() and path.name != ".copier-answers.yml":
            text = path.read_text()
            assert "{{ " not in text, path
            assert "seme" not in text.lower(), path


@pytest.mark.parametrize("project_type", TYPES)
def test_package_layout_matches_the_project_type(
    template: Path, tmp_path: Path, project_type: str
) -> None:
    project = generate(template, tmp_path, project_type=project_type)
    package = project / "src" / "my_project"
    is_application = project_type == "application"

    assert (package / "__init__.py").is_file()
    assert (package / "py.typed").is_file() != is_application
    assert (package / "__main__.py").is_file() == is_application
    assert (project / "tests" / "test_cli.py").is_file() == is_application
    scripts = pyproject(project)["project"].get("scripts", {})
    assert scripts == ({"my_project": "my_project.__main__:main"} if is_application else {})
    assert ("uv run my_project" in (project / "README.md").read_text()) == is_application


def test_metadata_is_valid_toml_whatever_the_answers(template: Path, tmp_path: Path) -> None:
    tricky = 'Say "hi" \\ bye'
    project = generate(
        template,
        tmp_path,
        description=tricky,
        author_name='Ann "the" Author',
        author_email="ann@example.com",
        python_version="3.13",
    )
    metadata = pyproject(project)["project"]

    assert metadata["description"] == tricky
    assert metadata["authors"] == [{"name": 'Ann "the" Author', "email": "ann@example.com"}]
    assert metadata["requires-python"] == ">=3.13"
    assert (project / ".python-version").read_text() == "3.13\n"


def test_author_email_is_optional(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path)

    assert pyproject(project)["project"]["authors"] == [{"name": "Test Author"}]


def test_apache_license_names_the_holder(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path, license="Apache-2.0", copyright_holder="Holder")

    text = (project / "LICENSE").read_text()
    assert "Apache License" in text
    assert f"Copyright {YEAR} Holder" in text
    assert pyproject(project)["project"]["license"] == "Apache-2.0"
    assert "[Apache-2.0](LICENSE)" in (project / "README.md").read_text()


def test_mit_license_replaces_the_text(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path, license="MIT", copyright_holder="Holder")

    text = (project / "LICENSE").read_text()
    assert text.startswith("MIT License")
    assert f"Copyright (c) {YEAR} Holder" in text
    assert pyproject(project)["project"]["license"] == "MIT"


def test_proprietary_has_no_license_and_blocks_publishing(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path, license="proprietary", project_type="internal")

    assert not (project / "LICENSE").exists()
    metadata = pyproject(project)["project"]
    assert metadata["license"] == "LicenseRef-Proprietary"
    assert metadata["classifiers"] == ["Private :: Do Not Upload"]
    assert "license-files" not in metadata
    assert "All rights reserved." in (project / "README.md").read_text()


def test_dependabot_is_opt_in(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path / "default")

    assert not (project / ".github").exists()
    assert "Dependabot" not in (project / "CONTRIBUTING.md").read_text()
    assert "Dependabot" not in (project / "pyproject.toml").read_text()


def test_dependabot_bumps_the_lockfile_when_chosen(template: Path, tmp_path: Path) -> None:
    project = generate(template, tmp_path, dependabot=True)

    assert "package-ecosystem: uv" in (project / ".github" / "dependabot.yml").read_text()
    assert "Dependabot" in (project / "CONTRIBUTING.md").read_text()
    assert "Dependabot" in (project / "pyproject.toml").read_text()


@pytest.mark.parametrize(
    ("question", "answer"),
    [
        ("package_name", "Invalid-Name"),
        ("package_name", "1project"),
        ("python_version", "3"),
        ("author_name", " "),
        ("license", "WTFPL"),
    ],
)
def test_invalid_answers_are_refused(
    template: Path, tmp_path: Path, question: str, answer: str
) -> None:
    with pytest.raises(ValueError, match=question):
        generate(template, tmp_path, **{question: answer})
    assert not (tmp_path / "pyproject.toml").exists()


@pytest.mark.slow
@pytest.mark.parametrize(
    ("project_type", "python_version"),
    [
        ("library", "3.12"),
        ("application", "3.12"),
        ("internal", "3.12"),
        # From 3.14 annotations are evaluated lazily (PEP 649), so Ruff wants imports used
        # only in annotations under TYPE_CHECKING. The application renders every such file.
        ("application", "3.14"),
    ],
)
def test_generated_project_passes_its_own_quality_gate(
    template: Path, tmp_path: Path, project_type: str, python_version: str
) -> None:
    """Exactly what a user does after generating: git init, make setup, make check."""
    project = generate(
        template, tmp_path / "project", project_type=project_type, python_version=python_version
    )
    run(["git", "init", "-q", "-b", "main"], cwd=project)
    run(["make", "setup"], cwd=project)
    run(["make", "check"], cwd=project)

    # The hooks are checked by what they do, not by where they are stored: prek writes
    # .git/hooks files or registers config-based hooks depending on the Git version.
    assert_commit_hook_fixes_and_then_accepts(project)
    assert_push_hook_blocks_a_failing_gate(project, remote=tmp_path / "remote.git")
    if project_type == "application":
        assert run(["uv", "run", "my_project", "Python"], cwd=project) == "Hello, Python!\n"


GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]


def assert_commit_hook_fixes_and_then_accepts(project: Path) -> None:
    """The pre-commit hook rejects a sloppy file, fixes it, and accepts the fixed version."""
    sloppy = project / "src" / "my_project" / "sloppy.py"
    sloppy.write_text("value = {'a':1}   \n\n\n")
    run([*GIT, "add", "-A"], cwd=project)

    with pytest.raises(AssertionError, match="trailing-whitespace"):
        run([*GIT, "commit", "-qm", "sloppy"], cwd=project)
    assert sloppy.read_text() == 'value = {"a": 1}\n'

    run([*GIT, "add", "-A"], cwd=project)
    run([*GIT, "commit", "-qm", "fixed"], cwd=project)

    run([*GIT, "rm", "-q", str(sloppy)], cwd=project)
    run([*GIT, "commit", "-qm", "clean"], cwd=project)


def assert_push_hook_blocks_a_failing_gate(project: Path, remote: Path) -> None:
    """The pre-push hook runs make check: it refuses a push that fails it, then lets it through."""
    run(["git", "init", "-q", "--bare", str(remote)], cwd=project)
    run(["git", "remote", "add", "origin", str(remote)], cwd=project)

    # Clean for the commit hook, but never imported by a test: the coverage gate fails.
    uncovered = project / "src" / "my_project" / "uncovered.py"
    uncovered.write_text('"""Not covered by any test."""\n\nANSWER = 42\n')
    run([*GIT, "add", "-A"], cwd=project)
    run([*GIT, "commit", "-qm", "uncovered"], cwd=project)

    with pytest.raises(AssertionError, match="quality gate"):
        run([*GIT, "push", "-q", "origin", "main"], cwd=project)
    assert run(["git", "for-each-ref"], cwd=remote) == ""

    run([*GIT, "rm", "-q", str(uncovered)], cwd=project)
    run([*GIT, "commit", "-qm", "covered"], cwd=project)
    run([*GIT, "push", "-q", "origin", "main"], cwd=project)
    head = run(["git", "rev-parse", "HEAD"], cwd=project)
    assert run(["git", "rev-parse", "main"], cwd=remote) == head
