from fastapi.testclient import TestClient
import pandas as pd
import numpy as np
from pydantic import ValidationError
from fastapi import APIRouter
import pytest
from kyc_core import Garden, DATA, ROOT, FEATURES, load_catalogue, make_features, hard_fail, synthetic_labels, recommend, robustness
from api.field import router as field_router
from api.garden import PIPELINE, PLANTS, router as garden_router
from main import app
client=TestClient(app)
def test_catalogue():
    assert len(PLANTS)==77 and PLANTS.plant_id.is_unique
    assert len(pd.read_csv(DATA).columns)==53
    assert PLANTS.confidence.eq('low').all()

def test_router_architecture_and_legacy_module_exports():
    from database.store import DatabaseError
    import backend.api as legacy_garden
    import field_crop.backend.main as legacy_field

    assert isinstance(garden_router, APIRouter)
    assert isinstance(field_router, APIRouter)
    assert DatabaseError in app.exception_handlers
    assert legacy_garden.router is garden_router
    assert legacy_field.router is field_router
    assert not hasattr(legacy_garden, 'app')
    assert not hasattr(legacy_field, 'app')
def test_profile_split():
    d=pd.read_csv(ROOT/'datasets/training_data.csv')
    assert len(d)==34650 and d.groupby('profile_id').split.nunique().max()==1
    assert d.label_source.eq('synthetic_rule_teacher').all()
def test_pipeline_schema():
    x=make_features(Garden(),PLANTS)
    assert list(x)==FEATURES and list(PIPELINE.feature_names_in_)==FEATURES
    pred=PIPELINE.predict_proba(x)
    assert np.isfinite(pred).all() and np.allclose(pred.sum(axis=1),1)
def test_geometry():
    with pytest.raises(ValidationError): Garden(diameter_cm=5,depth_cm=5,volume_l=12)
    assert client.post('/api/garden/recommend',json={'diameter_cm':5,'depth_cm':5,'volume_l':12}).status_code==422


@pytest.mark.parametrize('path', ['/api/garden/recommend', '/api/garden/robustness?trials=1'])
@pytest.mark.parametrize('field', ['temperature_c', 'month'])
def test_garden_rejects_booleans_for_numeric_inputs(path, field):
    response = client.post(path, json={field: True})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', field]


def test_feasibility_and_safety():
    g=Garden(); result=recommend(g,PLANTS,PIPELINE,77)
    assert result['matches'] and all(r['status']=='conditional' for r in result['matches'])
    ids=set(r['plant_id'] for r in result['matches']); fail=hard_fail(make_features(g,PLANTS)).any(axis=1)
    assert ids.isdisjoint(set(PLANTS.loc[fail,'plant_id']))
    child=recommend(Garden(child_safe_only=True),PLANTS,PIPELINE,77)
    assert not child['matches']
    pet=recommend(Garden(location='indoor',sunlight_hours=0,pet_safe_only=True),PLANTS,PIPELINE,77)
    for r in pet['matches']: assert PLANTS.loc[PLANTS.plant_id==r['plant_id'],'toxicity_pets'].iloc[0]=='non_toxic_cats_dogs'
def test_indirect_light():
    p=PLANTS[PLANTS.plant_id=='spider_plant']; x=make_features(Garden(location='indoor',sunlight_hours=0,indirect_light=True),p)
    assert np.isnan(x.light_margin_hours.iloc[0]) and x.light_type_match.iloc[0]==1
    x=make_features(Garden(location='indoor',sunlight_hours=0,indirect_light=False),p)
    assert x.light_type_match.iloc[0]==0
def test_apis():
    assert client.get('/').status_code==200
    assert 'Home Garden V3' in client.get('/home-garden').text
    assert client.get('/api/garden/metadata').json()['plant_count']==77
    assert client.get('/api/garden/plants?q=tomato').json()
    assert client.get('/api/garden/plants/tomato').status_code==200
    assert client.get('/api/garden/plants/not-a-plant').status_code==404
    r=client.post('/api/garden/recommend',json={'category':'vegetable'}); assert r.status_code==200
    assert all('training_support_distance' in x and 'outside_synthetic_support' in x for x in r.json()['matches'])
    assert client.post('/api/garden/recommend',json={'category':'nonsense'}).status_code==422
def test_robustness():
    r=client.post('/api/garden/robustness?trials=5',json={'category':'vegetable'}); assert r.status_code==200
    j=r.json(); assert j['valid_trials']+j['invalid_geometry_trials']==5
    assert 0<=j['top1_retention']<=1
    assert j==client.post('/api/garden/robustness?trials=5',json={'category':'vegetable'}).json()

def test_model_comparison_paths_are_separate():
    import json
    from field_crop.train import COMPARISON_PATH
    assert COMPARISON_PATH == ROOT / 'results' / 'field_crop_model_comparison.csv'
    for path in [*sorted((ROOT / 'notebooks').glob('*.ipynb'))]:
        notebook = json.loads(path.read_text())
        code = '\n'.join(''.join(cell.get('source', [])) for cell in notebook['cells'] if cell['cell_type'] == 'code')
        assert "ROOT/'results/model_comparison.csv'" not in code
        if "comparison.to_csv(" in code:
            assert "ROOT/'results/garden_model_comparison.csv'" in code

def test_initialization_and_missing_ph(tmp_path):
    from kyc_core import initialize_directories
    initialize_directories(tmp_path)
    data = tmp_path / 'datasets' / 'plants_master.csv'
    data.write_text('keep')
    initialize_directories(tmp_path)
    assert data.read_text() == 'keep'
    assert make_features(Garden(ph=None), PLANTS).ph_margin.isna().all()

def test_invalid_catalogue_and_exact_duplicates(tmp_path):
    data = pd.read_csv(DATA, dtype=str, keep_default_na=False)
    filename = tmp_path / 'catalogue.csv'
    pd.concat([data, data.iloc[:1]]).to_csv(filename, index=False)
    assert len(load_catalogue(filename)) == len(data)
    data.loc[0, 'ph_min'] = 'invalid'
    data.to_csv(filename, index=False)
    with pytest.raises(ValueError, match='ph_min'):
        load_catalogue(filename)

def test_extreme_conditions_and_rank_order():
    result = client.post('/api/garden/recommend', json={'temperature_c':55, 'ph':0}).json()
    scores = [row['score'] for row in result['matches']]
    assert scores == sorted(scores, reverse=True)
    assert all(any('temperature' in w for w in row['warnings']) for row in result['matches'])
