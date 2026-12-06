'use strict';

const { $, node, button, request, status, chart, detail, table, label, percent, number, modelName } = window.KYC;
const { render, loadProfile, enablePredictorViews, resultActions, modelFacts } = window.KYCConditions;
const base = "/api/garden";
const form = $('garden');
const editor = render($('garden-inputs'), 'garden');

function keyValues(rows) {
  const list = node('dl', undefined, 'key-values');
  for (const [name, value] of rows) list.append(node('dt', name), node('dd', value ?? 'Unknown'));
  return list;
}

function requirements(plant) {
  const range = (min, max, unit = '') => min == null || max == null ? 'Unknown' : `${min}–${max}${unit}`;
  const withUnit = (value, unit) => value == null ? 'Unknown' : `${value} ${unit}`;
  const container = node('div');
  container.append(
    node('h3', plant.common_name),
    node('p', plant.scientific_name, 'muted'),
    keyValues([
      ['Sunlight', `${plant.sunlight_class || 'Unknown'} · minimum direct sun ${withUnit(plant.sunlight_hours_min, 'h')}`],
      ['Temperature', range(plant.temperature_min, plant.temperature_max, ' °C')],
      ['Soil pH', range(plant.ph_min, plant.ph_max)],
      ['Watering guidance', plant.water_need],
      ['Moisture check interval', withUnit(plant.water_check_days, 'days')],
      ['Minimum pot diameter', withUnit(plant.pot_diameter_min_cm, 'cm')],
      ['Minimum pot depth', withUnit(plant.pot_depth_min_cm, 'cm')],
      ['Minimum pot capacity', withUnit(plant.pot_volume_min_l, 'L')],
      ['Growing medium', plant.growing_medium],
      ['Pet toxicity evidence', label(plant.toxicity_pets || 'unknown')],
      ['Child toxicity evidence', label(plant.toxicity_children || 'unknown')],
      ['Hyderabad sowing months', plant.hyderabad_sowing_months?.replaceAll(';', ', ')],
      ['Catalogue evidence rating', label(plant.confidence || 'unknown')]
    ]),
    node('p', plant.container_caveat || '', 'note'),
    node('p', plant.validation_note || '', 'note')
  );
  const estimated = plant.estimated_fields;
  if (estimated) container.append(detail('Estimated catalogue fields', node('p', estimated.split(';').map(label).join(', '))));
  return container;
}

async function loadPlant(id, target) {
  target.setAttribute('aria-busy', 'true');
  target.replaceChildren(node('p', 'Loading plant requirements…', 'status'));
  try {
    target.replaceChildren(requirements(await request(`${base}/plants/${encodeURIComponent(id)}`)));
  } catch (error) {
    target.replaceChildren(node('p', error.message, 'error'));
  } finally {
    target.removeAttribute('aria-busy');
  }
}

