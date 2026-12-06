"""Exercise field research outputs and the public API's measured diagnostics."""
import hashlib

from fastapi.testclient import TestClient
import pandas as pd
import pytest

from api.field import META, MODEL_NAME
from field_crop.config import DATA, FEATURES, RESULTS
from field_crop.train import candidates, validate_dataset
from main import app


client = TestClient(app)
EXAMPLE = {'N': 90, 'P': 42, 'K': 43, 'temperature': 20.88, 'humidity': 82, 'ph': 6.5, 'rainfall': 203}
UNUSUAL = {'N': 97, 'P': 8, 'K': 204, 'temperature': 30.335, 'humidity': 19.685,
           'ph': 5.414, 'rainfall': 73.558}
AMBIGUOUS = {'N': 98, 'P': 35, 'K': 18, 'temperature': 23.79746068, 'humidity': 74.82913698,
             'ph': 6.252797548, 'rainfall': 91.76337172}
ROBUSTNESS = '/api/field/robustness'


def test_classifier_comparison_reproduces_selection_and_heldout_counts():
    metrics = META['metrics']
    assert {row['model'] for row in metrics} == candidates().keys()
    winner = min(metrics, key=lambda row: (-row['cv_macro_f1_mean'], -row['validation_macro_f1'], row['model']))
    assert winner['model'] == MODEL_NAME
    assert (META['train_rows'], META['validation_rows'], META['test_rows']) == (1320, 440, 440)
    assert hashlib.sha256(DATA.read_bytes()).hexdigest() == META['dataset_sha256']
    confusion = pd.read_csv(RESULTS / 'field_crop_confusion_matrix.csv')
    assert confusion.groupby('model')['count'].sum().eq(META['test_rows']).all()
    assert confusion.groupby('model').size().eq(len(META['classes']) ** 2).all()
    folds = pd.read_csv(RESULTS / 'field_crop_cross_validation.csv')
    assert folds.groupby('model')['fold'].nunique().eq(META['cv_folds']).all()


def test_dataset_validation_rejects_duplicate_feature_vectors(tmp_path):
    data, checks = validate_dataset()
    assert (checks['rows'], checks['classes'], checks['duplicate_feature_vectors']) == (2200, 22, 0)
    data.loc[1, FEATURES] = data.loc[0, FEATURES]
    path = tmp_path / 'duplicate.csv'
    data.to_csv(path, index=False)
    with pytest.raises(ValueError, match="duplicate_feature_vectors': 1"):
        validate_dataset(path)


@pytest.mark.parametrize('feature,value', [('temperature', 1000), ('rainfall', 1_000_000), ('ph', -1), ('N', True)])
def test_physically_invalid_values_are_rejected(feature, value):
    response = client.post('/api/field/predict', json={**EXAMPLE, feature: value})
    assert response.status_code == 422
    assert response.json()['detail'][0]['loc'] == ['body', feature]


def test_nonfinite_measurements_return_validation_errors():
    response = client.post('/api/field/predict', json={**EXAMPLE, 'temperature': 'NaN'})
    assert response.status_code == 422
    assert response.json()['detail'][0]['type'] == 'finite_number'


def test_training_support_distinguishes_univariate_and_multivariate_drift():
    ordinary = client.post('/api/field/predict', json=EXAMPLE).json()['training_support']
    assert ordinary['status'] == 'supported'
    unfamiliar = client.post('/api/field/predict', json=UNUSUAL)
    assert unfamiliar.status_code == 200
    support = unfamiliar.json()['training_support']
    assert support['status'] == 'low_support' and support['unusual_combination']
    assert not support['outside_dataset_ranges']
    assert support['nearest_neighbor_distance'] > support['distance_threshold']
    assert unfamiliar.json()['warnings']

    plausible_but_outside = client.post('/api/field/predict', json={**EXAMPLE, 'rainfall': 400})
    assert plausible_but_outside.status_code == 200
    assert plausible_but_outside.json()['training_support']['outside_dataset_ranges'][0]['feature'] == 'rainfall'


def test_prediction_explanations_cover_all_features():
    result = client.post('/api/field/predict', json=EXAMPLE).json()
    explanations = result['local_explanation']['features']
    assert [row['feature'] for row in explanations] == FEATURES
    assert [row['original_value'] for row in explanations] == list(EXAMPLE.values())
    assert any(row['probability_delta_pp'] != 0 for row in explanations)
    assert result['top_predictions'][0]['crop'] == result['recommended_crop']
    assert 'model' in result['probability_label']
    assert [row['feature'] for row in META['global_feature_importance']] == FEATURES
    assert all(row['model_method'] for row in META['global_feature_importance'])


def test_seeded_robustness_measures_switches_and_persists_analysis(monkeypatch):
    stored = []
    monkeypatch.setattr('database.store.save_prediction', lambda *args: stored.append(args))
    url = f'{ROBUSTNESS}?trials=250&seed=42'
    response = client.post(url, json=AMBIGUOUS)
    assert response.status_code == 200
    result = response.json()
    assert result == client.post(url, json=AMBIGUOUS).json()
    assert result['stability'] == 'unstable' and result['warnings']
    assert 0 < result['top1_retention'] < .7
    assert result['switch_rate'] == pytest.approx(1 - result['top1_retention'])
    assert result['crop_switching_frequency'][result['baseline']['recommended_crop']] == result['top1_retention']
    assert sum(result['crop_switching_frequency'].values()) == pytest.approx(1)
    assert 0 <= result['top3_retention'] <= result['top3_overlap_mean'] <= 1
    assert result['probability_variation']['std'] > 0
    assert [row['feature'] for row in result['sensitivity']] == FEATURES
    assert stored[0][:3] == ('field', 'robustness', MODEL_NAME)
    assert stored[0][3]['seed'] == 42 and stored[0][3]['perturbations'] == result['perturbations']
    assert stored[0][4] == result


def test_individual_perturbation_respects_fixed_inputs_and_physical_limits():
    widths = dict.fromkeys(FEATURES, 0)
    widths['humidity'] = 2
    body = {**EXAMPLE, 'humidity': 100, 'perturbations': widths, 'mode': 'individual'}
    result = client.post(f'{ROBUSTNESS}?trials=20', json=body).json()
    assert result['mode'] == 'individual'
    for row in result['sensitivity']:
        if row['feature'] == 'humidity':
            assert row['low']['value'] == 98 and row['high']['value'] == 100
        else:
            assert row['low']['value'] == row['high']['value'] == EXAMPLE[row['feature']]
    simultaneous = client.post(f'{ROBUSTNESS}?trials=20', json={**body, 'mode': 'simultaneous'}).json()
    assert {**result, 'mode': 'simultaneous'} == simultaneous


@pytest.mark.parametrize('query,overrides', [
    ('?trials=501', {}), ('?seed=-1', {}), ('', {'rainfall': 999}), ('', {'ph': -1}), ('', {'unknown': 1}),
])
def test_robustness_validates_trial_limits_and_widths(query, overrides):
    response = client.post(ROBUSTNESS + query, json={**EXAMPLE, 'perturbations': overrides})
    assert response.status_code == 422


def test_unknown_perturbation_names_are_not_echoed_in_validation_errors():
    invalid_name = 'private-marker-not-for-error-responses'
    for width in (1, 'invalid'):
        response = client.post(ROBUSTNESS, json={**EXAMPLE, 'perturbations': {invalid_name: width}})
        assert response.status_code == 422
        assert invalid_name not in response.text
        assert response.json()['detail'][0]['loc'] == ['body', 'perturbations']
