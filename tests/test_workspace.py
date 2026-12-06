"""Verify account security and ownership, with opt-in isolated MySQL workflows."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import secrets
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from api.accounts import CSRF_COOKIE, CSRF_HEADER, SESSION_COOKIE
from database import accounts, migrate, store, workspace
from main import app


FIELD = {'N': 90, 'P': 42, 'K': 43, 'temperature': 20.88, 'humidity': 82, 'ph': 6.5, 'rainfall': 203}
PASSWORD = 'A fictional account password 2718'


def sign_in(client, body):
    response = client.post('/api/auth/login', json=body)
    assert response.status_code == 200, response.text
    return response.json()


def create_account(client, email, role='farmer'):
    body = {'email': email, 'password': PASSWORD}
    response = client.post('/api/auth/register', json={**body, 'role': role})
    assert response.status_code == 201, response.text
    return body, response.json()['id']


def csrf(client):
    return {CSRF_HEADER: client.cookies[CSRF_COOKIE]}


def assert_snapshot(stored, returned):
    if isinstance(returned, dict):
        assert stored.keys() == returned.keys()
        for key, value in returned.items():
            assert_snapshot(stored[key], value)
    elif isinstance(returned, list):
        assert len(stored) == len(returned)
        for stored_item, returned_item in zip(stored, returned):
            assert_snapshot(stored_item, returned_item)
    elif isinstance(returned, float):
        # MySQL's JSON rendering may differ in the last floating-point digit.
        assert stored == pytest.approx(returned, rel=1e-15, abs=1e-15)
    else:
        assert stored == returned


def test_password_hashes_are_salted_and_compare_with_password():
    first = accounts.hash_password(PASSWORD)
    second = accounts.hash_password(PASSWORD)
    assert first.startswith('scrypt$1$') and first != second and PASSWORD not in first
    assert accounts.verify_password(PASSWORD, first)
    assert not accounts.verify_password('different password', second)


def test_public_registration_rejects_privileged_roles_and_redacts_password():
    client = TestClient(app)
    for role in ('administrator', 'extension_officer'):
        response = client.post('/api/auth/register', json={'email': 'demo@kyc.test', 'password': PASSWORD, 'role': role})
        assert response.status_code == 422
        assert PASSWORD not in response.text
    response = client.post('/api/auth/register', json={'email': 'invalid', 'password': PASSWORD, 'role': 'farmer'})
    assert response.status_code == 422 and PASSWORD not in response.text


def test_cookie_security_flags_and_login_origin(monkeypatch):
    token, csrf_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    login = Mock(return_value=({'id': 7, 'email': 'demo@kyc.test', 'role': 'farmer'}, token, csrf_token))
    monkeypatch.setattr(accounts, 'login', login)
    monkeypatch.setattr(accounts, 'rate_limit', lambda *args: None)
    body = {'email': 'demo@kyc.test', 'password': PASSWORD}
    client = TestClient(app, base_url='https://kyc.test')
    assert client.post('/api/auth/login', json=body, headers={'Origin': 'https://another.test'}).status_code == 403
    login.assert_not_called()

    response = client.post('/api/auth/login', json=body, headers={'Origin': 'https://kyc.test'})
    assert response.status_code == 200
    headers = response.headers.get_list('set-cookie')
    session_cookie = next(item for item in headers if item.startswith(SESSION_COOKIE))
    csrf_cookie = next(item for item in headers if item.startswith(CSRF_COOKIE))
    assert all('Secure' in item and 'SameSite=lax' in item for item in headers)
    assert 'HttpOnly' in session_cookie and 'HttpOnly' not in csrf_cookie
    assert token not in response.text and csrf_token not in response.text


def test_session_prediction_requires_csrf_and_does_not_leak_context(monkeypatch):
    token, csrf_token = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    monkeypatch.setattr(accounts, 'get_session', lambda supplied: (
        accounts.Session(7, 'demo@kyc.test', 'farmer', accounts.secret_hash(csrf_token))
        if supplied == token else None
    ))
    owners = []
    monkeypatch.setattr(store, 'save_prediction', lambda *args: owners.append(store.prediction_user.get()))
    client = TestClient(app)
    guest = TestClient(app)
    assert guest.post('/predict', json=FIELD).status_code == 200
    client.cookies.set(SESSION_COOKIE, token)
    client.cookies.set(CSRF_COOKIE, csrf_token)
    assert client.post('/api/field/predict', json=FIELD).status_code == 403
    assert client.post('/api/field/predict', json=FIELD, headers={CSRF_HEADER: 'x' * 43}).status_code == 403
    assert client.post('/api/field/predict', json=FIELD, headers=csrf(client)).status_code == 200
    assert guest.post('/api/field/predict', json=FIELD).status_code == 200
    assert owners == [None, 7, None]


def test_prediction_reports_revocation_during_inference(monkeypatch):
    csrf_token = secrets.token_urlsafe(32)
    session = accounts.Session(7, 'demo@kyc.test', 'farmer', accounts.secret_hash(csrf_token))
    monkeypatch.setattr(accounts, 'get_session', lambda _supplied: session)

    def revoked(*_args):
        raise store.RecordError(401, 'Prediction session revoked.')

    monkeypatch.setattr(store, 'save_prediction', revoked)
    client = TestClient(app)
    client.cookies.set(SESSION_COOKIE, secrets.token_urlsafe(32))
    client.cookies.set(CSRF_COOKIE, csrf_token)
    response = client.post('/api/field/predict', json=FIELD, headers=csrf(client))
    assert response.status_code == 401
    assert response.json()['detail'] == 'Prediction session revoked.'


def test_private_endpoints_enforce_session_and_role_before_querying(monkeypatch):
    client = TestClient(app)
    assert client.get('/api/history').status_code == 401
    assert client.get('/api/admin/users').status_code == 401
    session = accounts.Session(7, 'demo@kyc.test', 'home_gardener', b'none')
    monkeypatch.setattr(accounts, 'get_session', lambda _token: session)
    assert client.get('/api/admin/overview').status_code == 403
    assert client.get('/api/cases').status_code == 403
    assert client.get('/api/officers').status_code == 403


def test_profile_page_offset_matches_mysql_unsigned_range(monkeypatch):
    session = accounts.Session(7, 'demo@kyc.test', 'farmer', b'none')
    monkeypatch.setattr(accounts, 'get_session', lambda _token: session)
    read_profiles = Mock(return_value=[])
    monkeypatch.setattr(workspace, 'saved_profiles', read_profiles)
    client = TestClient(app)
    upper_limit = 2 ** 64 - 1

    valid = client.get('/api/profiles', params={'offset': upper_limit})
    assert valid.status_code == 200
    read_profiles.assert_called_once_with(7, None, 50, upper_limit)
    read_profiles.reset_mock()

    invalid = client.get('/api/profiles', params={'offset': upper_limit + 1})
    assert invalid.status_code == 422
    assert invalid.json()['detail'][0]['loc'] == ['query', 'offset']
    read_profiles.assert_not_called()


def test_completed_migrations_are_noops(monkeypatch):
    cur = Mock()
    cur.fetchall.return_value = [
        (version, sha256((store.ROOT / 'database' / filename).read_text(encoding='utf-8').encode()).hexdigest())
        for version, filename in migrate.MIGRATIONS
    ]
    assert migrate.apply(cur)['schema_version'] == 3
    assert [call.args[0].split()[0] for call in cur.execute.call_args_list] == ['CREATE', 'SELECT']


def assert_isolated_schema():
    expected = os.environ.get('KYC_DB_LIVE_TEST_NAME', '')
    assert expected.endswith('_test')
    assert store.settings()[1].get('KYC_DB_NAME') == expected


@pytest.mark.mysql_live
@pytest.mark.skipif(os.getenv('KYC_DB_LIVE_TEST') != '1', reason='Requires opt-in and explicit isolated MySQL schema')
def test_mysql_workspace_crud_consent_history_and_session_lifecycle():
    assert_isolated_schema()
    assert migrate.migrate()['schema_version'] == 3
    suffix = secrets.token_hex(8)
    guest, farmer, gardener, officer, admin = (TestClient(app, client=(f'testhost-{suffix}', 50000)) for _ in range(5))
    farmer_login, farmer_id = create_account(farmer, f'f{suffix}@kyc.test')
    _, gardener_id = create_account(gardener, f'g{suffix}@kyc.test', 'home_gardener')
    officer_login, officer_id = create_account(officer, f'o{suffix}@kyc.test', 'home_gardener')
    admin_login, admin_id = create_account(admin, f'a{suffix}@kyc.test')
    assert admin.get('/api/admin/users').status_code == 403
    assert accounts.promote_admin(admin_login['email'])['id'] == admin_id
    assert admin.get('/api/auth/me').status_code == 401
    assert sign_in(admin, admin_login)['role'] == 'administrator'
    assert admin.patch(
        f'/api/admin/users/{officer_id}', json={'role': 'extension_officer'}, headers=csrf(admin),
    ).json()['role'] == 'extension_officer'
    assert officer.get('/api/auth/me').status_code == 401
    assert sign_in(officer, officer_login)['role'] == 'extension_officer'
    assert admin.get('/api/admin/overview').json()['database']['plants'] == 77
    assert admin.patch(f'/api/admin/users/{admin_id}', json={'active': False}, headers=csrf(admin)).status_code == 403

    duplicate = guest.post('/api/auth/register', json={**farmer_login, 'role': 'farmer'})
    assert duplicate.status_code == 409 and PASSWORD not in duplicate.text
    assert farmer.get('/api/profile').json() is None
    assert farmer.post('/api/profile', json={'display_name': 'Demo farmer'}, headers=csrf(farmer)).status_code == 201
    assert farmer.patch('/api/profile', json={'location': 'Test plot'}, headers=csrf(farmer)).json()['location'] == 'Test plot'
    assert farmer.delete('/api/profile', headers=csrf(farmer)).status_code == 204
    assert farmer.get('/api/profile').json() is None

    field = farmer.post('/api/profiles', json={'module': 'field', 'name': 'Rice field', 'inputs': FIELD}, headers=csrf(farmer))
    assert field.status_code == 201, field.text
    field_id = field.json()['id']
    garden = gardener.post('/api/profiles', json={'module': 'garden', 'name': 'Home terrace', 'inputs': {}}, headers=csrf(gardener))
    assert garden.status_code == 201, garden.text
    garden_id = garden.json()['id']
    assert [record['id'] for record in farmer.get('/api/profiles?module=field').json()] == [field_id]
    assert gardener.get(f'/api/profiles/{field_id}').status_code == 404
    assert gardener.delete(f'/api/profiles/{field_id}', headers=csrf(gardener)).status_code == 404
    bad = farmer.patch(f'/api/profiles/{field_id}', json={'inputs': {**FIELD, 'temperature': 1000}}, headers=csrf(farmer))
    assert bad.status_code == 422, bad.text
    assert farmer.patch(f'/api/profiles/{field_id}', json={'name': 'Rice trial'}, headers=csrf(farmer)).json()['name'] == 'Rice trial'
    assert farmer.delete(f'/api/profiles/{field_id}', headers=csrf(farmer)).status_code == 204
    assert gardener.patch(f'/api/profiles/{garden_id}', json={'name': 'Tomato terrace'}, headers=csrf(gardener)).status_code == 200
    assert gardener.delete(f'/api/profiles/{garden_id}', headers=csrf(gardener)).status_code == 204

    feedback = gardener.post('/api/feedback', json={'subject': 'Test', 'message': 'Initial note'}, headers=csrf(gardener))
    assert feedback.status_code == 201
    feedback_id = feedback.json()['id']
    assert farmer.get(f'/api/feedback/{feedback_id}').status_code == 404
    assert gardener.patch(f'/api/feedback/{feedback_id}', json={'message': 'Edited'}, headers=csrf(gardener)).json()['message'] == 'Edited'
    assert gardener.delete(f'/api/feedback/{feedback_id}', headers=csrf(gardener)).status_code == 204

    recommendation = farmer.post('/api/field/predict', json=FIELD, headers=csrf(farmer))
    assert recommendation.status_code == 200, recommendation.text
    test_robustness = farmer.post('/api/field/robustness?trials=10', json=FIELD, headers=csrf(farmer))
    assert test_robustness.status_code == 200, test_robustness.text
    history = farmer.get('/api/history?module=field').json()
    assert [entry['action'] for entry in history] == ['robustness', 'predict']
    prediction_id = history[1]['id']
    assert gardener.get(f'/api/history/{prediction_id}').status_code == 404
    assert guest.get('/api/history').status_code == 401
    assert_snapshot(history[1]['result'], recommendation.json())
    assert officer.get('/api/cases').json() == []
    assert officer.get(f'/api/history/{prediction_id}').status_code == 404

    payload = {'prediction_id': prediction_id, 'label': 'Winter trial', 'notes': 'Initial notes'}
    assert gardener.post('/api/saved-predictions', json=payload, headers=csrf(gardener)).status_code == 404
    bookmark = farmer.post('/api/saved-predictions', json=payload, headers=csrf(farmer))
    assert bookmark.status_code == 201
    saved_id = bookmark.json()['id']
    assert farmer.patch(f'/api/saved-predictions/{saved_id}', json={'label': 'Updated'}, headers=csrf(farmer)).json()['label'] == 'Updated'
    assert farmer.delete(f'/api/saved-predictions/{saved_id}', headers=csrf(farmer)).status_code == 204
    assert farmer.get(f'/api/history/{prediction_id}').json()['result'] == history[1]['result']

    assert any(item['id'] == officer_id for item in farmer.get('/api/officers').json())
    share = farmer.post('/api/cases', json={'prediction_id': prediction_id, 'officer_id': officer_id}, headers=csrf(farmer))
    assert share.status_code == 201, share.text
    case_id = share.json()['id']
    assert gardener.get(f'/api/cases/{case_id}').status_code == 403
    assert admin.get(f'/api/cases/{case_id}').status_code == 403
    assert officer.get(f'/api/cases/{case_id}').json()['prediction']['inputs'] == FIELD
    note = officer.post(f'/api/cases/{case_id}/notes', json={'message': 'Recheck humidity'}, headers=csrf(officer))
    assert note.status_code == 201, note.text
    note_id = note.json()['id']
    assert farmer.get(f'/api/cases/{case_id}').json()['notes'][0]['id'] == note_id
    assert officer.patch(
        f'/api/cases/{case_id}/notes/{note_id}', json={'message': 'Recheck rainfall'}, headers=csrf(officer),
    ).json()['message'] == 'Recheck rainfall'
    assert officer.delete(f'/api/cases/{case_id}/notes/{note_id}', headers=csrf(officer)).status_code == 204
    assert farmer.delete(f'/api/history/{prediction_id}', headers=csrf(farmer)).status_code == 204
    assert farmer.get(f'/api/history/{prediction_id}').status_code == 404
    assert officer.get(f'/api/cases/{case_id}').status_code == 404
    with store.transaction() as cur:
        cur.execute('SELECT password_hash FROM users WHERE user_id=%s', (farmer_id,))
        assert cur.fetchone()[0].startswith('scrypt$1$')
        cur.execute(
            'SELECT COUNT(*) FROM prediction_history p JOIN recommendation_results r ON r.prediction_id=p.prediction_id '
            'WHERE p.prediction_id=%s',
            (prediction_id,),
        )
        assert cur.fetchone()[0] == 3
        cur.execute('SELECT top1_retention FROM robustness_results WHERE prediction_id=%s', (history[0]['id'],))
        assert cur.fetchone()[0] == history[0]['result']['top1_retention']
        cur.execute('SELECT COUNT(*) FROM sensitivity_results WHERE prediction_id=%s', (history[0]['id'],))
        assert cur.fetchone()[0] == 7
        cur.execute('UPDATE auth_sessions SET expires_at=UTC_TIMESTAMP() - INTERVAL 1 SECOND WHERE user_id=%s', (gardener_id,))
    assert gardener.get('/api/profile').status_code == 401
    stale_cookie = farmer.cookies[SESSION_COOKIE]
    assert farmer.post('/api/auth/logout', headers=csrf(farmer)).status_code == 204
    assert farmer.get('/api/auth/me').status_code == 401
    assert guest.get('/api/auth/me', headers={'Cookie': f'{SESSION_COOKIE}={stale_cookie}'}).status_code == 401
    author = store.prediction_user.set(farmer_id)
    token_hash = store.prediction_session_hash.set(accounts.secret_hash(stale_cookie))
    try:
        with pytest.raises(store.RecordError, match='Session expired or access changed'):
            store.save_prediction('field', 'predict', 'expired_session_trial', FIELD, recommendation.json())
    finally:
        store.prediction_session_hash.reset(token_hash)
        store.prediction_user.reset(author)


@pytest.mark.mysql_live
@pytest.mark.skipif(os.getenv('KYC_DB_LIVE_TEST') != '1', reason='Requires opt-in and explicit isolated MySQL schema')
def test_mysql_concurrent_rate_limit_and_prediction_transaction_rollback():
    assert_isolated_schema()
    unique = secrets.token_hex(8)
    email = f'rate{unique}@kyc.test'

    def attempt(_index):
        try:
            accounts.rate_limit('login', f'source-{unique}', email)
            return True
        except store.RecordError as exc:
            assert exc.status == 429
            return False

    with ThreadPoolExecutor(max_workers=4) as workers:
        assert sum(workers.map(attempt, range(10))) == 8
    model = f'rollback-{unique}'
    with pytest.raises(store.DatabaseError):
        store.save_prediction('field', 'robustness', model, {'trials': -1}, {'top1_retention': 1})
    with store.transaction() as cur:
        cur.execute('SELECT COUNT(*) FROM prediction_history WHERE model_name=%s', (model,))
        assert cur.fetchone()[0] == 0