function recommendation(result, submitted) {
  const container = node('div');
  const heading = result.eligible_count ? `${result.eligible_count} conditional candidates` : 'No plants met the current filters';
  container.append(node('h3', heading), node('p', result.score_meaning, 'note'));
  container.append(resultActions(editor, submitted));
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

function stability(result) {
  const container = node('div');
  container.append(
    node('h3', 'Garden recommendation stability'),
    node('p', `${result.valid_trials} valid trials out of ${result.trials_requested}. ${result.invalid_geometry_trials} had invalid pot geometry.`),
    node('p', result.perturbations, 'note'),
    node('p', 'Retention measures consistency across simulated changes. A growing trial is needed to assess actual plant outcomes.', 'note'),
    node('p', `Baseline top plants — ${result.baseline_top3.map(label).join(', ') || 'None'}.`),
    table('Stability during simulated changes', ['Measure', 'Result'], [
      ['Original first choice retained', percent(result.top1_retention)],
      ['Same ordered top three', percent(result.exact_top3_retention)],
      ['Average top-three overlap', percent(result.mean_top3_overlap)],
      ['No eligible plants', percent(result.no_match_rate)]
    ])
  );
  const crops = Object.entries(result.top1_counts);
  if (crops.length) {
    container.append(node('h3', 'Most frequent first choices'), chart('First choice frequency', crops.map(([name, count]) => ({
      name: label(name), value: 100 * count / result.valid_trials, text: percent(count / result.valid_trials)
    }))));
  }
  return container;
}

async function run(robustness) {
  const output = robustness ? $('garden-stability-results') : $('results');
  const buttons = form.querySelectorAll('button');
  buttons.forEach(button => { button.disabled = true; });
  output.setAttribute('aria-busy', 'true');
  output.replaceChildren(node('p', 'Calculating…', 'status'));
  try {
    const path = robustness ? '/robustness?trials=100' : '/recommend';
    const submitted = editor.read();
    const result = await request(base + path, { method: 'POST', body: submitted });
    output.replaceChildren(robustness ? stability(result) : recommendation(result, submitted));
  } catch (error) {
    output.replaceChildren(node('p', error.message, 'error'));
  } finally {
    output.removeAttribute('aria-busy');
    buttons.forEach(button => { button.disabled = false; });
  }
}

form.addEventListener('submit', event => {
  event.preventDefault();
  run(location.hash === '#stability');
});
$('robust').addEventListener('click', () => {
  if (form.reportValidity()) run(true);
});

$('plant-search').addEventListener('submit', async event => {
  event.preventDefault();
  const submit = event.currentTarget.querySelector('button');
  const output = $('catalogue-status');
  submit.disabled = true;
  $('plants').replaceChildren();
  $('detail').replaceChildren();
  status(output, 'Searching the plant catalogue…');
  try {
    const results = await request(`${base}/plants?q=${encodeURIComponent($('search').value)}`);
    for (const plant of results) $('plants').append(button(plant.common_name, () => loadPlant(plant.plant_id, $('detail'))));
    status(output, results.length ? `${results.length} plants found. Select a plant to see its requirements.` : 'No plants found. Try another name.');
  } catch (error) {
    status(output, error.message, true);
  } finally {
    submit.disabled = false;
  }
});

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

// The notebook's reference examples are a small CSV of numbers and plant IDs.
async function loadSensitivityExamples() {
  if (!$('sensitivity-examples').open) return;
  const output = $('garden-sensitivity');
  if (output.childElementCount || output.getAttribute('aria-busy') === 'true') return;
  output.setAttribute('aria-busy', 'true');
  try {
    const response = await fetch('/assets/garden_sensitivity.csv');
    if (!response.ok) throw new Error('The notebook sensitivity examples could not be loaded.');
    const lines = (await response.text()).trim().split(/\r?\n/).slice(1);
    const rows = [];
    for (const line of lines) {
      const [scenario, name, value, retained, sameThree, noMatch, ranking] = line.split(',');
      rows.push([label(scenario), label(name), value, retained === 'True' ? 'Yes' : 'No',
        sameThree === 'True' ? 'Yes' : 'No', noMatch === 'True' ? 'No match' : ranking.split(';').map(label).join(', ')]);
    }
    output.append(table('One-at-a-time notebook results',
      ['Reference garden', 'Measurement', 'Test value', 'First plant retained', 'Same top three', 'Ranked plants'], rows));
  } catch (error) {
    status(output, error.message, true);
  } finally {
    output.removeAttribute('aria-busy');
  }
}

request(`${base}/metadata`).then(renderGardenMetadata).catch(error => {
  status($('garden-model'), error.message, true);
  status($('profile-notice'), 'Plant categories could not be loaded. ' + error.message, true);
});
$('sensitivity-examples').addEventListener('toggle', loadSensitivityExamples);
enablePredictorViews(editor);
loadProfile('garden', editor, $('profile-notice'));
