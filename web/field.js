'use strict';

const { $, node, request, chart, table, detail, status, label, percent, number, modelName } = window.KYC;
const { render, loadProfile, featureName, field, enablePredictorViews, resultActions, modelFacts } = window.KYCConditions;
const fieldForm = $('field-form');
const robustnessForm = $('robustness-form');
const conditions = render($('field-inputs'), 'field');

function warnings(messages, title) {
  const panel = node('aside', undefined, 'warning');
  panel.append(node('h3', title));
  const list = node('ul');
  for (const message of messages) list.append(node('li', message));
  panel.append(list);
  return panel;
}

function renderPrediction(result, submitted) {
  const lowSupport = result.training_support?.status === 'low_support';
  const content = node('div');
  if (result.warnings?.length) {
    content.append(warnings(result.warnings, lowSupport ? 'Limited training support' : 'Interpretation notes'));
  }
  content.append(
    node('h3', lowSupport ? 'Highest-scoring crop under unfamiliar conditions' : 'Recommended crop'),
    node('p', result.recommended_crop, 'result-title'),
    node('p', `${modelName(result.selected_model)} class estimate — ${number(result.prediction_probability)}%`),
    node('h3', 'Top three model predictions'),
    chart('Class probabilities', result.top_predictions.map(item => ({
      name: item.crop, value: item.probability, text: `${number(item.probability)}%`
    })))
  );
  content.append(resultActions(conditions, submitted));

  const support = result.training_support;
  if (support) {
    const metrics = node('div');
    metrics.append(node('p', `Nearest-neighbour distance ${number(support.nearest_neighbor_distance, 3)}. Low-support threshold ${number(support.distance_threshold, 3)}.`));
    if (support.outside_dataset_ranges?.length) {
      metrics.append(table('Values outside the dataset range', ['Measurement', 'Input', 'Dataset minimum', 'Dataset maximum'],
        support.outside_dataset_ranges.map(item => [featureName(item.feature), number(item.value), number(item.minimum), number(item.maximum)])));
    }
    content.append(detail('Training support details', metrics));
  }

  const explanation = result.local_explanation;
  if (explanation?.features?.length) {
    const features = explanation.features.map(item => ({
      name: featureName(item.feature),
      value: item.probability_delta_pp,
      text: `${item.probability_delta_pp > 0 ? '+' : ''}${number(item.probability_delta_pp)} pp`
    }));
    content.append(
      node('h3', 'Local explanation for this recommendation'),
      node('p', explanation.method, 'note'),
      chart('Class probability change in percentage points', features, Math.max(1, ...features.map(item => Math.abs(item.value)))),
      detail('Inputs and reference values', table('Local explanation data', ['Measurement', 'Input', 'Reference', 'Change', 'Reference support'],
        explanation.features.map((item, index) => [featureName(item.feature), number(item.original_value),
          number(item.reference_value), features[index].text, label(item.reference_support)])))
    );
  }
  return content;
}

function renderRobustness(result) {
  const panel = node('div');
  if (result.warnings?.length) panel.append(warnings(result.warnings, 'Stability and training support warnings'));
  panel.append(
    node('h3', `Measured stability — ${label(result.stability)}`),
    node('p', `${result.trials} trials with seed ${result.seed}. Baseline crop was ${result.baseline.recommended_crop}.`),
    chart('Stability metrics', [
      { name: 'Original top crop retained', rate: result.top1_retention },
      { name: 'Trials with another top crop', rate: result.switch_rate },
      { name: 'Same crops in the top three', rate: result.top3_retention },
      { name: 'Average top-three overlap', rate: result.top3_overlap_mean },
      { name: 'Trials within training support', rate: result.support_retention }
    ].filter(item => Number.isFinite(item.rate)).map(item => ({ name: item.name, value: 100 * item.rate, text: percent(item.rate) }))),
    node('h3', 'Frequency of each top crop'),
    chart('Top crop frequencies', Object.entries(result.crop_switching_frequency).map(([name, rate]) => ({
      name, value: 100 * rate, text: percent(rate)
    })))
  );

  const variation = result.probability_variation;
  panel.append(table('Class probability of the baseline crop', ['Minimum', 'Maximum', 'Mean', 'Standard deviation'], [
    [`${number(variation.min)}%`, `${number(variation.max)}%`, `${number(variation.mean)}%`, `${number(variation.std)} pp`]
  ]));

  const formatTopThree = entry => {
    const rankings = entry.top_predictions?.map(item => item.crop).join(', ') || entry.recommended_crop;
    return entry.training_support === 'low_support' ? `${rankings} · limited support` : rankings;
  };
  panel.append(
    node('h3', 'One-at-a-time sensitivity'),
    node('p', 'The other measurements stay fixed while each measurement moves to its lower or upper test value.', 'note'),
    chart('Range of baseline crop scores across each sweep', result.sensitivity.map(item => ({
      name: featureName(item.feature), value: item.probability_range_pp, text: `${number(item.probability_range_pp)} pp`
    })), Math.max(1, ...result.sensitivity.map(item => item.probability_range_pp))),
    table('Crop rankings at the tested endpoints',
      ['Measurement', 'Lower value', 'Lower top three', 'Upper value', 'Upper top three', 'Baseline class probability range'],
      result.sensitivity.map(item => [featureName(item.feature), number(item.low.value), formatTopThree(item.low),
        number(item.high.value), formatTopThree(item.high), `${number(item.probability_range_pp)} pp`]))
  );
  const sweep = result.sensitivity.flatMap(item => (item.measurements ?? []).map(point => [
    featureName(item.feature), number(point.value), formatTopThree(point), `${number(point.baseline_crop_probability)}%`
  ]));
  if (sweep.length) panel.append(detail('All one-at-a-time test points',
    table('One-at-a-time test points', ['Measurement', 'Test value', 'Top three crops', 'Baseline crop score'], sweep)));
  return panel;
}

