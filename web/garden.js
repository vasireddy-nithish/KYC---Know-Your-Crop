'use strict';

const { $, node, button, request, status, chart, detail, table, label, percent, number, modelName } = window.KYC;
const { render, enablePredictorViews, modelFacts } = window.KYCConditions;
const { keyValues, loadPlant } = window.KYCPlants;
const base = "/api/garden";
const form = $('garden');
const editor = render($('garden-inputs'), 'garden');

function recommendation(result) {
  const container = node('div');
  const heading = result.eligible_count ? `${result.eligible_count} conditional candidates` : 'No plants met the current filters';
  container.append(node('h3', heading), node('p', result.score_meaning, 'note'));
  for (const item of result.matches) {
    const card = node('article', undefined, 'plant-card');
    const title = node('h3', item.common_name);
    const cardDetail = node('div', undefined, 'results');
    cardDetail.setAttribute('aria-live', 'polite');
    const text = 'Model suitability score';
    card.append(
      title,
      node('p', label(item.category), 'plant-category'),
      chart(text, [{ name: text, value: 100 * item.score, text: number(item.score, 3) }]),
      node('p', item.warnings.join(' '), item.outside_synthetic_support ? 'warning' : 'note'),
      detail('Growing condition checks', keyValues([
        ['Catalogue evidence rating', label(item.confidence)],
        ['Synthetic-support distance', number(item.training_support_distance, 3)],
        ['Synthetic-support threshold', number(result.training_support_threshold, 3)],
        ...Object.entries(item.checks).map(([key, value]) => [label(key), value == null ? 'Unknown' : number(value, 3)])
      ])),
      button('View requirements and safety', () => loadPlant(item.plant_id, cardDetail)),
      cardDetail
    );
    container.append(card);
  }
  if (result.excluded.length) {
    container.append(detail('Excluded plants and reasons', table('Excluded plants', ['Plant', 'Reason'],
      result.excluded.map(item => [label(item.plant_id), item.reasons.map(label).join(', ')]))));
  }
  return container;
}

async function recommendPlants(event) {
  event.preventDefault();
  const output = $('results');
  const historyNotice = $('history-notice');
  historyNotice.textContent = '';
  const buttons = form.querySelectorAll('button');
  buttons.forEach(button => { button.disabled = true; });
  output.setAttribute('aria-busy', 'true');
  output.replaceChildren(node('p', 'Calculating…', 'status'));
  try {
    const submitted = editor.read();
    const result = await request(base + '/recommend', { method: 'POST', body: submitted, historyNotice });
    output.replaceChildren(recommendation(result));
  } catch (error) {
    output.replaceChildren(node('p', error.message, 'error'));
  } finally {
    output.removeAttribute('aria-busy');
    buttons.forEach(button => { button.disabled = false; });
  }
}

form.addEventListener('submit', recommendPlants);

function renderGardenMetadata(metadata) {
  editor.addCategories(metadata.categories);
  const output = $('garden-model');
  output.replaceChildren(modelFacts([
    ['Selected classifier', modelName(metadata.selected_model)],
    ['Catalogue plants', number(metadata.plant_count, 0)],
    ['Synthetic gardens', number(metadata.profiles, 0)]
  ]));
  output.append(
    node('p', `The dataset contains ${number(metadata.pairs, 0)} garden–plant pairs. The held-out evaluation used ${number(metadata.test_profiles, 0)} synthetic gardens.`),
    node('p', metadata.limitations, 'note')
  );
  if (metadata.evaluation?.length) {
    output.append(table('Synthetic-label classifier comparison', ['Classifier', 'Validation average precision', 'Test average precision', 'Test F1'],
      metadata.evaluation.map(item => [modelName(item.model), percent(item.validation_ap), percent(item.test_ap), percent(item.f1)])));
  }
  if (metadata.global_feature_importance?.length) {
    const bars = metadata.global_feature_importance.map(item => ({
      name: label(item.feature), value: 100 * item.mean_ap_drop, text: `${number(100 * item.mean_ap_drop)} pp`
    }));
    output.append(node('h3', 'Global permutation importance'),
      node('p', 'The bars show the average-precision change after shuffling one feature against the synthetic labels.', 'note'),
      chart('Average-precision change after feature shuffling', bars, Math.max(1, ...bars.map(item => Math.abs(item.value)))));
  }
}

request(`${base}/metadata`).then(renderGardenMetadata).catch(error => {
  status($('garden-model'), error.message, true);
  status($('condition-notice'), 'Plant categories could not be loaded. ' + error.message, true);
});
enablePredictorViews(editor);
