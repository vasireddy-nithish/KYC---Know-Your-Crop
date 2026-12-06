"""Training support, counterfactual explanations and field sensitivity."""
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from field_crop.config import FEATURES, FEATURE_NAMES, PHYSICAL_RANGES


DISTANCE_QUANTILE = .95
NEIGHBORS = 5
SUPPORT_METHOD = 'Mean Euclidean distance to five neighbors after training-only standardization.'
PROBABILITY_LABEL = 'Estimated class probability from the model, expressed as a percent.'
CONFIDENCE_LIMITS = {'top_probability': .5, 'top_two_margin': .1}
STABILITY_LIMITS = {'stable_at_least': .90, 'sensitive_at_least': .70}
LOCAL_METHOD = (
    'For each feature, hold the other inputs fixed and substitute its training median. '
    'The signed difference is the original crop score minus the replacement score. '
    'A positive value means the entered measurement raised this model score in that comparison. '
    'These comparisons depend on the chosen reference and do not establish causal effects.'
)


def fit_support(training, validation):
    """Fit the distance model on training and derive its threshold on validation."""
    scaler = StandardScaler().fit(training)
    estimator = NearestNeighbors(n_neighbors=NEIGHBORS).fit(scaler.transform(training))
    support = {
        'scaler': scaler,
        'estimator': estimator,
        'minimum': training.min().to_numpy(),
        'maximum': training.max().to_numpy(),
        'median': training.median().to_numpy(),
    }
    distances = support_distances(support, validation)
    support['threshold'] = float(np.quantile(distances, DISTANCE_QUANTILE))
    return support, distances


def support_distances(support, frame):
    scaled = support['scaler'].transform(frame)
    return support['estimator'].kneighbors(scaled, return_distance=True)[0].mean(axis=1)


def assess_support(support, frame):
    distances = support_distances(support, frame)
    values = frame.to_numpy()
    limits_crossed = (values < support['minimum']) | (values > support['maximum'])
    rows = []
    for row, distance, crossed in zip(values, distances, limits_crossed):
        outside_ranges = [
            {'feature': FEATURES[index], 'value': float(row[index]),
             'minimum': float(support['minimum'][index]), 'maximum': float(support['maximum'][index])}
            for index in np.flatnonzero(crossed)
        ]
        outlying = bool(distance > support['threshold'])
        rows.append({
            'status': 'low_support' if outside_ranges or outlying else 'supported',
            'outside_dataset_ranges': outside_ranges,
            'unusual_combination': outlying,
            'nearest_neighbor_distance': round(float(distance), 6),
            'distance_threshold': round(support['threshold'], 6),
        })
    return rows


def perturbation_config(training):
    central_width = training.quantile(.95) - training.quantile(.05)
    return {
        'default_half_widths': (central_width * .05).round(3).to_dict(),
        'max_half_widths': (central_width * .25).round(3).to_dict(),
        'description': (
            'Default half-widths are 5% of the training 5th–95th percentile span; '
            'the maximum is 25%. These are dataset-based stress scenarios, '
            'and measurement uncertainty varies by instrument and location. '
            'Samples are uniform within each interval after intersecting it with the application limits.'
        ),
        'stability_retention_thresholds': STABILITY_LIMITS,
    }


def frame_for(values):
    return pd.DataFrame([[values[feature] for feature in FEATURES]], columns=FEATURES)


def ordered_indices(probabilities):
    return np.argsort(-probabilities, axis=1, kind='stable')[:, :3]


def ranked_predictions(classes, probabilities, indices):
    return [
        {'crop': str(classes[index]), 'probability': round(float(probabilities[index] * 100), 2)}
        for index in indices
    ]


def local_explanation(model, support, frame, winning_index, original_probability):
    # Remove floating-point noise from calculated reference measurements before scoring them.
    references = np.around(support['median'], decimals=12)
    rows = np.repeat(frame.to_numpy(), len(FEATURES), axis=0)
    np.fill_diagonal(rows, references)
    replacements = pd.DataFrame(rows, columns=FEATURES)
    altered = model.predict_proba(replacements)[:, winning_index]
    replacement_support = assess_support(support, replacements)
    return {
        'method': LOCAL_METHOD,
        'features': [
            {'feature': feature, 'original_value': float(frame.iloc[0, index]),
             'reference_value': float(references[index]),
             'probability_delta_pp': round(float((original_probability - altered[index]) * 100), 3),
             'reference_support': replacement_support[index]['status']}
            for index, feature in enumerate(FEATURES)
        ],
    }


def prediction(model, support, selected_model, values):
    frame = frame_for(values)
    probabilities = model.predict_proba(frame)
    indices = ordered_indices(probabilities)[0]
    row = probabilities[0]
    top = ranked_predictions(model.classes_, row, indices)
    diagnostics = assess_support(support, frame)[0]
    warnings = []
    if diagnostics['outside_dataset_ranges']:
        fields = [FEATURE_NAMES[item['feature']] for item in diagnostics['outside_dataset_ranges']]
        warnings.append(f"Outside observed training ranges for {', '.join(fields)}. Treat this recommendation as exploratory.")
    if diagnostics['unusual_combination']:
        warnings.append('The measurements are far from nearby training examples. Treat this recommendation as exploratory.')
    if row[indices[0]] < CONFIDENCE_LIMITS['top_probability'] or (
        row[indices[0]] - row[indices[1]] < CONFIDENCE_LIMITS['top_two_margin']
    ):
        warnings.append('The model scores do not show a clear leading crop. Compare the highest-ranked alternatives.')
    return {
        'recommended_crop': top[0]['crop'],
        'prediction_probability': top[0]['probability'],
        'probability_label': PROBABILITY_LABEL,
        'selected_model': selected_model,
        'top_predictions': top,
        'training_support': diagnostics,
        'warnings': warnings,
        'local_explanation': local_explanation(model, support, frame, indices[0], row[indices[0]]),
    }


