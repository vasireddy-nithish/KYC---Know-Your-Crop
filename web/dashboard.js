'use strict';

const { $, roles, node, link, button, request, status, csrfToken, detail, table, label, percent, number, date, modelName } = window.KYC;
const { render, field, garden } = window.KYCConditions;
const api = '/api';
const authForm = $('auth-form');
const accountForm = $('account-form');
const profileForm = $('profiles-form');
const feedbackForm = $('feedback-form');
const savedForm = $('saved-form');
const shareForm = $('share-form');
const profileModule = $('profile-module');
const moduleNames = { field: 'Field crops', garden: 'Home garden' };
const toolPaths = { field: '/field-crops', garden: '/home-garden' };
const pageSize = 12;
const pages = new Map();
const comparison = new Map();
let registration = false;
let session;
let profileExists = false;
let profileId;
let profileEditor;
let feedbackId;
let savedEdit;
let sharePrediction;
let fieldRanges;
let gardenCategories = [];
let historyRequest = 0;
let caseRequest = 0;
let openCaseId;

const get = async path => {
  const identity = session;
  const result = await request(api + path);
  if (session !== identity) throw new DOMException('Session changed', 'AbortError');
  return result;
};
const change = (path, method, body) => request(api + path, { method, body });
const data = form => Object.fromEntries(new FormData(form));
const nameOf = key => moduleNames[key] ?? label(key);

async function loadPage(key, path, filters = {}) {
  const page = pages.get(key) ?? 0;
  const query = new URLSearchParams({ ...filters, limit: pageSize + 1, offset: page * pageSize });
  const results = await get(`${path}?${query}`);
  if (!results.length && page) {
    pages.set(key, page - 1);
    return loadPage(key, path, filters);
  }
  return { items: results.slice(0, pageSize), hasNext: results.length > pageSize, page };
}

function addPager(output, key, { page, hasNext }, loader) {
  if (!page && !hasNext) return;
  const move = offset => {
    pages.set(key, page + offset);
    operate($(`${key}-status`), loader, { success: '', pending: 'Loading page…' });
  };
  const nav = node('nav', undefined, 'actions');
  nav.setAttribute('aria-label', `Pages for ${key}`);
  if (page) nav.append(button('Previous page', () => move(-1)));
  nav.append(node('span', `Page ${page + 1}`));
  if (hasNext) nav.append(button('Next page', () => move(1)));
  output.append(nav);
}

function summarise(value) {
  if (value === true) return 'Yes';
  if (value === false) return 'No';
  if (Array.isArray(value)) return value.map(summarise).join(', ') || 'None';
  if (value && typeof value === 'object') return Object.entries(value).map(([key, item]) => `${label(key)} — ${summarise(item)}`).join(' · ');
  if (typeof value === 'number') return number(value, 3);
  return value || '—';
}

function jump(target, focus) {
  target.scrollIntoView({ block: 'start' });
  focus?.focus({ preventScroll: true });
}

function actions(...buttons) {
  const row = node('div', undefined, 'actions');
  row.append(...buttons);
  return row;
}

function record(title, description) {
  const container = node('article', undefined, 'record');
  container.append(node('h3', title));
  if (description) container.append(node('p', description, 'note'));
  return container;
}

async function operate(output, work, { control, success, pending = 'Working…' } = {}) {
  const identity = session;
  if (control) control.disabled = true;
  status(output, pending);
  try {
    await work();
    if (success !== undefined) status(output, success);
  } catch (error) {
    if (error.name === 'AbortError' || identity !== session) return;
    if (error.status === 401 && identity) {
      showSignedOut('Your session expired. Sign in again.');
    } else status(output, error.message, true);
  } finally {
    if (control) control.disabled = false;
  }
}

function clearLists() {
  for (const id of ['profiles-list', 'history-list', 'saved-list', 'feedback-list', 'cases-list', 'case-comparison', 'admin-overview', 'admin-users']) {
    $(id).replaceChildren();
  }
  for (const id of ['account', 'profiles', 'history', 'saved', 'feedback', 'cases', 'admin']) {
    status($(`${id}-status`), '');
  }
}

