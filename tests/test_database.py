from contextlib import contextmanager
from unittest.mock import Mock
import json
import os
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from database import store
from main import app
from backend.api import PLANTS, META

client = TestClient(app)
EXAMPLE = {'N':90,'P':42,'K':43,'temperature':20.88,'humidity':82,'ph':6.5,'rainfall':203}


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
    store.save_prediction('field','predict','naive_bayes',{'example':"O'Reilly"},{'result':'rice'})
    sql,params=cur.execute.call_args.args
    assert sql.count('%s')==5 and "O'Reilly" not in sql
    assert json.loads(params[3])=={'example':"O'Reilly"}


def test_both_api_modules_save(monkeypatch):
    calls=[]
    monkeypatch.setattr(store,'save_prediction',lambda *args:calls.append(args))
    assert client.post('/api/field/predict',json=EXAMPLE).status_code==200
    assert client.post('/api/garden/recommend',json={}).status_code==200
    assert client.post('/api/garden/robustness?trials=2',json={}).status_code==200
    assert [(x[0],x[1]) for x in calls]==[('field','predict'),('garden','recommend'),('garden','robustness')]
    assert calls[0][4]['recommended_crop']=='rice'
    for call in calls:
        store.dumps(call[3]); store.dumps(call[4])
    assert client.post('/api/field/predict',json={**EXAMPLE,'humidity':101}).status_code==422
    assert len(calls)==3


def test_database_failure_not_silently_ignored(monkeypatch):
    def fail(*args): raise store.DatabaseError('MySQL unavailable')
    monkeypatch.setattr(store,'save_prediction',fail)
    assert client.post('/api/field/predict',json=EXAMPLE).status_code==503
    assert client.post('/api/garden/recommend',json={}).status_code==503


def test_seed_preserves_history(monkeypatch):
    from database.__main__ import initialize
    cur=Mock()
    @contextmanager
    def tx(): yield cur
    monkeypatch.setattr(store,'transaction',tx)
    monkeypatch.setattr(store,'health',lambda:{'status':'connected'})
    assert initialize()['status']=='connected'
    operations=[c.args[0] for c in cur.execute.call_args_list]
    assert not any('DELETE FROM prediction_history' in x for x in operations)
    groups=cur.executemany.call_args_list
    assert [len(c.args[1]) for c in groups]==[77,2200,2]


@pytest.mark.mysql_live
@pytest.mark.skipif(os.getenv('KYC_DB_LIVE_TEST')!='1',reason='Requires a configured live MySQL server; opt in to writing three test predictions.')
def test_real_mysql():
    assert store.health()['status']=='connected'
    def count():
        with store.transaction() as cur:
            cur.execute('SELECT COUNT(*) FROM prediction_history')
            return cur.fetchone()[0]
    before=count()
    assert client.post('/api/field/predict',json=EXAMPLE).status_code==200
    assert client.post('/api/garden/recommend',json={}).status_code==200
    assert client.post('/api/garden/robustness?trials=2',json={}).status_code==200
    assert count()>=before+3
