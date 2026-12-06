"""Check entry points, browser assets, and request error privacy."""
from dotenv import dotenv_values
from fastapi.testclient import TestClient

from api_errors import recent_server_errors
from database import store
from main import app


def test_shared_configuration_leaves_database_password_empty():
    template = dotenv_values(store.ROOT / '.env.example', interpolate=False)
    assert template['KYC_DB_PASSWORD'] == ''


def test_integrated_pages_and_static_assets():
    with TestClient(app) as client:
        for url in ('/', '/field-crops', '/home-garden', '/dashboard'):
            page = client.get(url)
            assert page.status_code == 200
            assert 'text/html' in page.headers['content-type']
            assert page.headers['cache-control'] == 'no-cache'
            assert "script-src 'self'" in page.headers['content-security-policy']
            assert '/assets/site.css' in page.text
        stylesheet = client.get('/assets/site.css')
        assert stylesheet.status_code == 200
        assert client.get('/site.css').content == stylesheet.content
        assert client.head('/site.css').status_code == 200
        assert client.get('/favicon.ico').content.startswith(bytes((0, 0, 1, 0)))
        assert client.head('/favicon.ico').status_code == 200
        for url in ('/assets/field.js', '/assets/garden.js', '/assets/dashboard.js', '/docs', '/openapi.json'):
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


def test_account_validation_omits_unknown_field_names():
    raw = 'private-key-marker-not-for-api-responses'
    response = TestClient(app).post('/api/auth/login', json={
        'email': 'qa@example.test', 'password': 'test-only-password', raw: True,
    })
    assert response.status_code == 422
    assert raw not in response.text
    assert response.json()['detail'] == [
        {'loc': ['body'], 'msg': 'Extra inputs are not permitted', 'type': 'extra_forbidden'},
    ]


def test_database_failure_reports_diagnostics_and_sanitized_count(monkeypatch):
    def health_failure():
        raise store.DatabaseError('The configured MySQL database does not exist.', 'missing_database')

    monkeypatch.setattr(store, 'health', health_failure)
    before = recent_server_errors().get('missing_database', 0)
    response = TestClient(app).get('/api/database/health')
    assert response.status_code == 503
    assert response.json()['code'] == 'missing_database'
    assert recent_server_errors()['missing_database'] == before + 1