function showSignedOut(message = '') {
  session = undefined;
  window.KYCLayout.setAccount(null);
  pages.clear();
  comparison.clear();
  historyRequest += 1;
  $('workspace').hidden = true;
  $('auth').hidden = false;
  $('dashboard-heading').textContent = 'My Workspace';
  $('dashboard-intro').textContent = 'Sign in to save growing profiles, see your prediction history, or work on shared cases.';
  $('account-email').textContent = '';
  accountForm.reset();
  resetProfile();
  resetFeedback();
  resetSaved();
  resetShare();
  closeCase();
  clearLists();
  status($('dashboard-status'), message, message.startsWith('Your session'));
}

function showRegistration(create) {
  registration = create;
  $('auth-heading').textContent = create ? 'Create an account' : 'Sign in';
  $('auth-submit').textContent = create ? 'Create account' : 'Sign in';
  $('toggle-auth').textContent = create ? 'Use an existing account' : 'Create account';
  $('registration-role').hidden = !create;
  $('password-guidance').hidden = !create;
  const password = authForm.elements.password;
  password.minLength = create ? 12 : 0;
  password.autocomplete = create ? 'new-password' : 'current-password';
  status($('dashboard-status'), '');
}

$('toggle-auth').addEventListener('click', () => showRegistration(!registration));
authForm.addEventListener('submit', event => {
  event.preventDefault();
  const credentials = data(authForm);
  const body = registration ? credentials : { email: credentials.email, password: credentials.password };
  operate($('dashboard-status'), async () => {
    const identity = await change(registration ? '/auth/register' : '/auth/login', 'POST', body);
    authForm.reset();
    showRegistration(false);
    showWorkspace(identity);
  }, { control: $('auth-submit'), pending: registration ? 'Creating your account…' : 'Signing in…' });
});

async function showWorkspace(identity) {
  const initialSection = location.hash.slice(1);
  const loading = [];
  session = identity;
  window.KYCLayout.setAccount(identity);
  const role = identity.role;
  const grower = ['farmer', 'home_gardener'].includes(role);
  const cases = ['farmer', 'extension_officer'].includes(role);
  const admin = role === 'administrator';
  const module = role === 'home_gardener' ? 'garden' : 'field';
  const intro = {
    farmer: 'Manage field profiles, review crop recommendations, and share selected cases with an extension officer.',
    home_gardener: 'Manage growing spaces and review plant recommendations and garden stability tests.',
    extension_officer: 'Review cases farmers have shared with you and record advisory notes.',
    administrator: 'Review system health, usage, reference imports, and user access.'
  };
  $('auth').hidden = true;
  $('workspace').hidden = false;
  $('dashboard-heading').textContent = `${roles[role] ?? 'User'} dashboard`;
  $('dashboard-intro').textContent = intro[role] ?? 'Manage your account and feedback.';
  $('account-email').textContent = identity.email;
  $('profiles').hidden = !grower;
  $('history').hidden = !grower;
  $('saved').hidden = !grower;
  $('cases').hidden = !cases;
  $('admin').hidden = !admin;
  $('cases-description').textContent = role === 'farmer'
    ? 'Share a field result from your history with one extension officer. Sharing grants access to that result and its growing measurements.'
    : 'Open a shared case to inspect its measurements, model results, training-support warnings, and notes.';
  const nav = $('dashboard-nav');
  nav.replaceChildren(link('User profile', '#account-profile'), link('Feedback', '#feedback'));
  if (grower) nav.append(link('Growing profiles', '#profiles'), link('History', '#history'), link('Saved predictions', '#saved'));
  if (cases) nav.append(link('Shared cases', '#cases'));
  if (admin) nav.append(link('Administration', '#admin'));
  if (grower) nav.append(link(`Open ${nameOf(module)}`, toolPaths[module], 'btn'));
  const logout = button('Sign out', () => operate($('dashboard-status'), async () => {
    await change('/auth/logout', 'POST');
    showSignedOut('Signed out.');
  }, { control: logout, pending: 'Signing out…' }));
  logout.id = 'dashboard-logout';
  nav.append(logout);
  status($('dashboard-status'), '');
  loading.push(operate($('account-status'), loadAccount, { success: '', pending: 'Loading your profile…' }));
  loading.push(operate($('feedback-status'), loadFeedback, { success: '', pending: 'Loading your feedback…' }));
  if (grower) {
    profileModule.value = module;
    $('history-module').value = module;
    resetProfile(module);
    loading.push(operate($('profiles-status'), loadProfiles, { success: '', pending: 'Loading growing profiles…' }));
    loading.push(operate($('history-status'), loadHistory, { success: '', pending: 'Loading prediction history…' }));
    loading.push(operate($('saved-status'), loadSaved, { success: '', pending: 'Loading saved predictions…' }));
  }
  if (cases) loading.push(operate($('cases-status'), loadCases, { success: '', pending: 'Loading shared cases…' }));
  if (admin) loading.push(operate($('admin-status'), loadAdmin, { success: '', pending: 'Loading administration…' }));
  // The browser cannot jump to a role section until its content becomes visible.
  await Promise.all(loading);
  const section = $(initialSection);
  if (session === identity && location.hash.slice(1) === initialSection &&
      section?.classList.contains('dashboard-section') && !section.hidden) {
    section.scrollIntoView();
  }
}

