"""Evaluate seven classifiers, select by validation, and rebuild serving artifacts."""
import hashlib
import json
import pickle
import platform
from time import perf_counter

import numpy as np
import pandas as pd
import sklearn
from sklearn.base import clone
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from field_crop.analysis import (
    CONFIDENCE_LIMITS, DISTANCE_QUANTILE, SUPPORT_METHOD, fit_support, perturbation_config,
    robustness, support_distances,
)
from field_crop.config import (
    ARTIFACT_VERSION, COMPARISON_PATH, DATA, FEATURES, MODEL_DIR, MODEL_FILE,
    PHYSICAL_RANGES, RESULTS, SEED, physical_ranges,
)


def validate_dataset(path=DATA):
    """Reject anomalies before splitting, including identical measurement vectors."""
    frame = pd.read_csv(path)
    if frame.columns.tolist() != [*FEATURES, 'label']:
        raise ValueError('The field dataset does not match the eight expected columns.')
    numeric = frame[FEATURES].apply(pd.to_numeric, errors='coerce')
    lower, upper = np.asarray(list(PHYSICAL_RANGES.values())).T
    invalid = ~np.isfinite(numeric) | numeric.lt(lower) | numeric.gt(upper)
    missing_labels = frame['label'].isna() | frame['label'].astype(str).str.strip().eq('')
    quality = {
        'rows': len(frame), 'classes': int(frame['label'].nunique()),
        'missing_values': int(frame.isna().sum().sum()), 'invalid_labels': int(missing_labels.sum()),
        'duplicate_rows': int(frame.duplicated().sum()),
        'duplicate_feature_vectors': int(numeric.duplicated().sum()),
        'invalid_measurements': int(invalid.sum().sum()),
    }
    if (quality['rows'], quality['classes']) != (2200, 22) or any(
        quality[key] for key in ['missing_values', 'invalid_labels', 'duplicate_rows',
                                 'duplicate_feature_vectors', 'invalid_measurements']
    ):
        raise ValueError(f'The field dataset failed integrity checks: {quality}')
    if not frame['label'].value_counts().eq(100).all():
        raise ValueError('Expected the supplied balanced dataset: 100 rows for each crop.')
    return frame, quality


def candidates():
    """Use fixed hyperparameters and fit preprocessing inside each split."""
    return {
        'random_forest': RandomForestClassifier(n_estimators=100, random_state=SEED),
        'decision_tree': DecisionTreeClassifier(random_state=SEED),
        'logistic_regression': make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=SEED)),
        'knn': make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=5)),
        'svm': CalibratedClassifierCV(
            make_pipeline(StandardScaler(), SVC(C=2, random_state=SEED)),
            cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=SEED),
        ),
        'gaussian_naive_bayes': GaussianNB(),
        'gradient_boosting': GradientBoostingClassifier(n_estimators=60, random_state=SEED),
    }


def scores(actual, predicted):
    return {
        'accuracy': float(accuracy_score(actual, predicted)),
        'macro_precision': float(precision_score(actual, predicted, average='macro', zero_division=0)),
        'macro_recall': float(recall_score(actual, predicted, average='macro', zero_division=0)),
        'macro_f1': float(f1_score(actual, predicted, average='macro', zero_division=0)),
        'weighted_f1': float(f1_score(actual, predicted, average='weighted', zero_division=0)),
    }


def evaluate_validation(models, training, train_labels, validation, validation_labels):
    folds = list(StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED).split(training, train_labels))
    metrics, fold_results = [], []
    for name, candidate in models.items():
        print(f'Evaluating {name}', flush=True)
        for number, (fit_indices, score_indices) in enumerate(folds, 1):
            model = clone(candidate)
            started = perf_counter()
            model.fit(training.iloc[fit_indices], train_labels.iloc[fit_indices])
            fit_time = perf_counter() - started
            started = perf_counter()
            predictions = model.predict(training.iloc[score_indices])
            prediction_time = perf_counter() - started
            fold_results.append({
                'model': name, 'fold': number, **scores(train_labels.iloc[score_indices], predictions),
                'training_seconds': fit_time, 'prediction_seconds': prediction_time,
            })
        last_folds = fold_results[-len(folds):]
        cv_scores = [fold['macro_f1'] for fold in last_folds]
        model = clone(candidate).fit(training, train_labels)
        validation_scores = scores(validation_labels, model.predict(validation))
        metrics.append({
            'model': name, 'cv_macro_f1_mean': float(np.mean(cv_scores)),
            'cv_macro_f1_std': float(np.std(cv_scores)),
            **{f'validation_{key}': value for key, value in validation_scores.items()},
        })
    metrics.sort(key=lambda row: (-row['cv_macro_f1_mean'], -row['validation_macro_f1'], row['model']))
    return metrics, fold_results


