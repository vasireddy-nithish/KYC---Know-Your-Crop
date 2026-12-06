'use strict';

const { $, request } = window.KYC;

// Each module supplies its own verified counts, so one can load if the other is unavailable.
async function loadFieldStatistics() {
  try {
    const model = await request('/api/field/metadata');
    $('stat-crops').textContent = model.classes.length;
    $('stat-models').textContent = model.metrics.length;
    $('stat-samples').textContent = model.rows.toLocaleString('en-US');
  } catch {
    $('stats-status').append('Field statistics unavailable. ');
  }
}

async function loadGardenStatistics() {
  try {
    const model = await request('/api/garden/metadata');
    $('stat-plants').textContent = model.plant_count;
  } catch {
    $('stats-status').append('Garden statistics unavailable.');
  }
}

loadFieldStatistics();
loadGardenStatistics();
