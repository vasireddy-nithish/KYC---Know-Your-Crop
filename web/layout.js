'use strict';

// Only the shared navigation and header are built here. Each page owns its main content.
window.KYCLayout = (() => {
  const { $, roles, request, csrfToken } = window.KYC;
  const sidebar = $('sidebar');
  const topbar = $('topbar');
  const isGarden = ['/home-garden', '/api/garden/'].includes(location.pathname);
  const modelPage = isGarden ? '/home-garden' : '/field-crops';
  const groups = [
    ['Workspace', [['Overview', '/', 'overview'], ['Field Crops', '/field-crops', 'field'], ['Home Garden', '/home-garden', 'garden']]],
    ['Analytics', [['Model Insights', modelPage + '#insights', 'insights'], ['Stability Analysis', modelPage + '#stability', 'stability']]],
    ['Account', [['My Workspace', '/dashboard', 'workspace']]],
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
        // Keep a loaded profile and any edits when switching views in the same tool.
        if ((location.search || location.pathname === '/api/garden/') &&
            (isGarden || location.pathname === '/field-crops') && path.split('#')[0] === modelPage) {
          item.href = path.includes('#') ? '#' + path.split('#')[1] : '#predict';
        }
        item.dataset.page = path;
        item.innerHTML = icon(symbol);
        item.append(name);
        section.append(item);
      }
      navigation.append(section);
    }
    sidebar.append(navigation);
    sidebar.insertAdjacentHTML('beforeend', '<div class="account-box"><span class="account-icon">' + icon('user') +
      '</span><div><strong id="sidebar-account-name">Guest account</strong><span id="sidebar-account-role" hidden></span>' +
      '<a href="/dashboard#auth" id="sidebar-signin">Sign In / Register</a>' +
      '<button id="sidebar-logout" type="button" hidden>Sign out</button>' +
      '<p id="sidebar-message" role="status"></p></div></div>');
    topbar.innerHTML = '<div class="header-start"><button type="button" id="menu-toggle" class="menu-button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded="false">' +
      icon('menu') + '</button><nav class="breadcrumbs" aria-label="Breadcrumb"><a href="/">Workspace</a><span aria-hidden="true">/</span>' +
      '<strong id="breadcrumb-current" aria-current="page"></strong></nav></div>' +
      '<span id="health" class="health" role="status">Checking status&hellip;</span>';
  }

  // A fragment selects an analytics view. Other fragments point inside the current page.
  function updateNavigation() {
    let path = isGarden ? '/home-garden' : location.pathname;
    if (['/field-crops', '/home-garden'].includes(path) && ['#insights', '#stability'].includes(location.hash)) {
      path += location.hash;
    }
    for (const item of sidebar.querySelectorAll('.sidebar-nav a')) {
      if (item.dataset.page === path) {
        item.setAttribute('aria-current', 'page');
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

  function setAccount(account, displayName) {
    $('sidebar-account-name').textContent = account ? (displayName || account.email.split('@')[0]) : 'Guest account';
    $('sidebar-account-role').textContent = account ? roles[account.role] : '';
    $('sidebar-account-role').hidden = !account;
    $('sidebar-signin').hidden = Boolean(account);
    $('sidebar-logout').hidden = !account;
    $('sidebar-message').textContent = '';
  }

  async function loadAccount() {
    if (!csrfToken()) return;
    try {
      const account = await request('/api/auth/me');
      setAccount(account);
      const profile = await request('/api/profile');
      setAccount(account, profile?.display_name);
    } catch (error) {
      if (error.status === 401) setAccount(null);
      else $('sidebar-message').textContent = 'Account details unavailable.';
    }
  }

  async function signOut() {
    if ($('dashboard-logout')) {
      $('dashboard-logout').click();
      return;
    }
    $('sidebar-logout').disabled = true;
    try {
      await request('/api/auth/logout', { method: 'POST' });
      location.assign('/dashboard');
    } catch (error) {
      $('sidebar-message').textContent = error.message;
      $('sidebar-logout').disabled = false;
    }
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
        detail = 'Account and history features require a connected database.';
      } else if (health.status === 'ok' && health.field?.status === 'healthy' && health.garden?.status === 'ok') {
        const auth = await request('/api/auth/status');
        if (auth.status === 'ready') {
          message = 'System online';
          detail = 'MySQL connected. Accounts ready.';
        } else {
          message = 'Accounts unavailable';
          detail = 'MySQL connected. Account readiness requires attention.';
        }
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
  // The dashboard already fetches and refreshes its session and profile.
  if (location.pathname !== '/dashboard') loadAccount();
  $('menu-toggle').addEventListener('click', () => toggleSidebar(true));
  $('menu-close').addEventListener('click', () => toggleSidebar(false));
  $('sidebar-logout').addEventListener('click', signOut);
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
  return { setAccount };
})();