def evaluate_test(models, metrics, development, development_labels, test, test_labels, classes):
    confusion_rows = []
    for index, row in enumerate(metrics):
        name = row['model']
        model = clone(models[name])
        started = perf_counter()
        model.fit(development, development_labels)
        row['training_seconds'] = perf_counter() - started
        started = perf_counter()
        predicted = model.predict(test)
        row['prediction_seconds'] = perf_counter() - started
        started = perf_counter()
        model.predict_proba(test)
        row['probability_seconds'] = perf_counter() - started
        row.update({f'test_{key}': value for key, value in scores(test_labels, predicted).items()})
        row['selected'] = index == 0
        matrix = confusion_matrix(test_labels, predicted, labels=classes)
        confusion_rows.extend(
            {'model': name, 'actual_crop': actual, 'predicted_crop': prediction, 'count': int(matrix[i, j])}
            for i, actual in enumerate(classes) for j, prediction in enumerate(classes)
        )
        if row['selected']:
            selected_model, selected_matrix = model, matrix
    return selected_model, selected_matrix, confusion_rows


def global_importance(model, development, development_labels, test, test_labels):
    permutation = permutation_importance(model, test, test_labels, scoring='f1_macro', n_repeats=12, random_state=SEED)
    estimator = model[-1] if isinstance(model, Pipeline) else model
    if hasattr(estimator, 'feature_importances_'):
        native, method = estimator.feature_importances_, 'Impurity decrease across tree splits'
    elif hasattr(estimator, 'coef_'):
        native, method = np.abs(estimator.coef_).mean(axis=0), 'Mean absolute coefficient on standardized features'
    elif isinstance(estimator, GaussianNB):
        mean = np.average(estimator.theta_, axis=0, weights=estimator.class_prior_)
        between = np.average((estimator.theta_ - mean) ** 2, axis=0, weights=estimator.class_prior_)
        within = np.average(estimator.var_, axis=0, weights=estimator.class_prior_)
        native = np.sqrt(between / within)
        method = 'Gaussian class-mean separation divided by pooled within-class standard deviation'
    else:
        baseline = f1_score(test_labels, model.predict(test), average='macro')
        native = [
            baseline - f1_score(test_labels, clone(model).fit(development.drop(columns=feature), development_labels)
                                .predict(test.drop(columns=feature)), average='macro')
            for feature in FEATURES
        ]
        method = 'Held-out macro F1 decrease after refitting with the feature removed'
    return [
        {'feature': feature, 'model_importance': float(native[i]), 'model_method': method,
         'permutation_mean': float(permutation.importances_mean[i]),
         'permutation_std': float(permutation.importances_std[i])}
        for i, feature in enumerate(FEATURES)
    ]


def support_evaluation(support, training, validation_distances, test):
    # Preserve observed univariate values while breaking feature relationships.
    random = np.random.default_rng(SEED)
    synthetic = pd.DataFrame({feature: random.choice(training[feature], size=len(test)) for feature in FEATURES})
    holdout_distances = support_distances(support, test)
    synthetic_distances = support_distances(support, synthetic)
    threshold = support['threshold']
    split_distances = {'validation': validation_distances, 'holdout': holdout_distances,
                       'synthetic_in_range': synthetic_distances}
    rows = [
        {'group': group, 'distance': float(distance), 'over_threshold': bool(distance > threshold)}
        for group, distances in split_distances.items() for distance in distances
    ]
    pd.DataFrame(rows).to_csv(RESULTS / 'field_crop_training_support.csv', index=False)
    metadata = {
        'method': SUPPORT_METHOD, 'threshold': threshold, 'calibration_quantile': DISTANCE_QUANTILE,
        'reference_rows': len(training),
        'distance_flag_rates': {group: float(np.mean(distances > threshold)) for group, distances in split_distances.items()},
        'observed_ranges': {
            feature: {'minimum': float(support['minimum'][index]), 'maximum': float(support['maximum'][index])}
            for index, feature in enumerate(FEATURES)
        },
        'limitations': 'Synthetic examples test unusual combinations and do not establish real-world detection accuracy.',
    }
    return metadata, holdout_distances, synthetic_distances, synthetic


def write_examples(model, support, selected_model, validation, synthetic, synthetic_distances, config):
    probabilities = np.sort(model.predict_proba(validation), axis=1)
    examples = {
        'dataset_rice_example': {'N': 90, 'P': 42, 'K': 43, 'temperature': 20.88, 'humidity': 82, 'ph': 6.5, 'rainfall': 203},
        'lowest_validation_margin': validation.iloc[np.argmin(probabilities[:, -1] - probabilities[:, -2])].to_dict(),
        'unusual_in_range_example': synthetic.iloc[np.argmax(synthetic_distances)].to_dict(),
    }
    analyses = {
        name: {'inputs': values, **robustness(model, support, selected_model, values, config['default_half_widths'],
                                           trials=250, seed=SEED, mode='simultaneous')}
        for name, values in examples.items()
    }
    (RESULTS / 'field_crop_robustness.json').write_text(json.dumps(analyses, indent=2, allow_nan=False), encoding='utf-8')
    sensitivity = [
        {'case': name, 'feature': row['feature'], 'test_value': point['value'],
         'top_crop': point['recommended_crop'], 'training_support': point['training_support'],
         'baseline_crop_probability': point['baseline_crop_probability'], 'probability_range_pp': row['probability_range_pp']}
        for name, analysis in analyses.items() for row in analysis['sensitivity'] for point in row['measurements']
    ]
    pd.DataFrame(sensitivity).to_csv(RESULTS / 'field_crop_sensitivity.csv', index=False)
    return analyses