def sampling_bounds(center, half_widths):
    physical_lower, physical_upper = np.asarray(list(PHYSICAL_RANGES.values())).T
    return np.maximum(physical_lower, center - half_widths), np.minimum(physical_upper, center + half_widths)


def sensitivity_analysis(model, support, center, lower, upper, baseline_index):
    cases = []
    for index, feature in enumerate(FEATURES):
        grid = np.unique(np.r_[np.linspace(lower[index], upper[index], 5), center[index]])
        rows = np.tile(center, (len(grid), 1))
        rows[:, index] = grid
        cases.append((feature, grid, rows))

    frame = pd.DataFrame(np.concatenate([rows for _, _, rows in cases]), columns=FEATURES)
    probabilities = model.predict_proba(frame)
    rankings = ordered_indices(probabilities)
    diagnostics = assess_support(support, frame)
    result = []
    offset = 0
    for feature, grid, _ in cases:
        measurements = []
        for value in grid:
            row = probabilities[offset]
            ranked = ranked_predictions(model.classes_, row, rankings[offset])
            measurements.append({
                'value': float(value),
                'recommended_crop': ranked[0]['crop'],
                'top_predictions': ranked,
                'baseline_crop_probability': round(float(row[baseline_index] * 100), 3),
                'training_support': diagnostics[offset]['status'],
            })
            offset += 1
        scores = [item['baseline_crop_probability'] for item in measurements]
        result.append({'feature': feature, 'low': measurements[0], 'high': measurements[-1],
                       'probability_range_pp': round(max(scores) - min(scores), 3), 'measurements': measurements})
    return result


def robustness(model, support, selected_model, values, perturbations, trials, seed, mode):
    baseline = prediction(model, support, selected_model, values)
    center = frame_for(values).to_numpy()[0]
    widths = np.array([perturbations[feature] for feature in FEATURES])
    lower, upper = sampling_bounds(center, widths)
    random = np.random.default_rng(seed)
    trial_rows = random.uniform(lower, upper, size=(trials, len(FEATURES)))
    active_features = np.flatnonzero(widths)
    if mode == 'individual' and active_features.size:
        chosen = random.choice(active_features, size=trials)
        trial_rows = np.where(np.arange(len(FEATURES)) == chosen[:, None], trial_rows, center)
    frame = pd.DataFrame(trial_rows, columns=FEATURES)
    probabilities = model.predict_proba(frame)
    top_three = ordered_indices(probabilities)
    class_indices = {str(label): index for index, label in enumerate(model.classes_)}
    baseline_top_three = [class_indices[item['crop']] for item in baseline['top_predictions']]
    baseline_index = baseline_top_three[0]
    top1_retention = float(np.mean(top_three[:, 0] == baseline_index))
    overlap = np.isin(top_three, baseline_top_three).sum(axis=1)
    counts = np.bincount(top_three[:, 0], minlength=len(model.classes_))
    scores = probabilities[:, baseline_index] * 100
    diagnostics = assess_support(support, frame)
    support_retention = sum(item['status'] == 'supported' for item in diagnostics) / trials
    warnings = baseline['warnings'].copy()
    if top1_retention >= STABILITY_LIMITS['stable_at_least']:
        stability = 'stable'
    elif top1_retention >= STABILITY_LIMITS['sensitive_at_least']:
        stability = 'sensitive'
        warnings.append('The top crop changed in more than 10% of sampled scenarios. Compare alternatives.')
    else:
        stability = 'unstable'
        warnings.append('The top crop changed in more than 30% of sampled scenarios. Recheck measurements before acting.')
    if support_retention < 1:
        warnings.append('Some simulated conditions had low training support. Interpret stability alongside this coverage.')
    return {
        'baseline': baseline, 'trials': trials, 'seed': seed, 'mode': mode, 'perturbations': perturbations,
        'top1_retention': top1_retention, 'top3_retention': float(np.mean(overlap == 3)),
        'top3_overlap_mean': float(np.mean(overlap / 3)), 'switch_rate': 1 - top1_retention,
        'crop_switching_frequency': {str(model.classes_[i]): int(count) / trials for i, count in enumerate(counts) if count},
        'probability_variation': {
            'mean': round(float(scores.mean()), 3), 'std': round(float(scores.std()), 3),
            'min': round(float(scores.min()), 3), 'max': round(float(scores.max()), 3),
        },
        'support_retention': support_retention, 'stability': stability, 'warnings': warnings,
        'sensitivity': sensitivity_analysis(model, support, center, lower, upper, baseline_index),
    }