async function loadAccount() {
  const profile = await get('/profile');
  if (!session) return;
  window.KYCLayout.setAccount(session, profile?.display_name);
  profileExists = Boolean(profile);
  for (const key of ['display_name', 'location', 'bio']) accountForm.elements[key].value = profile?.[key] ?? '';
  $('account-submit').textContent = profileExists ? 'Update profile' : 'Create profile';
  $('account-delete').hidden = !profileExists;
}

accountForm.addEventListener('submit', event => {
  event.preventDefault();
  const body = data(accountForm);
  operate($('account-status'), async () => {
    await change('/profile', profileExists ? 'PATCH' : 'POST', body);
    await loadAccount();
  }, { control: $('account-submit'), success: 'Profile saved.' });
});

$('account-delete').addEventListener('click', () => {
  if (!confirm('Delete the display name, location, and bio from your profile?')) return;
  operate($('account-status'), async () => {
    await change('/profile', 'DELETE');
    await loadAccount();
  }, { control: $('account-delete'), success: 'Profile deleted.' });
});

function resetProfile(module = profileModule.value, values = {}) {
  profileId = undefined;
  profileModule.disabled = false;
  profileModule.value = module;
  profileForm.elements.name.value = '';
  profileEditor = render($('profile-inputs'), module, { categories: gardenCategories, values });
  if (fieldRanges && module === 'field') profileEditor.setBounds(fieldRanges);
  $('profiles-submit').textContent = 'Save new profile';
  $('profiles-cancel').hidden = true;
}

profileModule.addEventListener('change', () => {
  const name = profileForm.elements.name.value;
  resetProfile();
  profileForm.elements.name.value = name;
});
$('profiles-cancel').addEventListener('click', () => resetProfile());

function editProfile(item) {
  resetProfile(item.module, item.inputs);
  profileId = item.id;
  profileModule.disabled = true;
  profileForm.elements.name.value = item.name;
  $('profiles-submit').textContent = 'Update growing profile';
  $('profiles-cancel').hidden = false;
  jump($('profiles'), profileForm.elements.name);
}

async function loadProfiles() {
  const page = await loadPage('profiles', '/profiles');
  const { items } = page;
  if (!session) return;
  const output = $('profiles-list');
  output.replaceChildren();
  if (!items.length) output.append(node('p', 'No growing profiles saved yet.', 'note'));
  for (const item of items) {
    const card = record(item.name, nameOf(item.module));
    const remove = button('Delete', () => {
      if (!confirm(`Delete the growing profile “${item.name}”?`)) return;
      operate($('profiles-status'), async () => {
        await change(`/profiles/${item.id}`, 'DELETE');
        if (profileId === item.id) resetProfile();
        await loadProfiles();
      }, { control: remove, success: 'Growing profile deleted.' });
    }, 'button-danger');
    card.append(detail('View growing conditions', growingConditions(item.module, item.inputs)),
      actions(link('Open recommendation form', `${toolPaths[item.module]}?profile=${encodeURIComponent(item.id)}`, 'btn button-secondary'),
      button('Edit', () => editProfile(item)), remove));
    output.append(card);
  }
  addPager(output, 'profiles', page, loadProfiles);
}

