from contextlib import contextmanager
from unittest.mock import Mock
import json
import os
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from database import store
from main import app
from api.garden import META, PLANTS

client = TestClient(app)
EXAMPLE = {'N':90,'P':42,'K':43,'temperature':20.88,'humidity':82,'ph':6.5,'rainfall':203}


def test_connector_import_on_ssl_build_without_legacy_protocol_constants(monkeypatch):
    import ssl
    names = ('PROTOCOL_TLSv1', 'PROTOCOL_TLSv1_1', 'PROTOCOL_TLSv1_2')
    for name in names:
        monkeypatch.delattr(ssl, name, raising=False)
    store._ensure_connector_tls_compatibility()
    assert all(getattr(ssl, name) == ssl.PROTOCOL_TLS_CLIENT for name in names)
    assert ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT).minimum_version >= ssl.TLSVersion.TLSv1_2
    import mysql.connector
    assert callable(mysql.connector.connect)


def test_connector_import_failure_is_reported_without_connection_details(monkeypatch):
    import builtins
    monkeypatch.setenv('KYC_DB_MODE', 'mysql')
    original_import = builtins.__import__

    def fail_connector_import(name, *args, **kwargs):
        if name == 'mysql.connector':
            raise AttributeError('ssl protocol constant unavailable')
        return original_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, '__import__', fail_connector_import)
    with pytest.raises(store.DatabaseError, match='could not be imported'):
        store.connect()


def test_settings_loads_project_root_env_and_process_overrides(tmp_path, monkeypatch):
    project = tmp_path / 'project'
    elsewhere = tmp_path / 'elsewhere'
    project.mkdir()
    elsewhere.mkdir()
    (project / '.env').write_text(
        'KYC_DB_MODE=mysql\nKYC_DB_NAME=kyc_test_db\nKYC_DB_USER=kyc_test_user\n',
        encoding='utf-8',
    )
    monkeypatch.setattr(store, 'ROOT', project)
    monkeypatch.chdir(elsewhere)
    for name in ('KYC_DB_MODE', 'KYC_DB_NAME', 'KYC_DB_USER'):
        monkeypatch.delenv(name, raising=False)
    mode, values = store.settings()
    assert mode == 'mysql'
    assert values['KYC_DB_NAME'] == 'kyc_test_db'
    assert values['KYC_DB_USER'] == 'kyc_test_user'

    monkeypatch.setenv('KYC_DB_NAME', 'process_override_db')
    assert store.settings()[1]['KYC_DB_NAME'] == 'process_override_db'


def test_offline_status():
    assert client.get('/api/database/health').json() == {'status':'disabled','mode':'off'}
    assert client.get('/health').json()['database']['status']=='disabled'


def test_transaction_closes_and_commits(monkeypatch):
    conn = Mock(); monkeypatch.setattr(store,'connect',lambda:conn)
    with store.transaction() as cur:
        assert cur is conn.cursor.return_value
    conn.commit.assert_called_once(); conn.rollback.assert_not_called(); conn.close.assert_called_once()
    conn.cursor.return_value.close.assert_called_once()


def test_transaction_rollback(monkeypatch):
    conn = Mock(); monkeypatch.setattr(store,'connect',lambda:conn)
    with pytest.raises(store.DatabaseError):
        with store.transaction():
            raise ValueError('private details must not leak')
    conn.rollback.assert_called_once(); conn.commit.assert_not_called(); conn.close.assert_called_once()


def fake_catalogue(monkeypatch, mutate=False):
    records=store.catalogue_records(PLANTS)
    if mutate: records[0]['temperature_min']=999
    cur=Mock(); cur.fetchone.return_value=(META['dataset_sha256'],len(records))
    cur.fetchall.return_value=[(p['plant_id'],p['common_name'],p['scientific_name'],p['category'],p['confidence'],json.dumps(p)) for p in records]
    @contextmanager
    def tx(): yield cur
    monkeypatch.setattr(store,'transaction',tx)
    monkeypatch.setenv('KYC_DB_MODE','mysql')
    return cur


def test_catalogue_mysql_roundtrip(monkeypatch):
    fake_catalogue(monkeypatch)
    pd.testing.assert_frame_equal(store.active_catalogue(PLANTS,META['dataset_sha256']),PLANTS,check_dtype=False)
    assert client.get('/api/garden/plants/tomato').status_code==200


def test_catalogue_drift_returns_503(monkeypatch):
    fake_catalogue(monkeypatch,mutate=True)
    assert client.get('/api/garden/plants').status_code==503


def test_history_uses_parameterized_sql(monkeypatch):
    cur=Mock()
    @contextmanager
    def tx(): yield cur
    monkeypatch.setattr(store,'transaction',tx); monkeypatch.setenv('KYC_DB_MODE','mysql')
    store.save_prediction('field','predict','random_forest',{'example':"O'Reilly"},{'result':'rice'})
    sql,params=cur.execute.call_args.args
    assert sql.count('%s')==5 and "O'Reilly" not in sql
    assert json.loads(params[3])=={'example':"O'Reilly"}


