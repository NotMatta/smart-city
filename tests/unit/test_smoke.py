from pathlib import Path


def test_project_layout_exists() -> None:
    root = Path(__file__).resolve().parents[2]
    expected = [
        "generator",
        "pipeline",
        "api",
        "dashboard",
        "infra/cassandra",
        "tests/unit",
        "tests/integration",
        "docs",
        "README.md",
        "pyproject.toml",
    ]
    missing = [p for p in expected if not (root / p).exists()]
    assert missing == []
