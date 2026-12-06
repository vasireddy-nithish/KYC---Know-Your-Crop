'use strict';

window.KYC = (() => {
  const roles = {
    farmer: 'Farmer',
    home_gardener: 'Home Gardener',
    extension_officer: 'Agricultural Extension Officer',
    administrator: 'Administrator'
  };
  const models = {
    random_forest: 'Random Forest',
    decision_tree: 'Decision Tree',
    logistic_regression: 'Logistic Regression',
    knn: 'K-Nearest Neighbours',
    svm: 'Support Vector Machine',
    gaussian_naive_bayes: 'Gaussian Naive Bayes',
    gradient_boosting: 'Gradient Boosting'
  };

  const $ = id => document.getElementById(id);

  function node(tag, text, className) {
    const element = document.createElement(tag);
    if (text !== undefined) element.textContent = text;
    if (className) element.className = className;
    return element;
  }

  function button(text, onClick, className = 'button-secondary') {
    const element = node('button', text, className);
    element.type = 'button';
    element.addEventListener('click', onClick);
    return element;
  }

  function link(text, href, className) {
    const element = node('a', text, className);
    element.href = href;
    return element;
  }

  function detail(summary, content) {
    const element = node('details');
    element.append(node('summary', summary), content);
    return element;
  }

  function status(target, message, error = false) {
    target.classList.toggle('error', error);
    target.textContent = message;
  }

  function csrfToken() {
    const cookie = document.cookie.split('; ').find(value => value.startsWith('kyc_csrf='));
    return cookie ? cookie.slice('kyc_csrf='.length) : null;
  }

  async function request(path, { method = 'GET', body, signal } = {}) {
    const headers = new Headers({ Accept: 'application/json' });
    const csrf = csrfToken();
    if (csrf && !['GET', 'HEAD', 'OPTIONS'].includes(method)) {
      headers.set('X-CSRF-Token', csrf);
    }
    if (body !== undefined) headers.set('Content-Type', 'application/json');
    let response;
    try {
      response = await fetch(path, {
        method,
        headers,
        signal,
        body: body === undefined ? undefined : JSON.stringify(body)
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new Error('Could not reach the KYC server. Check your connection and try again.');
    }
    const json = await response.json().catch(() => null);
    if (!response.ok) {
      const message = Array.isArray(json?.detail)
        ? json.detail.map(item => {
          const field = item.loc?.slice(1).join(' › ');
          return field ? `${field} — ${item.msg}` : item.msg;
        }).join(' ')
        : (json?.detail?.message || json?.detail || response.statusText || 'The request could not be completed.');
      const error = new Error(typeof message === 'string' ? message : 'The request could not be completed.');
      error.status = response.status;
      error.code = json?.code;
      throw error;
    }
    return json;
  }

  function table(caption, headings, rows) {
    const element = node('table');
    element.append(node('caption', caption));
    const header = element.createTHead().insertRow();
    for (const heading of headings) {
      const cell = node('th', heading);
      cell.scope = 'col';
      header.append(cell);
    }
    const body = element.createTBody();
    for (const row of rows) {
      const tr = body.insertRow();
      for (const value of row) {
        const cell = tr.insertCell();
        if (value instanceof Node) cell.append(value);
        else cell.textContent = value ?? '—';
      }
    }
    const region = node('div', undefined, 'table-scroll');
    region.tabIndex = 0;
    region.setAttribute('role', 'region');
    region.setAttribute('aria-label', caption);
    region.append(element);
    return region;
  }

  function chart(label, values, max = 100) {
    const list = node('ul', undefined, 'bar-list');
    list.setAttribute('aria-label', label);
    for (const { name, value, text } of values) {
      const item = node('li');
      const description = node('div', undefined, 'bar-label');
      description.append(node('span', name), node('strong', text));
      const track = node('div', undefined, 'bar-track');
      track.setAttribute('aria-hidden', 'true');
      const fill = node('div', undefined, value < 0 ? 'bar-fill negative' : 'bar-fill');
      fill.style.width = `${Math.min(100, 100 * Math.abs(value) / max)}%`;
      track.append(fill);
      item.append(description, track);
      list.append(item);
    }
    return list;
  }

  function label(value) {
    return String(value ?? '').replaceAll('_', ' ');
  }

  const percent = ratio => Number.isFinite(ratio) ? `${(ratio * 100).toFixed(1)}%` : 'Unavailable';
  const number = (value, digits = 2) => Number.isFinite(value)
    ? new Intl.NumberFormat(undefined, { maximumFractionDigits: digits }).format(value)
    : 'Unavailable';
  const modelName = value => models[value] || label(value);
  const date = value => {
    const parsed = new Date(value);
    return value && !Number.isNaN(parsed.getTime()) ? parsed.toLocaleString() : 'Unavailable';
  };

  return { $, roles, node, link, button, detail, status, csrfToken, request, table, chart, label, percent, number, modelName, date };
})();