profileForm.addEventListener('submit', event => {
  event.preventDefault();
  const module = profileModule.value;
  const body = { name: profileForm.elements.name.value, inputs: profileEditor.read() };
  operate($('profiles-status'), async () => {
    if (profileId !== undefined) await change(`/profiles/${profileId}`, 'PATCH', body);
    else await change('/profiles', 'POST', { ...body, module });
    resetProfile(module);
    await loadProfiles();
  }, { control: $('profiles-submit'), success: 'Growing profile saved.' });
});

function resetFeedback() {
  feedbackId = undefined;
  feedbackForm.reset();
  $('feedback-submit').textContent = 'Add feedback';
  $('feedback-cancel').hidden = true;
}

$('feedback-cancel').addEventListener('click', resetFeedback);

async function loadFeedback() {
  const page = await loadPage('feedback', '/feedback');
  const { items } = page;
  if (!session) return;
  const output = $('feedback-list');
  output.replaceChildren();
  if (!items.length) output.append(node('p', 'No feedback submitted yet.', 'note'));
  for (const item of items) {
    const card = record(item.subject, date(item.created_at));
    const edit = button('Edit', () => {
      feedbackId = item.id;
      feedbackForm.elements.subject.value = item.subject;
      feedbackForm.elements.message.value = item.message;
      $('feedback-submit').textContent = 'Update feedback';
      $('feedback-cancel').hidden = false;
      jump($('feedback'), feedbackForm.elements.subject);
    });
    const remove = button('Delete', () => {
      if (!confirm(`Delete the feedback “${item.subject}”?`)) return;
      operate($('feedback-status'), async () => {
        await change(`/feedback/${item.id}`, 'DELETE');
        if (feedbackId === item.id) resetFeedback();
        await loadFeedback();
      }, { control: remove, success: 'Feedback deleted.' });
    }, 'button-danger');
    card.append(node('p', item.message), actions(edit, remove));
    output.append(card);
  }
  addPager(output, 'feedback', page, loadFeedback);
}

feedbackForm.addEventListener('submit', event => {
  event.preventDefault();
  const body = data(feedbackForm);
  operate($('feedback-status'), async () => {
    if (feedbackId !== undefined) await change(`/feedback/${feedbackId}`, 'PATCH', body);
    else await change('/feedback', 'POST', body);
    resetFeedback();
    await loadFeedback();
  }, { control: $('feedback-submit'), success: 'Feedback saved.' });
});

function predictionTitle(item) {
  const result = item.result ?? {};
  const name = result.recommended_crop ?? result.baseline?.recommended_crop ?? result.matches?.[0]?.common_name;
  return `${nameOf(item.module)} ${item.action === 'robustness' ? 'stability' : 'recommendation'}${name ? ` — ${name}` : ''}`;
}

function growingConditions(module, inputs) {
  const specs = module === 'field' ? field : garden;
  return table('Growing conditions', ['Measurement', 'Value'],
    Object.entries(inputs ?? {}).map(([key, value]) => [specs.find(spec => spec.name === key)?.label ?? label(key), summarise(value)]));
}

function predictionView(item) {
  const panel = node('div');
  panel.append(growingConditions(item.module, item.inputs));
  const result = item.result ?? {};
  const original = result.baseline ?? result;
  if (original.warnings?.length) {
    const list = node('ul', undefined, 'warning');
    for (const warning of original.warnings) list.append(node('li', warning));
    panel.append(list);
  }
  if (original.top_predictions?.length) {
    panel.append(table('Ranked crop results', ['Crop', 'Classifier probability'],
      original.top_predictions.map(crop => [crop.crop, `${number(crop.probability)}%`])));
  }
  if (original.matches?.length) {
    panel.append(table('Ranked plant results', ['Plant', 'Synthetic-rule score'],
      original.matches.map(plant => [plant.common_name, number(plant.score, 3)])));
  }
  if (item.action === 'robustness') {
    panel.append(table('Simulation results', ['Measure', 'Result'], [
      ['Measured stability', summarise(result.stability)],
      ['First choice retained', percent(result.top1_retention)],
      ['Original top three retained', percent(result.top3_retention ?? result.exact_top3_retention)],
      ['Trials within training support', percent(result.support_retention)],
      ['Valid trials', summarise(result.valid_trials ?? result.trials)]
    ]));
    if (result.warnings?.length && result.baseline) panel.append(node('p', result.warnings.join(' '), 'warning'));
  }
  panel.append(detail('Full prediction record', node('pre', JSON.stringify(result, null, 2))));
  return panel;
}

