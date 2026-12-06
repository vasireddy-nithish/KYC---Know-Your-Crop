from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from main import app
from api.field import CropInput, META, MODEL_NAME
from field_crop.config import FEATURES

client=TestClient(app)
EXAMPLE={'N':90,'P':42,'K':43,'temperature':20.88,'humidity':82,'ph':6.5,'rainfall':203}

def test_pages_and_docs():
    for url, text in [('/', 'Grow with knowledge.'),('/field-crops','Field crop recommendation'),('/home-garden','Home Garden V3')]:
        r=client.get(url); assert r.status_code==200 and text in r.text
    paths=client.get('/openapi.json').json()['paths']
    assert {'/api/field/predict', '/api/field/robustness', '/api/garden/recommend'} <= paths.keys()
    schema=client.get('/openapi.json').json()['components']['schemas']['CropInput']['properties']
    assert 'model_name' not in schema
    assert client.get('/api/field/health').json()['loaded_models']==[MODEL_NAME]
    assert client.get('/assets/site.css').status_code==200
    assert client.get('/assets/field.js').status_code==200
    assert client.get('/assets/garden.js').status_code==200
    garden_page=client.get('/home-garden').text
    field_page=client.get('/field-crops').text
    field_script=client.get('/assets/field.js').text
    assert '/assets/site.css' in garden_page and '/assets/garden.js' in garden_page
    assert '/assets/site.css' in field_page and '/assets/field.js' in field_page
    assert 'id="field-form"' in field_page and 'id="robustness-form"' in field_page
    assert set(schema)==set(FEATURES)
    assert 'name="model_name"' not in field_page
    assert '/api/garden' in client.get('/assets/garden.js').text
    assert '/api/field/predict' in field_script and '/api/field/robustness' in field_script
    assert client.get('/health').json()['garden']['plants']==77
    assert len(client.get('/api/field/metadata').json()['classes'])==22

def test_field_prediction_uses_the_validation_selected_model():
    assert META['selected_model'] == MODEL_NAME
    assert [metric['model'] for metric in META['metrics'] if metric['selected']] == [MODEL_NAME]
    assert 'model_name' not in CropInput.model_fields

    r=client.post('/api/field/predict',json=EXAMPLE); assert r.status_code==200
    j=r.json(); assert j['recommended_crop']=='rice' and j['selected_model']==MODEL_NAME
    assert len(j['top_predictions'])==3 and all(0<=x['probability']<=100 for x in j['top_predictions'])
    assert client.post('/predict',json=EXAMPLE).json()==j

    # Legacy clients may still send the old selector; it is ignored and cannot
    # change the model used or the response.
    legacy_body=client.post('/api/field/predict',json={**EXAMPLE,'model_name':'naive_bayes'})
    legacy_query=client.post('/api/field/predict?model_name=naive_bayes',json=EXAMPLE)
    assert legacy_body.status_code==legacy_query.status_code==200
    assert legacy_body.json()==legacy_query.json()==j

def test_validation():
    assert client.post('/api/field/predict',json={**EXAMPLE,'humidity':101}).status_code==422
    assert client.post('/api/garden/recommend',json={'diameter_cm':5,'depth_cm':5,'volume_l':12}).status_code==422

def test_garden_endpoints():
    assert client.get('/api/garden/plants?q=tomato').json()
    assert client.get('/api/garden/plants/tomato').status_code==200
    assert client.get('/api/garden/metadata').json()['plant_count']==77
    assert client.post('/api/garden/robustness?trials=5',json={}).status_code==200

def test_parallel_requests():
    def field():
        with TestClient(app) as c: return c.post('/api/field/predict',json=EXAMPLE)
    def garden():
        with TestClient(app) as c: return c.post('/api/garden/recommend',json={})
    with ThreadPoolExecutor(max_workers=2) as pool:
        a,b=pool.submit(field),pool.submit(garden)
        a,b=a.result(),b.result()
    assert a.status_code==b.status_code==200
    assert a.json()['recommended_crop']=='rice' and b.json()['matches']
