"""Guards on project configuration that no other tool enforces.

The minimum Python version lives in ``requires-python``, which uv, Ruff and ty all read,
and in ``.python-version``, which uv uses to create the environment. Nothing makes
those two agree, and nothing stops a tool from growing a third, drifting pin: these
tests do.
"""

import tomllib
from pathlib import Path
from typing import Any

import pytest


@pytest.fixture(scope="session")
def pyproject(project_root: Path) -> dict[str, Any]:
    """The parsed ``pyproject.toml``."""
    return tomllib.loads((project_root / "pyproject.toml").read_text())


def test_the_python_version_is_declared_consistently(
    pyproject: dict[str, Any], project_root: Path
) -> None:
    pinned = (project_root / ".python-version").read_text().strip()

    assert pyproject["project"]["requires-python"] == f">={pinned}"


def test_no_tool_pins_its_own_python_version(pyproject: dict[str, Any]) -> None:
    """Ruff and ty derive their target from ``requires-python``; a second pin can only drift."""
    tools = pyproject["tool"]

    assert "target-version" not in tools["ruff"]
    assert "python-version" not in tools["ty"].get("environment", {})


def test_every_ignored_lint_rule_belongs_to_a_selected_family(pyproject: dict[str, Any]) -> None:
    """An ignore for an unselected family is dead configuration."""
    lint = pyproject["tool"]["ruff"]["lint"]
    selected = tuple(lint["select"])

    for rule in lint["ignore"]:
        assert rule.startswith(selected), f"{rule} is ignored but its family is not selected"


def test_the_coverage_gate_is_not_in_addopts(pyproject: dict[str, Any]) -> None:
    """Coverage runs in ``make test-cov``, so running a single test file stays useful."""
    addopts = pyproject["tool"]["pytest"]["addopts"]

    assert not any(option.startswith("--cov") for option in addopts)