async function loadHistory() {
  const current = ++historyRequest;
  const module = $('history-module').value;
  const page = await loadPage('history', '/history', module ? { module } : {});
  const { items } = page;
  if (!session || current !== historyRequest) return;
  const output = $('history-list');
  output.replaceChildren();
  if (!items.length) output.append(node('p', 'No results in this history yet.', 'note'));
  for (const item of items) {
    const card = record(predictionTitle(item), `${date(item.created_at)} · ${modelName(item.model)}`);
    const controls = actions(button('Save', () => editSaved({ prediction_id: item.id, label: predictionTitle(item).slice(0, 100) })));
    if (item.module === 'field' && session.role === 'farmer') controls.append(button('Share with an officer', () => editShare(item)));
    const remove = button('Remove from history', () => {
      if (!confirm('Remove this result from your history and revoke access to any shared case?')) return;
      operate($('history-status'), async () => {
        await change(`/history/${item.id}`, 'DELETE');
        if (savedEdit?.prediction_id === item.id) resetSaved();
        if (sharePrediction?.id === item.id) resetShare();
        await Promise.all([loadHistory(), loadSaved(), session?.role === 'farmer' ? loadCases() : Promise.resolve()]);
      }, { control: remove, success: 'Result removed from history.' });
    }, 'button-danger');
    controls.append(remove);
    card.append(detail('View measurements and results', predictionView(item)), controls);
    output.append(card);
  }
  addPager(output, 'history', page, loadHistory);
}

$('history-module').addEventListener('change', () => {
  pages.delete('history');
  operate($('history-status'), loadHistory, { success: '', pending: 'Loading prediction history…' });
});

function resetSaved() {
  savedEdit = undefined;
  savedForm.reset();
  savedForm.hidden = true;
}

function editSaved(item) {
  savedEdit = item;
  savedForm.hidden = false;
  savedForm.elements.label.value = item.label ?? '';
  savedForm.elements.notes.value = item.notes ?? '';
  $('saved-selection').textContent = item.id ? 'Edit the saved label and notes.' : 'Save a label and notes for this history result.';
  $('saved-submit').textContent = item.id ? 'Update saved prediction' : 'Save prediction';
  jump($('saved'), savedForm.elements.label);
}

$('saved-cancel').addEventListener('click', resetSaved);
savedForm.addEventListener('submit', event => {
  event.preventDefault();
  const item = savedEdit;
  const body = data(savedForm);
  operate($('saved-status'), async () => {
    if (item.id) await change(`/saved-predictions/${item.id}`, 'PATCH', body);
    else await change('/saved-predictions', 'POST', { ...body, prediction_id: item.prediction_id });
    resetSaved();
    await loadSaved();
  }, { control: $('saved-submit'), success: 'Saved prediction updated.' });
});

async function loadSaved() {
  const page = await loadPage('saved', '/saved-predictions');
  const { items } = page;
  if (!session) return;
  const output = $('saved-list');
  output.replaceChildren();
  if (!items.length) output.append(node('p', 'Use Save next to a history result to add it here.', 'note'));
  for (const item of items) {
    const card = record(item.label, `${nameOf(item.module)} · ${date(item.created_at)}`);
    const result = node('div', undefined, 'results');
    result.setAttribute('aria-live', 'polite');
    const view = button('View result', () => operate(result, async () => {
      result.replaceChildren(predictionView(await get(`/history/${item.prediction_id}`)));
    }, { control: view, pending: 'Loading prediction…' }));
    const remove = button('Delete saved prediction', () => {
      if (!confirm(`Delete the saved label and notes for “${item.label}”?`)) return;
      operate($('saved-status'), async () => {
        await change(`/saved-predictions/${item.id}`, 'DELETE');
        if (savedEdit?.id === item.id) resetSaved();
        await loadSaved();
      }, { control: remove, success: 'Saved prediction deleted.' });
    }, 'button-danger');
    if (item.notes) card.append(node('p', item.notes, 'note'));
    card.append(actions(view, button('Edit label or notes', () => editSaved(item)), remove), result);
    output.append(card);
  }
  addPager(output, 'saved', page, loadSaved);
}

