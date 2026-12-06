"""Research-only checks for the five garden model-selection candidates."""
from fastapi.testclient import TestClient
import numpy as np

from api.garden import PIPELINE, PLANTS, META
from kyc_core import Garden, ROOT, make_features
from main import app

client = TestClient(app)


def test_local_artifacts():
    import pickle
    x = make_features(Garden(), PLANTS)
    for name in ('logistic_regression', 'knn', 'decision_tree', 'random_forest', 'gradient_boosting'):
        with (ROOT / 'models' / f'{name}.pkl').open('rb') as stream:
            model = pickle.load(stream)
        scores = model.predict_proba(x)
        assert np.isfinite(scores).all()
        if name == META['selected_model']:
            np.testing.assert_allclose(scores, PIPELINE.predict_proba(x))
    assert client.get('/health').json()['status'] == 'ok'
