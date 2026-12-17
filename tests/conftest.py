"""Shared Pytest fixtures for MediBook tests."""

from pathlib import Path
import sys

import pytest

# Ensure project root is importable regardless of how pytest is invoked
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from database import init_db  # noqa: E402


@pytest.fixture
def test_db(tmp_path: Path) -> Path:
    """Create a clean, isolated temporary SQLite database for each test."""
    db_path = tmp_path / "test_medibook.db"
    init_db(db_path=db_path, seed_sample_data=False)
    return db_path
