'use strict';

const { $, request, table, date, detail, node } = window.KYC;
const { field, garden } = window.KYCConditions;

async function loadHistory() {
  const isField = location.pathname === '/field-history';
  const module = isField ? 'field' : 'garden';
  const fields = isField ? field : garden;
  const title = isField ? 'Field Prediction History' : 'Garden Prediction History';
  $('history-heading').textContent = title;
  document.title = title + ' | KYC';
  const output = $('history-results');
  try {
    const predictions = await request('/api/' + module + '/history');
    if (predictions.length === 0) {
      output.textContent = 'No predictions have been saved here yet.';
      return;
    }
    const rows = [];
    for (const prediction of predictions) {
      const conditions = node('dl', undefined, 'key-values');
      for (const field of fields) {
        const value = prediction.inputs[field.name];
        conditions.append(node('dt', field.label), node('dd', value ?? 'Unknown'));
      }
      const summary = prediction.inputs.location || 'Field measurements';
      rows.push([prediction.id, date(prediction.created_at), prediction.recommendation || 'No match',
        prediction.score, detail(summary, conditions)]);
    }
    const scoreLabel = isField ? 'Probability (%)' : 'Suitability score';
    output.replaceChildren(table(title, ['ID', 'Date and time', 'Recommendation', scoreLabel, 'Conditions'], rows));
  } catch (error) {
    output.textContent = 'History is unavailable. ' + error.message;
  }
}

loadHistory();