function resetShare() {
  sharePrediction = undefined;
  shareForm.hidden = true;
  $('share-officer').replaceChildren();
}

function editShare(item) {
  sharePrediction = item;
  const submit = shareForm.querySelector('button[type="submit"]');
  shareForm.hidden = false;
  $('share-selection').textContent = predictionTitle(item);
  $('share-officer').replaceChildren(new Option('Choose an officer', ''));
  jump($('cases'), $('share-officer'));
  operate($('cases-status'), async () => {
    const officers = await get('/officers?limit=100');
    for (const officer of officers) $('share-officer').add(new Option(officer.display_name, officer.id));
    status($('cases-status'), officers.length ? '' : 'No extension officers are currently available.');
  }, { control: submit, pending: 'Loading available officers…' });
}

$('share-cancel').addEventListener('click', resetShare);
shareForm.addEventListener('submit', event => {
  event.preventDefault();
  if (!sharePrediction) return;
  const body = { prediction_id: sharePrediction.id, officer_id: Number($('share-officer').value) };
  operate($('cases-status'), async () => {
    const shared = await change('/cases', 'POST', body);
    resetShare();
    await loadCases();
    await showCase(shared.id);
  }, { control: shareForm.querySelector('button[type="submit"]'), success: 'Field case shared.' });
});

async function loadCases() {
  const page = await loadPage('cases', '/cases');
  const { items } = page;
  if (!session) return;
  const output = $('cases-list');
  output.replaceChildren();
  if (!items.length) output.append(node('p', 'No shared cases yet.', 'note'));
  for (const item of items) {
    const title = session.role === 'farmer' ? `Shared case ${item.id} · Officer ${item.officer_id}` : `Shared case ${item.id} · Farmer ${item.farmer_id}`;
    const card = record(title, date(item.created_at));
    const view = button('Open case', () => operate($('cases-status'), () => showCase(item.id), { control: view, success: '' }));
    const controls = actions(view);
    if (session.role === 'extension_officer') {
      const compare = button('Compare case', () => operate($('cases-status'), async () => {
        if (comparison.has(item.id)) comparison.delete(item.id);
        else {
          if (comparison.size >= 2) throw new Error('Remove a case from the comparison before adding another.');
          const candidate = await get(`/cases/${item.id}`);
          if (comparison.size >= 2) throw new Error('Remove a case from the comparison before adding another.');
          comparison.set(item.id, candidate);
        }
        compare.setAttribute('aria-pressed', String(comparison.has(item.id)));
        showComparison();
      }, { control: compare, success: '' }));
      compare.setAttribute('aria-pressed', String(comparison.has(item.id)));
      controls.append(compare);
    }
    if (session.role === 'farmer') {
      const remove = button('Revoke access', () => {
        if (!confirm(`Revoke the officer’s access to case ${item.id}? Advisory notes attached to this share will be removed.`)) return;
        operate($('cases-status'), async () => {
          await change(`/cases/${item.id}`, 'DELETE');
          if (openCaseId === item.id) closeCase();
          await loadCases();
        }, { control: remove, success: 'Officer access revoked.' });
      }, 'button-danger');
      controls.append(remove);
    }
    card.append(controls);
    output.append(card);
  }
  addPager(output, 'cases', page, loadCases);
}

function showComparison() {
  const output = $('case-comparison');
  output.replaceChildren();
  if (comparison.size < 2) {
    if (comparison.size) output.append(node('p', 'Select one more shared case to compare crop results.', 'note'));
    return;
  }
  const cases = [...comparison.values()];
  const body = [
    ['Top crop', item => (item.result.baseline ?? item.result).recommended_crop],
    ['Ranked crops', item => (item.result.baseline ?? item.result).top_predictions?.map(crop => `${crop.crop} (${number(crop.probability)}%)`).join(', ')],
    ['Training support', item => label((item.result.baseline ?? item.result).training_support?.status)],
    ['First choice retained', item => percent(item.result.top1_retention)],
    ...field.map(spec => [spec.label, item => summarise(item.inputs[spec.name])])
  ];
  const clear = button('Clear comparison', () => {
    comparison.clear();
    for (const control of $('cases-list').querySelectorAll('button[aria-pressed]')) control.setAttribute('aria-pressed', 'false');
    showComparison();
  });
  output.append(table('Crop suitability across selected cases', ['Measure', ...cases.map(item => `Case ${item.id}`)],
    body.map(([name, value]) => [name, ...cases.map(item => value(item.prediction))])), clear);
}

