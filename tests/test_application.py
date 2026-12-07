"""Check entry points, browser assets, and request error privacy."""
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from database import store
from main import app


def test_shared_configuration_leaves_database_password_empty():
    template = dotenv_values(store.ROOT / '.env.example', interpolate=False)
    assert template['KYC_DB_PASSWORD'] == ''


def test_integrated_pages_and_static_assets():
    with TestClient(app) as client:
        for url in ('/', '/field-crops', '/home-garden', '/plant-catalogue', '/field-history', '/garden-history', '/docs'):
            page = client.get(url)
            assert page.status_code == 200
            assert 'text/html' in page.headers['content-type']
            assert page.headers['cache-control'] == 'no-cache'
            assert "script-src 'self'" in page.headers['content-security-policy']
            assert '/assets/site.css' in page.text
            assert '/assets/layout.js' in page.text
        stylesheet = client.get('/assets/site.css')
        assert stylesheet.status_code == 200
        assert client.get('/site.css').content == stylesheet.content
        assert client.head('/site.css').status_code == 200
        assert client.get('/favicon.ico').content.startswith(bytes((0, 0, 1, 0)))
        assert client.head('/favicon.ico').status_code == 200
        for url in ('/assets/field.js', '/assets/garden.js', '/assets/history.js', '/assets/catalogue.js', '/docs', '/openapi.json'):
            assert client.get(url).status_code == 200
        assert client.get('/assets/does-not-exist').status_code == 404
        assert client.get('/.env').status_code == 404
        assert client.get('/assets/.env').status_code == 404


def test_validation_errors_omit_raw_values():
    raw = 'private-marker-not-for-api-responses'
    response = TestClient(app).post('/api/garden/recommend', json={'temperature_c': raw})
    assert response.status_code == 422
    assert raw not in response.text
    assert response.json()['detail'][0]['loc'] == ['body', 'temperature_c']
    assert response.headers['cache-control'] == 'no-store'


def test_removed_routes_are_unavailable():
    client = TestClient(app)
    for path in ('/dashboard', '/api/auth/me', '/api/admin/users', '/assets/dashboard.js'):
        assert client.get(path).status_code == 404
    for path in ('/api/auth/login', '/api/auth/register', '/api/field/robustness', '/api/garden/robustness'):
        assert client.post(path, json={}).status_code == 404


def test_database_failure_reports_diagnostics(monkeypatch):
    def health_failure():
        raise store.DatabaseError('The configured MySQL database does not exist.', 'missing_database')

    monkeypatch.setattr(store, 'health', health_failure)
    response = TestClient(app).get('/api/database/health')
    assert response.status_code == 503
    assert response.json()['code'] == 'missing_database'
