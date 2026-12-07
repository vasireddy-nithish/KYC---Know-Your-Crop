"use strict";
window.KYCPlants = (() => {
  const { $, node, detail, label, request, button, status } = window.KYC;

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
      target.replaceChildren(requirements(await request(`/api/garden/plants/${encodeURIComponent(id)}`)));
    } catch (error) {
      target.replaceChildren(node('p', error.message, 'error'));
    } finally {
      target.removeAttribute('aria-busy');
    }
  }

  async function searchPlants(event) {
    event.preventDefault();
    const submit = event.currentTarget.querySelector('button');
    const output = $('catalogue-status');
    submit.disabled = true;
    $('plants').replaceChildren();
    $('detail').replaceChildren();
    status(output, 'Searching the plant catalogue…');
    try {
      const results = await request(`/api/garden/plants?q=${encodeURIComponent($('search').value)}`);
      for (const plant of results) $('plants').append(button(plant.common_name, () => loadPlant(plant.plant_id, $('detail'))));
      status(output, results.length ? `${results.length} plants found. Select a plant to see its requirements.` : 'No plants found. Try another name.');
    } catch (error) {
      status(output, error.message, true);
    } finally {
      submit.disabled = false;
    }
  }

  const searchForm = $('plant-search');
  if (searchForm) searchForm.addEventListener('submit', searchPlants);
  return { keyValues, loadPlant };
})();