def replace_file(path, content):
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_bytes(content)
    temporary.replace(path)


def train():
    from field_crop import reporting

    dataset, quality = validate_dataset()
    development, test = train_test_split(dataset, test_size=.2, random_state=SEED, stratify=dataset['label'])
    training, validation = train_test_split(development, test_size=.25, random_state=SEED, stratify=development['label'])
    classes = sorted(dataset['label'].unique())
    models = candidates()
    metrics, folds = evaluate_validation(models, training[FEATURES], training['label'], validation[FEATURES], validation['label'])
    # Selection is fixed before any held-out test prediction is made.
    selected_name = metrics[0]['model']
    model, matrix, confusion_rows = evaluate_test(
        models, metrics, development[FEATURES], development['label'], test[FEATURES], test['label'], classes,
    )
    support, validation_distances = fit_support(training[FEATURES], validation[FEATURES])
    config = perturbation_config(training[FEATURES])
    importance = global_importance(model, development[FEATURES], development['label'], test[FEATURES], test['label'])
    RESULTS.mkdir(exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    support_meta, holdout_distances, synthetic_distances, synthetic = support_evaluation(
        support, training[FEATURES], validation_distances, test[FEATURES],
    )
    example_reports = write_examples(model, support, selected_name, validation[FEATURES], synthetic, synthetic_distances, config)
    pd.DataFrame([quality]).to_csv(RESULTS / 'field_crop_data_quality.csv', index=False)
    pd.DataFrame(metrics).to_csv(COMPARISON_PATH, index=False)
    pd.DataFrame(folds).to_csv(RESULTS / 'field_crop_cross_validation.csv', index=False)
    pd.DataFrame(confusion_rows).to_csv(RESULTS / 'field_crop_confusion_matrix.csv', index=False)
    pd.DataFrame(importance).to_csv(RESULTS / 'field_crop_feature_importance.csv', index=False)
    reporting.eda(dataset)
    reporting.plot_comparison(metrics)
    reporting.plot_confusion(matrix, classes, selected_name)
    reporting.plot_importance(importance)
    reporting.explain_examples(example_reports)
    reporting.plot_support(holdout_distances, synthetic_distances, support['threshold'])
    reporting.plot_robustness(example_reports)

    bundle = pickle.dumps({'model': model, 'support': support}, protocol=4)
    restored = pickle.loads(bundle)
    np.testing.assert_array_equal(model.predict(test[FEATURES]), restored['model'].predict(test[FEATURES]))
    np.testing.assert_allclose(model.predict_proba(test[FEATURES]), restored['model'].predict_proba(test[FEATURES]))
    np.testing.assert_allclose(holdout_distances, support_distances(restored['support'], test[FEATURES]))
    metadata = {
        'artifact_version': ARTIFACT_VERSION, 'model_file': MODEL_FILE, 'model_sha256': hashlib.sha256(bundle).hexdigest(),
        'selected_model': selected_name, 'sklearn_version': sklearn.__version__, 'python_version': platform.python_version(),
        'features': FEATURES, 'dataset_sha256': hashlib.sha256(DATA.read_bytes()).hexdigest(), 'rows': len(dataset),
        'classes': classes, 'data_quality': quality, 'random_seed': SEED, 'cv_folds': 5,
        'train_rows': len(training), 'validation_rows': len(validation), 'test_rows': len(test),
        'serving_train_rows': len(development), 'metrics': metrics, 'global_feature_importance': importance,
        'physical_ranges': physical_ranges(), 'training_support': support_meta, 'perturbation': config,
        'low_score_warning_thresholds': CONFIDENCE_LIMITS,
        'selection_rule': 'Highest training CV macro F1, then validation macro F1, then model identifier.',
        'limitations': (
            'Evaluation uses held-out rows from the supplied dataset. Independent farm outcomes and geographic transfer '
            'have not been validated. Model class probabilities do not estimate crop survival or yield.'
        ),
    }
    replace_file(MODEL_DIR / MODEL_FILE, bundle)
    replace_file(MODEL_DIR / 'metadata.json', json.dumps(metadata, indent=2, allow_nan=False).encode('utf-8'))
    print(pd.DataFrame(metrics)[['model', 'cv_macro_f1_mean', 'validation_macro_f1', 'test_accuracy', 'test_macro_f1']].to_string(index=False))
    print(f'Selected {selected_name}. Outputs are in {RESULTS.name} and {MODEL_DIR.relative_to(DATA.parent.parent)}.', flush=True)
    return metadata


if __name__ == '__main__':
    train()
