"""Keep ordinary regression tests isolated from the user's real database."""
import pytest


@pytest.fixture(autouse=True)
def offline_by_default(request, monkeypatch):
    if request.node.get_closest_marker('mysql_live') is None:
        monkeypatch.setenv('KYC_DB_MODE','off')
