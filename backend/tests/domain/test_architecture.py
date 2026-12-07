"""CLAUDE.md / PLAN phase 4 DoD: the domain layer stays pure (no web framework, no database)."""

import ast
from pathlib import Path

import pytest

DOMAIN_DIR = Path(__file__).resolve().parents[2] / "app" / "domain"
FORBIDDEN_PREFIXES = ("fastapi", "sqlalchemy", "starlette", "app.db", "app.models", "app.routers")


def _imports(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.append(node.module)
    return names


DOMAIN_FILES = sorted(DOMAIN_DIR.glob("*.py"))


def test_domain_package_has_modules():
    assert len(DOMAIN_FILES) >= 5


@pytest.mark.parametrize("path", DOMAIN_FILES, ids=lambda p: p.name)
def test_domain_module_does_not_import_infrastructure(path: Path):
    bad = [n for n in _imports(path) if n.startswith(FORBIDDEN_PREFIXES)]
    assert bad == [], f"{path.name} imports {bad}"
