"""Cheap guards on repository metadata that would otherwise rot silently."""

import re
from pathlib import Path

from tiny_rogue import __version__

ROOT = Path(__file__).resolve().parent.parent


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_package_version_matches_pyproject():
    declared = re.search(r'^version = "([^"]+)"', read("pyproject.toml"), re.M)
    assert declared and declared.group(1) == __version__


def test_ci_covers_the_oldest_supported_python():
    minimum = re.search(r'requires-python = ">=([\d.]+)"', read("pyproject.toml")).group(1)
    assert f'"{minimum}"' in read(".github/workflows/ci.yml")


def test_ci_runs_lint_format_and_tests():
    ci = read(".github/workflows/ci.yml")
    for step in ("ruff check .", "ruff format --check .", "pytest"):
        assert step in ci


def test_license_names_the_copyright_holder():
    assert "Copyright (c) 2026 Lazy Ants Agency" in read("LICENSE")
