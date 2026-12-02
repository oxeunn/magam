import pytest


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """Each test gets its own data folder."""
    monkeypatch.setenv("MAGAM_HOME", str(tmp_path / "home"))