function advisoryForm(caseId, note) {
  const form = node('form', undefined, 'stack');
  const wrapper = node('label', 'Advisory note');
  const text = node('textarea');
  text.rows = 3;
  text.required = true;
  text.maxLength = 2000;
  text.value = note?.message ?? '';
  wrapper.append(text);
  const submit = node('button', note ? 'Update advisory note' : 'Add advisory note');
  submit.type = 'submit';
  form.append(wrapper, actions(submit));
  if (note) form.querySelector('.actions').append(button('Cancel edit', () => form.remove()));
  form.addEventListener('submit', event => {
    event.preventDefault();
    const path = `/cases/${caseId}/notes${note ? `/${note.id}` : ''}`;
    operate($('cases-status'), async () => {
      await change(path, note ? 'PATCH' : 'POST', { message: text.value });
      if (openCaseId === caseId) await showCase(caseId);
    }, { control: submit, success: 'Advisory note saved.' });
  });
  return form;
}

function closeCase() {
  caseRequest += 1;
  openCaseId = undefined;
  const output = $('case-detail');
  output.hidden = true;
  output.removeAttribute('aria-busy');
  output.replaceChildren();
}

async function showCase(id) {
  const current = ++caseRequest;
  openCaseId = id;
  const output = $('case-detail');
  output.replaceChildren(node('p', 'Loading shared case…', 'note'));
  output.setAttribute('aria-busy', 'true');
  output.hidden = false;
  let item;
  try {
    item = await get(`/cases/${id}`);
  } catch (error) {
    if (current !== caseRequest) return;
    closeCase();
    throw error;
  }
  if (current !== caseRequest) return;
  output.removeAttribute('aria-busy');
  const heading = node('h3', `Case ${item.id} — ${predictionTitle(item.prediction)}`);
  heading.tabIndex = -1;
  output.replaceChildren(heading, predictionView(item.prediction), node('h3', 'Advisory notes'));
  if (session?.role === 'extension_officer') output.append(advisoryForm(id));
  if (!item.notes.length) output.append(node('p', 'No advisory notes yet.', 'note'));
  for (const note of item.notes) {
    const card = record('Advisory note', date(note.updated_at ?? note.created_at));
    card.append(node('p', note.message));
    if (session?.role === 'extension_officer') {
      const edit = button('Edit advisory note', () => {
        const prior = card.querySelector('form');
        prior?.remove();
        const form = advisoryForm(id, note);
        card.append(form);
        form.querySelector('textarea').focus();
      });
      const remove = button('Delete advisory note', () => {
        if (!confirm('Delete this advisory note?')) return;
        operate($('cases-status'), async () => {
          await change(`/cases/${id}/notes/${note.id}`, 'DELETE');
          if (openCaseId === id) await showCase(id);
        }, { control: remove, success: 'Advisory note deleted.' });
      }, 'button-danger');
      card.append(actions(edit, remove));
    }
    output.append(card);
  }
  jump(output, heading);
}

function manageUser(item) {
  const card = record(item.email, `Account ${item.id} · ${date(item.created_at)}`);
  if (item.id === session.id) {
    card.append(node('p', 'Your administrator account.', 'note'));
    return card;
  }
  const form = node('form', undefined, 'stack');
  const roleLabel = node('label', 'Role');
  const roleSelect = node('select');
  for (const [key, name] of Object.entries(roles)) roleSelect.add(new Option(name, key));
  roleSelect.value = item.role;
  roleLabel.append(roleSelect);
  const flag = node('input');
  flag.type = 'checkbox';
  flag.checked = item.active;
  const flagLabel = node('label', undefined, 'check-label');
  flagLabel.append(flag, node('span', 'Active account'));
  const submit = node('button', 'Update access');
  submit.type = 'submit';
  form.append(roleLabel, flagLabel, actions(submit));
  form.addEventListener('submit', event => {
    event.preventDefault();
    if ((roleSelect.value !== item.role || flag.checked !== item.active) && !confirm(`Change access for ${item.email}?`)) return;
    operate($('admin-status'), async () => {
      await change(`/admin/users/${item.id}`, 'PATCH', { role: roleSelect.value, active: flag.checked });
      await loadAdmin();
    }, { control: submit, success: 'Account access updated.' });
  });
  card.append(form);
  return card;
}

