"""Garden recommendation endpoints and validated local model artifacts."""
import csv
import hashlib
import json
import pickle
from typing import Annotated

import sklearn
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import HTMLResponse

from database import store
from kyc_core import (
    DATA,
    FEATURES,
    ROOT,
    Garden,
    annotate_support,
    load_catalogue,
    recommend,
    record,
    robustness,
)


for required in (DATA, *(ROOT / 'models' / name for name in ('metadata.json', 'recommendation_pipeline.pkl', 'training_support.pkl'))):
    if not required.is_file():
        raise RuntimeError(f'Missing {required}. Restore the master catalogue and run .\\train.ps1 from the project root.')

META = json.loads((ROOT / 'models' / 'metadata.json').read_text())
if META['sklearn_version'] != sklearn.__version__:
    raise RuntimeError('scikit-learn version differs from training; install pinned dependencies or rerun notebooks.')
if META['dataset_sha256'] != hashlib.sha256(DATA.read_bytes()).hexdigest():
    raise RuntimeError('Catalogue changed; rerun all notebooks before serving.')
if META['features'] != FEATURES:
    raise RuntimeError('Feature schema changed; retrain.')
with open(ROOT / 'models' / 'recommendation_pipeline.pkl', 'rb') as stream:
    PIPELINE = pickle.load(stream)
with open(ROOT / 'models' / 'training_support.pkl', 'rb') as stream:
    SUPPORT = pickle.load(stream)
PLANTS = load_catalogue()
IMPORTANCE_PATH = ROOT / 'results' / 'feature_importance.csv'


def global_importance():
    if not IMPORTANCE_PATH.is_file():
        return []
    with IMPORTANCE_PATH.open(encoding='utf-8', newline='') as stream:
        return [
            {'feature': row['feature'], 'mean_ap_drop': float(row['mean_ap_drop']), 'std': float(row['std'])}
            for row in csv.DictReader(stream)
        ]

router = APIRouter()


def catalogue():
    return store.active_catalogue(PLANTS, META['dataset_sha256'])


@router.get('/health')
def health():
    return {'status': 'ok', 'plants': len(catalogue()), 'model': META['selected_model']}


@router.get('/', response_class=HTMLResponse)
def home():
    return (ROOT / 'web/garden.html').read_text(encoding='utf-8')


@router.get('/metadata')
def metadata():
    df = catalogue()
    return {
        **META,
        'plant_count': len(df),
        'categories': sorted(df.category.unique()),
        'global_feature_importance': global_importance(),
        'importance_meaning': 'Held-out average precision drop after shuffling a synthetic feature.',
        'warning': 'All recommendations are conditional; synthetic labels are not actual outcomes.',
    }


@router.get('/plants')
def plants(q: Annotated[str, Query(max_length=120)] = '', category: Annotated[str, Query(max_length=80)] = 'all'):
    df = catalogue()
    if category != 'all':
        df = df[df.category == category]
    if q:
        df = df[df[['common_name', 'scientific_name', 'plant_id']].apply(
            lambda col: col.str.contains(q, case=False, regex=False)
        ).any(axis=1)]
    return [record(row) for _, row in df[['plant_id', 'common_name', 'scientific_name', 'category', 'confidence']].iterrows()]


@router.get('/plants/{plant_id}')
def plant(plant_id: str):
    df = catalogue()
    df = df[df.plant_id == plant_id]
    if df.empty:
        raise HTTPException(404, 'Unknown plant ID')
    return record(df.iloc[0])


@router.post('/recommend')
def rank(garden: Garden, limit: int = Query(10, ge=1, le=77)):
    df = catalogue()
    if garden.category != 'all' and garden.category not in set(df.category):
        raise HTTPException(422, 'Unknown plant category')
    result = annotate_support(garden, df, PIPELINE, recommend(garden, df, PIPELINE, limit), SUPPORT)
    store.save_prediction(
        'garden', 'recommend', META['selected_model'],
        {**garden.model_dump(mode='json'), 'limit': limit}, result,
    )
    return result


@router.post('/robustness')
def stability(garden: Garden, trials: int = Query(100, ge=1, le=200)):
    df = catalogue()
    if garden.category != 'all' and garden.category not in set(df.category):
        raise HTTPException(422, 'Unknown plant category')
    result = robustness(garden, df, PIPELINE, trials)
    store.save_prediction(
        'garden', 'robustness', META['selected_model'],
        {**garden.model_dump(mode='json'), 'trials': trials}, result,
    )
    return result
