'use strict';

const { $, node, request, chart, table, detail, status, label, percent, number, modelName } = window.KYC;
const { render, featureName, enablePredictorViews, modelFacts } = window.KYCConditions;
const fieldForm = $('field-form');
const conditions = render($('field-inputs'), 'field');

function warnings(messages, title) {
  const panel = node('aside', undefined, 'warning');
  panel.append(node('h3', title));
  const list = node('ul');
  for (const message of messages) list.append(node('li', message));
  panel.append(list);
  return panel;
}

function renderPrediction(result) {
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

async function predictField(event) {
  event.preventDefault();
  const output = $('field-results');
  const historyNotice = $('history-notice');
  historyNotice.textContent = '';
  const submitButton = fieldForm.querySelector('button[type="submit"]');
  submitButton.disabled = true;
  output.setAttribute('aria-busy', 'true');
  output.replaceChildren(node('p', 'Calculating…', 'status'));
  try {
    const result = await request('/api/field/predict', { method: 'POST', body: conditions.read(), historyNotice });
    output.replaceChildren(renderPrediction(result));
  } catch (error) {
    output.replaceChildren(node('p', error.message, 'error'));
  } finally {
    output.removeAttribute('aria-busy');
    submitButton.disabled = false;
  }
}

fieldForm.addEventListener('submit', predictField);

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
}

request('/api/field/metadata').then(renderMetadata).catch(error => {
  status($('field-model'), error.message, true);
});
enablePredictorViews(conditions);