async function loadAdmin() {
  const [overview, page, checks, fieldModel, gardenModel] = await Promise.all([
    get('/admin/overview').catch(error => ({ error })),
    loadPage('admin', '/admin/users'),
    request('/health').catch(error => ({ error })),
    get('/field/metadata').catch(() => null),
    get('/garden/metadata').catch(() => null)
  ]);
  if (!session) return;
  const output = $('admin-overview');
  const messages = [
    ['Platform', checks.error?.message ?? label(checks.status)],
    ['Field model', checks.field?.status ?? 'Unavailable'],
    ['Garden model', checks.garden?.status ?? 'Unavailable'],
    ['Database reporting', overview.error?.message ?? label(overview.database.status)]
  ];
  output.replaceChildren(table('Current service checks', ['Check', 'Result'], messages));
  if (!overview.error) output.append(
    table('Database health', ['Check', 'Result'], Object.entries(overview.database).map(([key, value]) => [label(key), summarise(value)])),
    table('Aggregate prediction usage', ['Module', 'Action', 'Count'], overview.usage.map(item => [nameOf(item.module), label(item.action), item.count])),
    table('Active accounts by role', ['Role', 'Count'], Object.entries(overview.active_accounts).map(([role, count]) => [roles[role], count])),
    table('Reference dataset imports', ['Dataset', 'Rows', 'Imported', 'SHA-256'], overview.dataset_imports.map(item => [
      label(item.name), item.row_count, date(item.imported_at), item.sha256
    ]))
  );
  if (overview.errors) {
    const counts = Object.entries(overview.errors);
    output.append(counts.length
      ? table('Server errors since startup', ['Error code', 'Count'], counts.map(([code, count]) => [label(code), count]))
      : node('p', 'No server errors recorded since startup.', 'note'));
  }
  const selectedField = fieldModel?.metrics?.find(item => item.model === fieldModel.selected_model);
  const selectedGarden = gardenModel?.evaluation?.find(item => item.model === gardenModel.selected_model);
  output.append(table('Selected model performance', ['Module', 'Classifier', 'Held-out evaluation measure', 'Result'], [
    ['Field crops', modelName(fieldModel?.selected_model), 'Macro F1', percent(selectedField?.test_macro_f1)],
    ['Home garden', modelName(gardenModel?.selected_model), 'Synthetic-label average precision', percent(selectedGarden?.test_ap)]
  ]));
  const accounts = $('admin-users');
  accounts.replaceChildren(node('h3', 'User access'));
  for (const item of page.items) accounts.append(manageUser(item));
  addPager(accounts, 'admin', page, loadAdmin);
}

$('admin-refresh').addEventListener('click', () => {
  operate($('admin-status'), loadAdmin, { control: $('admin-refresh'), success: 'Monitoring checks refreshed.' });
});

request('/api/field/metadata').then(metadata => {
  fieldRanges = metadata.physical_ranges;
  if (fieldRanges && profileEditor && profileModule.value === 'field') profileEditor.setBounds(fieldRanges);
}).catch(() => {});

request('/api/garden/metadata').then(metadata => {
  gardenCategories = metadata.categories;
  profileEditor?.addCategories(gardenCategories);
}).catch(() => {});

async function startDashboard() {
  if (csrfToken()) {
    try {
      showWorkspace(await get('/auth/me'));
      return;
    } catch (error) {
      if (error.status !== 401) {
        showSignedOut();
        status($('dashboard-status'), error.message, true);
        return;
      }
    }
  }
  showSignedOut();
  try {
    const readiness = await get('/auth/status');
    if (readiness.status === 'disabled') status($('dashboard-status'), 'Account features require MySQL. The recommendation pages are available.');
    if (readiness.status === 'migration_required') status($('dashboard-status'), 'Database migrations are required to enable accounts.', true);
  } catch (statusError) {
    if (statusError.name !== 'AbortError') status($('dashboard-status'), statusError.message, true);
  }
}

startDashboard();