def test_both_api_modules_save(monkeypatch):
    calls=[]
    def record_save(*args):
        calls.append(args)
        return 'saved'
    monkeypatch.setattr(store, 'save_prediction', record_save)
    assert client.post('/api/field/predict',json=EXAMPLE).status_code==200
    assert client.post('/api/garden/recommend',json={}).status_code==200
    assert [(x[0],x[1]) for x in calls]==[('field','predict'),('garden','recommend')]
    assert calls[0][4]['recommended_crop']=='rice'
    for call in calls:
        store.dumps(call[3]); store.dumps(call[4])
    assert client.post('/api/field/predict',json={**EXAMPLE,'humidity':101}).status_code==422
    assert len(calls)==2


def test_database_failure_not_silently_ignored(monkeypatch):
    def unavailable():
        raise store.DatabaseError('MySQL unavailable')

    monkeypatch.setenv('KYC_DB_MODE', 'mysql')
    monkeypatch.setattr(store, 'connect', unavailable)
    for path, payload in [('/api/field/predict', EXAMPLE), ('/api/garden/recommend', {})]:
        response = client.post(path, json=payload)
        assert response.status_code == 200
        assert response.headers['X-History-Status'] == 'unavailable'
    assert client.get('/api/field/history').status_code == 503


def test_seed_preserves_history(monkeypatch):
    from database.__main__ import initialize
    cur=Mock()
    cur.fetchone.side_effect=[(1,), (0,), None, (0,), None]
    cur.fetchall.return_value=[]
    @contextmanager
    def tx(): yield cur
    monkeypatch.setattr(store,'transaction',tx)
    monkeypatch.setattr(store,'health',lambda:{'status':'connected'})
    assert initialize()['status']=='connected'
    operations=[c.args[0] for c in cur.execute.call_args_list]
    assert not any('DELETE FROM' in x or 'DROP TABLE' in x for x in operations)
    groups=cur.executemany.call_args_list
    assert [len(c.args[1]) for c in groups]==[77,2200,2]


def test_public_history_exposes_only_prediction_fields(monkeypatch):
    from datetime import datetime

    timestamp = datetime(2026, 1, 2, 12, 0)
    inputs = {**EXAMPLE, 'email': 'private-marker'}
    result = {'recommended_crop': 'rice', 'prediction_probability': 98, 'notes': 'private-marker'}
    cursor = Mock()
    cursor.fetchall.return_value = [(17, timestamp, json.dumps(inputs), json.dumps(result))]

    @contextmanager
    def transaction():
        yield cursor

    monkeypatch.setattr(store, 'transaction', transaction)
    response = client.get('/api/field/history')
    assert response.status_code == 200
    assert 'private-marker' not in response.text
    assert response.json()[0] == {
        'id': 17, 'created_at': '2026-01-02T12:00:00Z', 'inputs': EXAMPLE,
        'recommendation': 'rice', 'score': 98,
    }
    query, parameters = cursor.execute.call_args.args
    assert parameters == ('field', 'predict')
    assert 'ORDER BY created_at DESC, prediction_id DESC LIMIT 50' in query


@pytest.mark.mysql_live
@pytest.mark.skipif(os.getenv('KYC_DB_LIVE_TEST') != '1', reason='Requires explicit opt-in and a dedicated MySQL test database.')
def test_real_mysql(monkeypatch):
    from database.__main__ import initialize

    test_database = os.getenv('KYC_DB_LIVE_TEST_NAME', '')
    assert test_database.endswith('_test'), 'Set KYC_DB_LIVE_TEST_NAME to a disposable name ending in _test.'
    monkeypatch.setenv('KYC_DB_NAME', test_database)
    assert initialize() == initialize()
    assert store.health() == {'status': 'connected', 'mode': 'mysql', 'plants': 77, 'field_samples': 2200}
    assert client.get('/api/garden/plants/tomato').status_code == 200

    def count():
        with store.transaction() as cur:
            cur.execute('SELECT COUNT(*) FROM prediction_history')
            return cur.fetchone()[0]

    before = count()
    assert client.post('/api/field/predict', json=EXAMPLE).status_code == 200
    assert client.post('/api/garden/recommend', json={}).status_code == 200
    assert count() == before + 2

    field = client.get('/api/field/history').json()[0]
    garden = client.get('/api/garden/history').json()[0]
    assert field['recommendation'] == 'rice' and field['inputs'] == EXAMPLE
    assert garden['recommendation'] == 'Mint' and garden['inputs']['location'] == 'balcony'
    assert field['id'] != garden['id']
    assert client.delete('/api/field/history').status_code == 405
    assert count() == before + 2

    with pytest.raises(store.DatabaseError):
        with store.transaction() as cur:
            cur.execute('INSERT INTO prediction_history (module_name, action_name, model_name, inputs, result) VALUES (%s, %s, %s, %s, %s)',
                        ('field', 'predict', 'rollback_test', '{}', '{}'))
            raise ValueError('rollback after a successful insert')
    assert count() == before + 2
