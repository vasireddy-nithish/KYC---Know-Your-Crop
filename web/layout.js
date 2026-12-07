'use strict';

// Only the shared navigation and header are built here. Each page owns its main content.
(() => {
  const { $, request } = window.KYC;
  const sidebar = $('sidebar');
  const topbar = $('topbar');
  const isGarden = ['/home-garden', '/api/garden/'].includes(location.pathname);
  const modelPage = isGarden ? '/home-garden' : '/field-crops';
  const groups = [
    ['Workspace', [['Overview', '/', 'overview'], ['Field Crops', '/field-crops', 'field'], ['Home Garden', '/home-garden', 'garden'], ['Plant Catalogue', '/plant-catalogue', 'leaf']]],
    ['Analytics', [['Model Insights', modelPage + '#insights', 'insights']]],
    ['History Usage', [['Field Prediction History', '/field-history', 'workspace'], ['Garden Prediction History', '/garden-history', 'workspace']]],
    ['Developers', [['API Documentation', '/docs', 'docs']]]
  ];

  // Icon names come only from the fixed navigation list and the local icon sheet.
  function icon(name) {
    return '<svg class="icon" aria-hidden="true"><use href="/assets/icons.svg#' + name + '"></use></svg>';
  }

  function buildLayout() {
    sidebar.innerHTML = '<div class="brand-row"><a class="brand" href="/">' + icon('leaf') +
      '<span><strong>KYC</strong><small>Know Your Crop</small></span></a>' +
      '<button id="menu-close" class="menu-button" type="button" aria-label="Close navigation">' + icon('close') + '</button></div>';
    const navigation = document.createElement('nav');
    navigation.className = 'sidebar-nav';
    navigation.setAttribute('aria-label', 'KYC navigation');
    for (const [group, items] of groups) {
      const section = document.createElement('div');
      section.className = 'nav-group';
      const heading = document.createElement('p');
      heading.textContent = group;
      section.append(heading);
      for (const [name, path, symbol] of items) {
        const item = document.createElement('a');
        item.href = path;
        item.dataset.page = path;
        item.innerHTML = icon(symbol);
        item.append(name);
        section.append(item);
      }
      navigation.append(section);
    }
    sidebar.append(navigation);
    topbar.innerHTML = '<div class="header-start"><button type="button" id="menu-toggle" class="menu-button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded="false">' +
      icon('menu') + '</button><nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/" id="breadcrumb-group">Workspace</a><span aria-hidden="true">/</span>' +
      '<strong id="breadcrumb-current" aria-current="page"></strong></nav></div>' +
      '<span id="health" class="health" role="status">Checking status&hellip;</span>';
  }

  // A fragment selects an analytics view. Other fragments point inside the current page.
  function updateNavigation() {
    let path = isGarden ? '/home-garden' : location.pathname;
    if (['/field-crops', '/home-garden'].includes(path) && location.hash === '#insights') {
      path += location.hash;
    }
    for (const item of sidebar.querySelectorAll('.sidebar-nav a')) {
      if (item.dataset.page === path) {
        item.setAttribute('aria-current', 'page');
        $('breadcrumb-group').textContent = item.parentElement.querySelector('p').textContent;
        $('breadcrumb-current').textContent = item.textContent;
      } else {
        item.removeAttribute('aria-current');
      }
    }
  }

  // While the mobile menu is open, keyboard focus stays in the sidebar.
  function toggleSidebar(open) {
    document.body.classList.toggle('menu-open', open);
    $('menu-toggle').setAttribute('aria-expanded', String(open));
    $('main').inert = open;
    topbar.inert = open;
    document.querySelector('.skip-link').inert = open;
    if (open) $('menu-close').focus();
    else if ($('menu-toggle').offsetWidth) $('menu-toggle').focus();
  }

  // The platform health response includes both models and the database.
  async function loadSystemStatus() {
    const badge = $('health');
    let message = 'Service limited';
    let detail = 'One or more KYC services are unavailable.';
    try {
      const health = await request('/health');
      if (health.database?.status !== 'connected') {
        message = health.database?.status === 'disabled' ? 'Database disabled' : 'Database unavailable';
        detail = 'Prediction history requires a connected database.';
      } else if (health.status === 'ok' && health.field?.status === 'healthy' && health.garden?.status === 'ok') {
        message = 'System online';
        detail = 'Both models and MySQL are ready.';
      }
    } catch (error) {
      message = 'Status unavailable';
      detail = error.message;
    }
    badge.textContent = message;
    badge.title = detail;
    badge.setAttribute('aria-label', message + '. ' + detail);
    badge.classList.toggle('online', message === 'System online');
  }

  buildLayout();
  updateNavigation();
  loadSystemStatus();
  $('menu-toggle').addEventListener('click', () => toggleSidebar(true));
  $('menu-close').addEventListener('click', () => toggleSidebar(false));
  sidebar.addEventListener('click', event => {
    if (event.target.closest('a') && document.body.classList.contains('menu-open')) toggleSidebar(false);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && document.body.classList.contains('menu-open')) toggleSidebar(false);
  });
  window.matchMedia('(max-width: 900px)').addEventListener('change', () => {
    if (document.body.classList.contains('menu-open')) toggleSidebar(false);
  });
  // Skip directly to main without replacing an active analytics fragment.
  document.querySelector('.skip-link').addEventListener('click', event => {
    event.preventDefault();
    $('main').focus();
    $('main').scrollIntoView();
  });
  window.addEventListener('hashchange', updateNavigation);
  window.addEventListener('pageshow', event => {
    if (event.persisted) location.reload();
  });
})();