async function submit(form, output, path, data, renderResult) {
  const submitButton = form.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  output.setAttribute('aria-busy', 'true');
  output.replaceChildren(node('p', 'Calculating…', 'status'));
  try {
    const result = await request(path, { method: 'POST', body: data });
    output.replaceChildren(renderResult(result, data));
  } catch (error) {
    output.replaceChildren(node('p', error.message, 'error'));
  } finally {
    output.removeAttribute('aria-busy');
    submitButton.disabled = false;
  }
}

fieldForm.addEventListener('submit', event => {
  event.preventDefault();
  if (location.hash === '#stability') {
    if (!$('run-field-stability').disabled) robustnessForm.requestSubmit();
    return;
  }
  submit(fieldForm, $('field-results'), '/api/field/predict', conditions.read(), renderPrediction);
});

robustnessForm.addEventListener('submit', event => {
  event.preventDefault();
  if (!fieldForm.reportValidity()) return;
  const values = new FormData(robustnessForm);
  const query = new URLSearchParams({ trials: values.get('trials'), seed: values.get('seed') });
  const perturbations = {};
  for (const spec of field) {
    const value = values.get(spec.name);
    if (value != null && value !== '') perturbations[spec.name] = Number(value);
  }
  const data = { ...conditions.read(), mode: values.get('mode'), perturbations };
  submit(robustnessForm, $('robustness-results'), `/api/field/robustness?${query}`, data, renderRobustness);
});

function renderMetadata(metadata) {
  const output = $('field-model');
  output.replaceChildren(modelFacts([
    ['Selected classifier', modelName(metadata.selected_model)],
    ['Field samples', number(metadata.rows, 0)],
    ['Crop classes', number(metadata.classes.length, 0)]
  ]));
  output.append(
    node('p', `The evaluation used ${number(metadata.train_rows, 0)} training, ${number(metadata.validation_rows, 0)} validation and ${number(metadata.test_rows, 0)} held-out test samples.`),
    node('p', metadata.limitations, 'note')
  );
  const importance = metadata.global_feature_importance;
  if (importance?.length) {
    const bars = importance.map(item => ({
      name: featureName(item.feature),
      value: 100 * item.permutation_mean,
      text: `${number(100 * item.permutation_mean)} pp`
    }));
    output.append(
      node('h3', 'Global permutation importance'),
      node('p', 'Permutation importance measures the change in model performance when one input is shuffled across evaluation samples. It describes the fitted model, and agronomic effects require separate evidence.', 'note'),
      chart('Global permutation importance', bars, Math.max(1, ...bars.map(item => Math.abs(item.value)))),
      detail('Importance statistics', table('Global importance by input', ['Measurement', 'Mean drop', 'Standard deviation', 'Model-specific measure'],
        importance.map((item, index) => [featureName(item.feature), bars[index].text,
          `${number(100 * item.permutation_std)} pp`, `${number(item.model_importance)} (${label(item.model_method)})`])))
    );
  }
  if (metadata.metrics?.length > 1) {
    output.append(detail('Compare classifiers', table('Classifier comparison',
      ['Classifier', 'CV macro F1', 'Validation macro F1', 'Test accuracy', 'Test macro precision', 'Test macro recall',
        'Test macro F1', 'Test weighted F1', 'Training time (s)', 'Prediction batch (s)'],
      metadata.metrics.map(item => [modelName(item.model), percent(item.cv_macro_f1_mean), percent(item.validation_macro_f1),
        percent(item.test_accuracy), percent(item.test_macro_precision), percent(item.test_macro_recall),
        percent(item.test_macro_f1), percent(item.test_weighted_f1), number(item.training_seconds, 4),
        number(item.prediction_seconds, 4)]))));
  }
  if (metadata.physical_ranges) conditions.setBounds(metadata.physical_ranges);

  const perturbation = metadata.perturbation;
  if (perturbation) {
    $('perturbation-note').textContent = `${perturbation.description} Enter zero to hold a feature fixed.`;
    for (const spec of field) {
      const wrapper = node('label', spec.label);
      const input = node('input');
      input.name = spec.name;
      input.type = 'number';
      input.min = '0';
      input.max = perturbation.max_half_widths[spec.name];
      input.value = perturbation.default_half_widths[spec.name];
      input.step = 'any';
      input.required = true;
      wrapper.append(input);
      $('perturbation-inputs').append(wrapper);
    }
    $('run-field-stability').disabled = false;
  }
}

request('/api/field/metadata').then(renderMetadata).catch(error => {
  status($('field-model'), error.message, true);
  status($('perturbation-note'), error.message, true);
});
enablePredictorViews(conditions);
loadProfile('field', conditions, $('profile-notice'));
