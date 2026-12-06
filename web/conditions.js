'use strict';

window.KYCConditions = (() => {
  const { node, request, status, label } = window.KYC;
  const field = [
    { name: 'N', label: 'Nitrogen (N)', value: 90, min: 0, max: 1000 },
    { name: 'P', label: 'Phosphorus (P)', value: 42, min: 0, max: 1000 },
    { name: 'K', label: 'Potassium (K)', value: 43, min: 0, max: 1000 },
    { name: 'temperature', label: 'Temperature (°C)', value: 20.88, min: -60, max: 65 },
    { name: 'humidity', label: 'Humidity (%)', value: 82, min: 0, max: 100 },
    { name: 'ph', label: 'Soil pH', value: 6.5, min: 0, max: 14 },
    { name: 'rainfall', label: 'Rainfall (mm)', value: 203, min: 0, max: 12000 }
  ];
  const garden = [
    { name: 'location', label: 'Garden type', choices: ['balcony', 'indoor', 'terrace'], value: 'balcony' },
    { name: 'sunlight_hours', label: 'Direct sun (hours)', value: 4, min: 0, max: 16 },
    { name: 'temperature_c', label: 'Temperature (°C)', value: 26, min: 0, max: 55 },
    { name: 'ph', label: 'Soil pH (blank if unknown)', value: 6.5, min: 0, max: 14, optional: true },
    { name: 'diameter_cm', label: 'Pot diameter (cm)', value: 30, min: 0, max: 200, positive: true },
    { name: 'depth_cm', label: 'Pot depth (cm)', value: 25, min: 0, max: 200, positive: true },
    { name: 'volume_l', label: 'Actual capacity (L)', value: 12, min: 0, max: 2000, positive: true },
    { name: 'space_m2', label: 'Available area (m²)', value: 2, min: 0, max: 500, positive: true },
    { name: 'water_check_days', label: 'Days between moisture checks', value: 1, min: 1, max: 30, step: 1 },
    { name: 'month', label: 'Planting month (1–12)', value: 11, min: 1, max: 12, step: 1 },
    { name: 'category', label: 'Plant category', choices: ['all'], value: 'all' },
    { name: 'indirect_light', label: 'Bright indirect light', value: true },
    { name: 'drainage', label: 'Drainage available', value: true },
    { name: 'support', label: 'Plant support available', value: true },
    { name: 'pet_safe_only', label: 'Require verified pet non-toxicity', value: false },
    { name: 'child_safe_only', label: 'Require verified child non-toxicity', value: false }
  ];

  function makeInput(spec) {
    const input = node(spec.choices ? 'select' : 'input');
    input.name = spec.name;
    if (spec.choices) {
      for (const value of spec.choices) input.add(new Option(label(value), value));
      return input;
    }
    if (typeof spec.value === 'boolean') {
      input.type = 'checkbox';
      return input;
    }
    input.type = 'number';
    input.min = spec.min;
    input.max = spec.max;
    input.step = spec.step ?? 'any';
    input.required = !spec.optional;
    if (spec.positive) {
      input.addEventListener('input', () => input.setCustomValidity(
        input.value !== '' && input.valueAsNumber <= 0 ? 'Enter a value greater than zero.' : ''
      ));
    }
    return input;
  }

  // Keep the same inputs and form names when arranging related controls together.
  function groupConditions(target, module, inputs) {
    const groups = module === 'field' ? [
      ['Soil nutrients', ['N', 'P', 'K']],
      ['Environmental conditions', ['temperature', 'humidity', 'ph', 'rainfall']]
    ] : [
      ['Growing environment', ['location', 'month']],
      ['Light, soil and water', ['sunlight_hours', 'temperature_c', 'ph', 'water_check_days', 'indirect_light']],
      ['Container and space', ['diameter_cm', 'depth_cm', 'volume_l', 'space_m2', 'drainage', 'support']],
      ['Plant preferences and safety', ['category', 'pet_safe_only', 'child_safe_only']]
    ];
    for (const [heading, names] of groups) {
      const section = node('fieldset', undefined, 'condition-group');
      const grid = node('div', undefined, 'fields-grid');
      section.append(node('legend', heading), grid);
      for (const name of names) grid.append(inputs.get(name).parentElement);
      target.append(section);
    }
  }

  function render(target, module, { categories = [], values = {} } = {}) {
    const specs = module === 'field' ? field : garden;
    const inputs = new Map();
    target.replaceChildren();
    for (const spec of specs) {
      const choices = spec.name === 'category' ? ['all', ...categories] : spec.choices;
      const input = makeInput({ ...spec, choices });
      const wrapper = node('label', undefined, input.type === 'checkbox' ? 'check-label' : '');
      if (input.type === 'checkbox') wrapper.append(input, node('span', spec.label));
      else wrapper.append(node('span', spec.label), input);
      target.append(wrapper);
      inputs.set(spec.name, input);
    }
    if (target.classList.contains('condition-groups')) groupConditions(target, module, inputs);

    function set(data) {
      for (const spec of specs) {
        const input = inputs.get(spec.name);
        const value = Object.hasOwn(data, spec.name) ? data[spec.name] : spec.value;
        if (input.type === 'checkbox') input.checked = value;
        else {
          if (spec.choices && !Array.from(input.options).some(option => option.value === value)) {
            input.add(new Option(label(value), value));
          }
          input.value = value ?? '';
          input.setCustomValidity('');
        }
      }
    }

    function read() {
      return Object.fromEntries(specs.map(spec => {
        const input = inputs.get(spec.name);
        if (input.type === 'checkbox') return [spec.name, input.checked];
        if (spec.choices) return [spec.name, input.value];
        return [spec.name, input.value === '' ? null : input.valueAsNumber];
      }));
    }

    function addCategories(categories) {
      const input = inputs.get('category');
      if (!input) return;
      for (const value of categories) {
        if (!Array.from(input.options).some(option => option.value === value)) input.add(new Option(label(value), value));
      }
    }

    function setBounds(bounds) {
      for (const [name, range] of Object.entries(bounds)) {
        const input = inputs.get(name);
        if (input) {
          input.min = range.minimum;
          input.max = range.maximum;
        }
      }
    }

    set(values);
    return { read, set, setBounds, addCategories };
  }

  async function loadProfile(module, editor, output) {
    const id = new URLSearchParams(location.search).get('profile');
    if (!id) return;
    if (!/^\d+$/.test(id)) {
      status(output, 'The saved profile link is invalid.', true);
      return;
    }
    try {
      const profile = await request(`/api/profiles/${id}`);
      if (profile.module !== module) throw new Error('This saved profile belongs to the other recommendation tool.');
      editor.set(profile.inputs);
      status(output, `Loaded saved profile “${profile.name}”.`);
    } catch (error) {
      status(output, error.status === 401 ? 'Sign in to load your saved profile.' : error.message, true);
    }
  }

  // Switch visible sections in this document so forms and results stay in memory.
  function enablePredictorViews(editor) {
    const title = document.getElementById('view-title');
    const description = document.getElementById('view-description');
    const defaultTitle = title.textContent;
    const defaultDescription = description.textContent;

    function showView(event) {
      const hash = location.hash;
      let view = 'predict';
      if (hash === '#insights') view = 'insights';
      if (hash === '#stability') view = 'stability';
      title.textContent = defaultTitle;
      description.textContent = defaultDescription;
      if (view === 'insights') {
        title.textContent = 'Model Insights';
        description.textContent = 'Explore the training data, classifier evaluation and global feature importance.';
      } else if (view === 'stability') {
        title.textContent = 'Stability Analysis';
        description.textContent = 'Explore how changes to your growing conditions affect recommendation rankings.';
      }
      for (const section of document.querySelectorAll('[data-show]')) {
        section.hidden = !section.dataset.show.split(' ').includes(view);
      }
      document.title = 'KYC | ' + title.textContent;
      if (hash === '#catalogue') document.getElementById('catalogue')?.scrollIntoView();
      else if (event && event.type === 'hashchange') {
        title.focus({ preventScroll: true });
        window.scrollTo(0, 0);
      }
    }

    function resetConditions() {
      editor.set({});
      status(document.getElementById('profile-notice'), 'Default growing conditions restored.');
    }

    document.getElementById('reset-conditions').addEventListener('click', resetConditions);
    window.addEventListener('hashchange', showView);
    showView();
  }

  // A result carries its submitted values only in this link's click handler.
  function resultActions(editor, submitted) {
    const actions = node('div', undefined, 'actions result-actions');
    const analyze = window.KYC.link('Analyze these conditions', '#stability', 'btn');
    analyze.id = 'analyze-result';
    analyze.addEventListener('click', function restoreSubmittedConditions() {
      editor.set(submitted);
      status(document.getElementById('profile-notice'), 'Using the conditions from your recommendation.');
    });
    actions.append(analyze);
    if (window.KYC.csrfToken()) {
      actions.append(window.KYC.link('Save from prediction history', '/dashboard#history', 'btn button-secondary'));
    }
    return actions;
  }

  function modelFacts(pairs) {
    const group = node('div', undefined, 'model-facts');
    for (const [heading, value] of pairs) {
      const fact = node('div', undefined, 'model-fact');
      fact.append(node('p', heading), node('strong', value));
      group.append(fact);
    }
    return group;
  }

  const featureName = key => field.find(spec => spec.name === key)?.label || label(key);
  return { render, loadProfile, field, garden, featureName, enablePredictorViews, resultActions, modelFacts };
})();
