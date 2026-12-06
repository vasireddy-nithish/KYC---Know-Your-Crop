import { spawn, spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, realpathSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { basename, dirname, resolve } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import assert from 'node:assert/strict';
import { randomBytes } from 'node:crypto';
import { fileURLToPath } from 'node:url';

const env = process.env;
const portNumber = Number(env.KYC_QA_BROWSER_PORT || '8002');
assert(Number.isInteger(portNumber) && portNumber > 8001 && portNumber < 65536);
assert.equal(env.KYC_QA_BROWSER_CONFIRM_ISOLATED, '1', 'Use a separately started test-only application.');
assert.equal(env.KYC_DB_MODE, 'mysql');
assert.equal(env.KYC_DB_HOST, '127.0.0.1');
assert(Number(env.KYC_DB_PORT) > 3306, 'Use a separate localhost MySQL instance.');
assert.match(env.KYC_DB_NAME ?? '', /^[a-zA-Z0-9_]+_test$/);
assert.equal(env.KYC_DB_NAME, env.KYC_DB_LIVE_TEST_NAME);
assert(env.KYC_DB_USER && env.KYC_DB_PASSWORD, 'Set dedicated MySQL credentials in the test shell.');
const base = 'http://127.0.0.1:' + portNumber;
const output = dirname(fileURLToPath(import.meta.url));
const tempRoot = realpathSync(tmpdir());
const profile = mkdtempSync(resolve(tempRoot, 'kyc-browser-qa-'));
const chrome = spawn('C:/Program Files/Google/Chrome/Application/chrome.exe', [
  '--headless=new', '--disable-gpu', '--disable-extensions', '--no-first-run', '--no-default-browser-check',
  '--disable-background-networking', '--remote-debugging-port=0', '--window-size=1366,900',
  '--user-data-dir=' + profile, 'about:blank'
], { stdio: ['ignore', 'ignore', 'pipe'], windowsHide: true });
chrome.stderr.on('data', () => {});

async function until(fn, label, timeout = 15000) {
  const end = Date.now() + timeout;
  while (Date.now() < end) {
    const value = await fn();
    if (value) return value;
    await delay(100);
  }
  throw new Error('Timed out: ' + label);
}
const exceptions = [];
const respond = [];
const expectedFailures = [];
const cacheResponses = [];
const failed = [];
const consoleErrors = [];
const requests = [];
const pending = new Map();
const urls = new Map();
const evidence = [];
let confirmNext = true;
const log = message => { evidence.push(message); console.log(message); };
let socket;
let id = 0;
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const next = ++id;
    const timer = setTimeout(() => reject(new Error('No CDP response for ' + method)), 5000);
    pending.set(next, { resolve: value => { clearTimeout(timer); resolve(value); }, reject: error => { clearTimeout(timer); reject(error); } });
    socket.send(JSON.stringify({ id: next, method, params }));
  });
}
async function evaluate(expression) {
  const result = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true, userGesture: true });
  if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
  return result.result.value;
}
const js = code => evaluate('(() => {' + code + '})()');
const selector = s => 'document.querySelector(' + JSON.stringify(s) + ')';
const visible = s => until(() => js('const item=' + selector(s) + ';return !!(item && item.getClientRects().length)'), s);
const waitText = (s, phrase) => until(() => js('return ' + selector(s) + '?.textContent.toLowerCase().includes(' + JSON.stringify(phrase.toLowerCase()) + ')'), s + ' includes ' + phrase, 25000);
const set = (s, v) => js('const item=' + selector(s) + ';item.value=' + JSON.stringify(v) + ';item.dispatchEvent(new Event("input",{bubbles:true}));');
const value = s => js('return ' + selector(s) + '?.value');
const click = s => js(selector(s) + '.click()');
const button = (s, text) => js('Array.from(' + selector(s) + '.querySelectorAll("button")).find(b=>b.textContent.trim()===' + JSON.stringify(text) + ').click()');
async function linkByText(scope, name) {
  const wanted = JSON.stringify(name.toLowerCase());
  await js('const anchor=Array.from(' + selector(scope) + '.querySelectorAll("a")).find(item => item.getClientRects().length && item.textContent.trim().toLowerCase().includes(' + wanted + '));'
    + 'if (!anchor) throw Error("Expected a visible navigation link");anchor.click();');
}
async function waitPath(path) {
  await until(() => js('return location.pathname + location.search + location.hash === ' + JSON.stringify(path)).catch(() => false), path);
}
async function viewport(width, height = 900) {
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 500 });
}
async function go(path) {
  const destination = base + path;
  // Force a fresh document even when only the fragment differs.
  await send('Page.navigate', { url: 'about:blank' });
  await until(() => js('return location.href === "about:blank"').catch(() => false), 'clean document');
  const page = await send('Page.navigate', { url: destination });
  assert(!page.errorText, page.errorText);
  await until(() => js('return location.href===' + JSON.stringify(destination) + ' && document.readyState==="complete"').catch(() => false), path);
}
async function screenshot(name, section = 'main') {
  await waitText('#health', 'System online');
  await js('const target=' + selector(section) + ';if(target.id==="main")window.scrollTo(0,0);else target.scrollIntoView({block:"start"});document.activeElement?.blur();'
    + 'window.qaRedactions = []; const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);'
    + 'while (walker.nextNode()) { const text = walker.currentNode; if (text.data.includes("@") || /(?:admin|farmer|gardener|officer|other)-[0-9a-f]{10}/i.test(text.data)) {'
    + 'window.qaRedactions.push([text,text.data]); text.data = "Demo account"; }}'
    + 'for (const input of document.querySelectorAll("input[type=email],input[type=password],input[autocomplete=name]")) {'
    + 'window.qaRedactions.push([input,input.value]); input.value = ""; }');
  try {
    const result = await send('Page.captureScreenshot', { format: 'png' });
    writeFileSync(resolve(output, 'screenshots', name + '.png'), Buffer.from(result.data, 'base64'));
  } finally {
    await js('for (const [node, content] of window.qaRedactions) {'
      + 'if (node.nodeType === Node.TEXT_NODE) node.data = content; else node.value = content; }'
      + 'delete window.qaRedactions;');
  }
}

async function api(path, expected = 200, method = 'GET', body) {
  const args = JSON.stringify({path, method, body});
  if (expected >= 400) expectedFailures.push([expected, base + path]);
  const result = await evaluate('(async () => { const args = ' + args
    + '; const headers = {}; if (args.body) headers["Content-Type"] = "application/json";'
    + 'if (args.method !== "GET" && KYC.csrfToken()) headers["X-CSRF-Token"] = KYC.csrfToken();'
    + 'const response = await fetch(args.path, {method:args.method,headers,body:args.body && JSON.stringify(args.body)});'
    + 'return {status:response.status,data:await response.json().catch(() => null)}; })()');
  assert.equal(result.status, expected, method + ' ' + path);
  return result.data;
}

async function keyboardSkip() {
  for (const type of ['keyDown','keyUp']) await send('Input.dispatchKeyEvent', {type,key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  assert.equal(await js('return document.activeElement.className'), 'skip-link');
  for (const type of ['keyDown','keyUp']) await send('Input.dispatchKeyEvent', {type,key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
  await until(() => js('return document.activeElement.id === "main"'), 'skip link focused main');
}

try {
  const port = await until(() => {
    try { return readFileSync(resolve(profile, 'DevToolsActivePort'), 'utf8').split(/\r?\n/)[0]; }
    catch { return false; }
  }, 'Chrome DevTools port');
  const pages = await fetch('http://127.0.0.1:' + port + '/json/list').then(response => response.json());
  socket = new WebSocket(pages.find(page => page.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true });
    socket.addEventListener('error', reject, { once: true });
  });
  socket.addEventListener('message', ({ data }) => {
    const event = JSON.parse(data);
    const entry = pending.get(event.id);
    if (entry) {
      pending.delete(event.id);
      if (event.error) entry.reject(new Error(event.error.message)); else entry.resolve(event.result);
    }
    const params = event.params || {};
    if (event.method === 'Runtime.exceptionThrown') exceptions.push(params.exceptionDetails.exception?.description || params.exceptionDetails.text);
    if (event.method === 'Runtime.consoleAPICalled' && params.type === 'error') consoleErrors.push(params.args.map(a => a.value ?? a.description).join(' '));
    if (event.method === 'Network.requestWillBeSent') {
      urls.set(params.requestId, params.request.url);
      if (params.request.url.startsWith(base)) requests.push([params.request.method, new URL(params.request.url).pathname]);
    }
    if (event.method === 'Network.responseReceived') respond.push([params.response.status, params.response.url]);
    if (event.method === 'Network.responseReceivedExtraInfo' && params.statusCode === 304) {
      cacheResponses.push(params.requestId);
    }
    if (event.method === 'Network.loadingFailed' && !params.canceled) failed.push([params.errorText, urls.get(params.requestId)]);
    if (event.method === 'Page.javascriptDialogOpening') {
      void send('Page.handleJavaScriptDialog', { accept: confirmNext });
      confirmNext = true;
    }
  });
  socket.addEventListener('close', event => console.error('DevTools socket closed', event.code, event.reason));
  for (const method of ['Page.enable','Runtime.enable','Network.enable','Log.enable']) await send(method);
  log('Browser version: ' + (await send('Browser.getVersion')).product + '.');
  await viewport(1280);
  const label = randomBytes(5).toString('hex');
  const password = randomBytes(16).toString('hex');
  const identities = Object.fromEntries(['farmer','officer','other','admin','gardener'].map(role => [role, `${role}-${label}@example.invalid`]));
  const py = `import json,os,sys
from database import store
from database.accounts import register,promote_admin,update_user
with store.transaction() as cur:
    cur.execute('SELECT DATABASE()')
    assert cur.fetchone()[0] == os.environ['KYC_DB_LIVE_TEST_NAME']
a=json.load(sys.stdin)
officer,*_=register(a['officer'],a['password'],'farmer')
other,*_=register(a['other'],a['password'],'farmer')
admin,*_=register(a['admin'],a['password'],'home_gardener')
promote_admin(admin['email'])
update_user(admin['id'],other['id'],'extension_officer',True)
print(json.dumps({'officer':officer['id']}))`;
  const seeded = spawnSync(resolve('.venv/Scripts/python.exe'), ['-c',py], {
    encoding: 'utf8', windowsHide: true,
    input: JSON.stringify({ ...identities, password })
  });
  assert.equal(seeded.status, 0, 'Disposable-only fixtures failed to create.');
  const ids = JSON.parse(seeded.stdout);
  async function login(role, title) {
    await go('/dashboard');
    await visible('#auth-form');
    await set('#auth-form [name=email]', identities[role]);
    await set('#auth-form [name=password]', password);
    await click('#auth-submit');
    await waitText('#dashboard-heading', title);
  }
  async function logout() {
    await visible('#sidebar-logout');
    await click('#sidebar-logout');
    await visible('#auth-form');
    await waitText('#sidebar-account-name', 'guest');
  }
  async function register(role, title) {
    await go('/dashboard');
    await visible('#auth-form');
    await click('#toggle-auth');
    await set('#auth-form [name=email]', identities[role]);
    await set('#auth-form [name=password]', password);
    await set('#auth-form [name=role]', role === 'gardener' ? 'home_gardener' : 'farmer');
    await click('#auth-submit');
    await waitText('#dashboard-heading', title);
    await js('window.qaBeforeRefresh = true');
    await send('Page.reload');
    await until(() => js('return !window.qaBeforeRefresh && document.readyState === "complete"').catch(() => false), 'document reloaded');
    await waitText('#dashboard-heading', title);
  }

  await go('/');
  await waitText('#health', 'System online');
  assert.match(await js('return document.getElementById("health").getAttribute("aria-label")'), /MySQL connected.*Accounts ready/i);
  await waitText('#stat-crops', '22');
  await waitText('#stat-plants', '77');
  await waitText('#stat-models', '7');
  await waitText('#stat-samples', '2,200');
  await waitText('#breadcrumb-current', 'Overview');
  assert.equal(await js('return document.querySelectorAll("#sidebar .sidebar-nav a").length'), 7);
  assert.deepEqual(await js('return Array.from(document.querySelectorAll("#sidebar .nav-group > p"),item=>item.textContent.toLowerCase())'), ['workspace','analytics','account','developers']);
  assert.equal(await js('return Array.from(document.querySelectorAll("main img")).every(item => item.complete && item.naturalWidth > 0)'), true);
  await keyboardSkip();
  await screenshot('01-homepage');
  await linkByText('main', 'Explore KYC');
  await waitPath('/#growing-workspaces');
  for (const path of ['/field-crops','/home-garden','/field-crops#insights','/field-crops#stability','/dashboard','/docs']) {
    await go('/');
    await visible('#sidebar');
    const item = '#sidebar a[href="' + path + '"]';
    await visible(item);
    await click(item);
    await waitPath(path);
    if (path === '/docs') await visible('#swagger-ui .swagger-ui');
    else {
      await visible('main');
      await until(() => js('return document.querySelector("#sidebar a[aria-current=page]")?.getAttribute("href")===' + JSON.stringify(path)), 'active navigation');
    }
  }
  const degraded = await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `const realFetch = window.fetch; window.fetch = function(path, options) {
      if (path === '/health') return Promise.resolve(new Response(JSON.stringify({status:'degraded',database:{status:'unavailable'}}), {status:200,headers:{'Content-Type':'application/json'}}));
      return realFetch.call(window, path, options);
    };`
  });
  await go('/');
  await until(() => js('const health = document.getElementById("health");return /unavailable|offline|limited|attention|degraded/i.test(health?.textContent) && !/system online/i.test(health?.textContent);'), 'degraded database indicator');
  await send('Page.removeScriptToEvaluateOnNewDocument',{identifier:degraded.identifier});
  await go('/');
  await waitText('#health','System online');
  await visible('#sidebar a[href="/"]');
  await click('#sidebar a[href="/"]');
  await waitPath('/');
  log('Overview metadata cards, Explore KYC jump, seven destination links, active navigation, Swagger, live health, and simulated dependency failure passed.');
  const firstStylesheet = await fetch(base + '/assets/site.css');
  assert.equal(firstStylesheet.status, 200);
  const assetBody = await firstStylesheet.text();
  const cached = await fetch(base + '/assets/site.css', {headers:{'If-None-Match':firstStylesheet.headers.get('etag')}});
  assert.equal(cached.status, 304);
  assert.equal(await cached.text(), '');
  const legacy = await fetch(base + '/site.css');
  assert.equal(legacy.status, 200);
  assert.equal(await legacy.text(), assetBody);
  const symbol = await fetch(base + '/favicon.ico');
  assert.equal(symbol.status, 200);
  assert.match(symbol.headers.get('content-type'), /^image\//);
  assert((await symbol.arrayBuffer()).byteLength > 100);
  const revalidated = await evaluate('fetch("/assets/site.css",{cache:"no-cache"}).then(async r => ({ok:r.ok,size:(await r.text()).length}))');
  assert(revalidated.ok && revalidated.size > 100, 'Chrome should use the cached body after 304');
  log('Portal, keyboard skip link, live health, stylesheet 200/304, legacy CSS, favicon and Chrome cache reuse passed.');
  await api('/api/history', 401);

  await login('admin','Administrator dashboard');
  await waitText('#admin-overview','Current service checks');
  await waitText('#admin-overview','server errors');
  await waitText('#admin-overview','Reference dataset imports');
  await waitText('#admin-overview','Selected model performance');
  const officerCard = 'Array.from(document.querySelectorAll("#admin-users article")).find(a => a.querySelector("h3").textContent === ' + JSON.stringify(identities.officer) + ')';
  await waitText('#admin-users', 'User access');
  for (let page = 1; page < 10 && !await js(`return !!${officerCard}`); page++) {
    if (!await js('return Array.from(document.querySelectorAll("#admin-users button")).some(control => control.textContent === "Next page")')) break;
    await button('#admin-users', 'Next page');
    await waitText('#admin-users nav', 'Page ' + (page + 1));
  }
  await until(() => js(`return !!${officerCard}`), 'disposable officer account displayed');
  await js(`const card = ${officerCard};card.querySelector("select").value = "extension_officer"; card.querySelector("button").click();`);
  await waitText('#admin-status','Account access updated.');
  const administration = await api('/api/admin/users?limit=100');
  assert.equal(administration.find(account => account.id === ids.officer).role, 'extension_officer');
  await click('#admin-refresh');
  await waitText('#admin-status','Monitoring checks refreshed.');
  await screenshot('06-stakeholder-dashboard');
  await logout();
  log('Administrator signed in, assigned the officer role, and verified service health, models, imports, counts and refreshed monitoring.');

  await register('farmer', 'Farmer dashboard');
  await api('/api/admin/overview', 403);
  await set('#account-form [name=display_name]', 'QA Farmer');
  await click('#account-submit');
  await waitText('#account-status','Profile saved.');
  await go('/dashboard');
  await until(() => value('#account-form [name=display_name]').then(x => x === 'QA Farmer'), 'profile survived refresh');
  await set('#account-form [name=location]', 'Fictional demo plot');
  await click('#account-submit');
  await waitText('#account-status','Profile saved.');
  assert.equal((await api('/api/profile')).location, 'Fictional demo plot');
  await click('#account-delete');
  await waitText('#account-status','Profile deleted.');
  assert.equal(await api('/api/profile'), null);

  await set('#feedback-form [name=subject]', 'Browser feedback');
  await set('#feedback-form [name=message]', 'Measured a synthetic QA plot.');
  await click('#feedback-submit');
  await waitText('#feedback-list', 'Browser feedback');
  await go('/dashboard');
  await waitText('#feedback-list', 'Browser feedback');
  await button('#feedback-list', 'Edit');
  await click('#feedback-cancel');
  assert.equal(await value('#feedback-form [name=subject]'), '');
  await button('#feedback-list', 'Edit');
  await set('#feedback-form [name=subject]', 'Updated browser feedback');
  await click('#feedback-submit');
  await waitText('#feedback-list', 'Updated browser feedback');
  await button('#feedback-list', 'Delete');
  await waitText('#feedback-list', 'No feedback submitted');

  await set('#profiles-form [name=name]', 'Browser field plot');
  await click('#profiles-submit');
  await waitText('#profiles-list', 'Browser field plot');
  let profiles = await api('/api/profiles');
  const fieldProfile = profiles.find(profile => profile.name === 'Browser field plot');
  assert.equal(fieldProfile.module, 'field');
  await go('/dashboard');
  await waitText('#profiles-list', 'Browser field plot');
  await button('#profiles-list', 'Edit');
  await click('#profiles-cancel');
  assert.equal(await value('#profiles-form [name=name]'), '');
  await button('#profiles-list', 'Edit');
  await set('#profiles-form [name=name]', 'Updated browser field');
  await click('#profiles-submit');
  await waitText('#profiles-list', 'Updated browser field');
  confirmNext = false;
  await button('#profiles-list', 'Delete');
  assert.equal((await api('/api/profiles/' + fieldProfile.id)).name, 'Updated browser field');
  await button('#profiles-list', 'Delete');
  await waitText('#profiles-list', 'No growing profiles saved');
  await api('/api/profiles/' + fieldProfile.id, 404);
  log('Farmer account, personal profile, field profile, feedback, refresh persistence and canceled/confirmed deletion passed.');

  await go('/field-crops');
  await waitText('#sidebar-account-role', 'Farmer');
  await visible('#field-results');
  assert.equal(await js('return !!document.querySelector("#field-results .result-title")'), false);
  await until(() => js('return document.querySelectorAll("#field-inputs input").length === 7'), 'all seven field measures');
  await set('#field-inputs [name=rainfall]', '123');
  await click('#reset-conditions');
  assert.equal(await value('#field-inputs [name=rainfall]'), '203');
  assert.equal(await js('document.querySelector("#field-form button[type=submit]").click();'
    + 'return document.querySelector("#field-results").getAttribute("aria-busy")==="true"'), true);
  await waitText('#field-results', 'local explanation');
  assert.equal(await js('return document.querySelector("#field-results").getAttribute("aria-busy")'), null);
  await waitText('#field-results', 'rice');
  await screenshot('02-field-crop');
  await set('#field-inputs [name=temperature]', '1000');
  assert.equal(await js('return document.querySelector("#field-form").checkValidity()'), false);
  await set('#field-inputs [name=temperature]', '61');
  await click('#field-form button[type=submit]');
  await waitText('#field-results', 'limited training support');
  await visible('#analyze-result');
  await set('#field-inputs [name=temperature]', '18');
  await click('#analyze-result');
  await waitPath('/field-crops#stability');
  await visible('#robustness-form');
  assert.equal(await value('#field-inputs [name=temperature]'), '61');
  await set('#robustness-form [name=trials]', '8');
  await set('#robustness-form [name=mode]', 'individual');
  await set('#robustness-form [name=seed]', '17');
  await click('#robustness-form button[type=submit]');
  await waitText('#robustness-results', 'one-at-a-time sensitivity');
  await waitText('#robustness-results', 'top crop retained');
  await waitText('#robustness-results', '8 trials with seed 17');
  await screenshot('05-stability-analysis');
  await js('history.back()');
  await waitPath('/field-crops');
  await visible('#field-results');
  await waitText('#field-results', 'limited training support');
  await linkByText('#field-results', 'Save from prediction history');
  await waitPath('/dashboard#history');
  await waitText('#history-list', 'field crops stability');
  await until(() => js('const rect=document.getElementById("history-heading").getBoundingClientRect();return rect.top>=0 && rect.top<innerHeight;'), 'history link brought section into the viewport');
  const farmerHistory = await api('/api/history?module=field');
  assert.equal(farmerHistory.length, 3);
  await button('#history-list', 'Save');
  await click('#saved-cancel');
  assert.equal(await js('return document.getElementById("saved-form").hidden'), true);
  await button('#history-list', 'Save');
  await set('#saved-form [name=label]', 'Browser bookmark');
  await click('#saved-submit');
  await waitText('#saved-list', 'Browser bookmark');
  await go('/dashboard');
  await waitText('#saved-list', 'Browser bookmark');
  await button('#saved-list', 'Edit label or notes');
  await set('#saved-form [name=label]', 'Updated browser bookmark');
  await click('#saved-submit');
  await waitText('#saved-list', 'Updated browser bookmark');
  await button('#saved-list', 'View result');
  await waitText('#saved-list', 'Ranked crop results');
  await button('#saved-list', 'Delete saved prediction');
  await waitText('#saved-list', 'Use Save next to a history result');
  await button('#history-list', 'Share with an officer');
  await click('#share-cancel');
  assert.equal(await js('return document.getElementById("share-form").hidden'), true);
  for (const record of [1,2]) {
    await button(`#history-list article:nth-child(${record})`, 'Share with an officer');
    await until(() => js('return document.getElementById("share-officer").options.length > 1'), 'officer list');
    await set('#share-officer', String(ids.officer));
    await click('#share-form button[type=submit]');
    await waitText('#cases-status', 'field case shared');
  }
  const shared = await api('/api/cases');
  assert.equal(shared.length, 2);
  await api('/api/history/' + farmerHistory[0].id, 405, 'PATCH', {result:{crop:'invalid'}});
  log('Farmer field recommendation, unfamiliar-input warning, loading/error validation, robustness/sensitivity, immutable history, bookmark CRUD and two explicit case shares passed.');
  await logout();
  await login('other', 'Agricultural Extension Officer dashboard');
  await waitText('#cases-list', 'No shared cases yet.');
  await api('/api/cases/' + shared[0].id, 404);
  await logout();
  await login('officer', 'Agricultural Extension Officer dashboard');
  await waitText('#cases-list', 'shared case');
  assert.equal(await js('return document.querySelectorAll("#cases-list article").length'), 2);
  await button('#cases-list article:first-child', 'Compare case');
  await waitText('#case-comparison','select one more');
  await button('#cases-list article:nth-child(2)', 'Compare case');
  await waitText('#case-comparison', 'crop suitability across selected cases');
  await waitText('#case-comparison', 'training support');
  const slowCase = '/api/cases/' + shared[0].id;
  await js('window.qaNativeFetch = window.fetch; window.fetch = async (...args) => {'
    + 'const response = await window.qaNativeFetch(...args); if (args[0] === ' + JSON.stringify(slowCase)
    + ') await new Promise(resolve => setTimeout(resolve, 700)); return response; };');
  await button('#cases-list article:first-child','Open case');
  assert.equal(await js('return document.querySelector("#case-detail").getAttribute("aria-busy")'), 'true');
  assert.equal(await js('return !!document.querySelector("#case-detail form")'), false);
  await button('#cases-list article:nth-child(2)','Open case');
  await waitText('#case-detail h3','Case ' + shared[1].id + ' —');
  await waitText('#case-detail','trials within training support');
  await delay(900);
  await js('window.fetch = window.qaNativeFetch; delete window.qaNativeFetch');
  const currentCaseTitle = await js('return document.querySelector("#case-detail h3").textContent');
  assert(currentCaseTitle.startsWith('Case ' + shared[1].id + ' —'), 'A delayed, older case replaced the most recently selected case.');
  log('QA-UI-01 regression passed: the stale case response could not replace the latest selection and no prior note form stayed interactive while loading.');
  await button('#cases-list article:first-child','Open case');
  await waitText('#case-detail h3','Case ' + shared[0].id + ' —');
  await waitText('#case-detail','growing conditions');
  await waitText('#case-detail','outside observed training ranges');
  await set('#case-detail form textarea','Review the soil moisture readings in a follow-up visit.');
  await click('#case-detail form button[type=submit]');
  await waitText('#case-detail','Review the soil moisture readings');
  await go('/dashboard');
  await waitText('#cases-list', 'shared case');
  await button('#cases-list article:first-child','Open case');
  await waitText('#case-detail h3','Case ' + shared[0].id + ' —');
  await waitText('#case-detail','Review the soil moisture readings');
  await button('#case-detail','Edit advisory note');
  await set('#case-detail .record form textarea','Follow-up note from the extension officer.');
  await click('#case-detail .record form button[type=submit]');
  await waitText('#case-detail','Follow-up note from the extension officer.');
  await button('#case-detail','Delete advisory note');
  await waitText('#case-detail','No advisory notes yet.');
  await logout();
  await login('farmer', 'Farmer dashboard');
  await waitText('#cases-list', 'shared case');
  await button('#cases-list article:first-child', 'Revoke access');
  await waitText('#cases-status', 'Officer access revoked.');
  await api('/api/cases/' + shared[0].id, 404);
  await logout();
  await login('officer', 'Agricultural Extension Officer dashboard');
  await waitText('#cases-list', 'shared case');
  await api('/api/cases/' + shared[0].id, 404);
  assert.equal((await api('/api/cases')).length, 1);
  log('Officer verified scoped sharing, blocked access for a second officer, compared results, inspected support, performed advisory-note CRUD with refresh, and lost access after farmer revocation.');
  await logout();
  await register('gardener', 'Home Gardener dashboard');
  await api('/api/history/' + farmerHistory[0].id, 404);
  await api('/api/admin/overview', 403);
  await visible('#profiles-form [name=location]');
  assert.equal(await js('return document.getElementById("profile-module").value'), 'garden');
  await set('#profiles-form [name=name]', 'Browser home garden');
  await set('#profiles-form [name=location]', 'indoor');
  await click('#profiles-submit');
  await waitText('#profiles-list', 'Browser home garden');
  await go('/dashboard');
  await waitText('#profiles-list', 'Browser home garden');
  await button('#profiles-list', 'Edit');
  assert.equal(await js('return document.querySelector("#profile-inputs select[name=location]").value'), 'indoor');
  await set('#profiles-form [name=location]', 'terrace');
  await set('#profiles-form [name=name]', 'Updated home garden');
  await click('#profiles-submit');
  await waitText('#profiles-list', 'Updated home garden');
  await set('#profiles-form [name=name]', 'QA balcony');
  await set('#profiles-form [name=location]', 'balcony');
  await click('#profiles-submit');
  await waitText('#profiles-list', 'QA balcony');
  profiles = await api('/api/profiles');
  assert.deepEqual(new Set(profiles.map(profile => profile.inputs.location)), new Set(['balcony','terrace']));
  await js('Array.from(document.querySelectorAll("#profiles-list article")).find(card=>card.querySelector("h3").textContent==="Updated home garden").querySelector("a").click()');
  await waitText('#profile-notice', 'Updated home garden');
  assert.equal(await js('return document.querySelector("#garden-inputs select[name=location]").value'), 'terrace');
  await click('#garden button[type=submit]');
  await waitText('#results', 'synthetic-rule suitability');
  await screenshot('03-home-garden');
  await button('#results article', 'View requirements and safety');
  await waitText('#results article', 'Pet toxicity evidence');
  await set('#garden-inputs [name=diameter_cm]', '1');
  expectedFailures.push([422, base + '/api/garden/recommend']);
  await click('#garden button[type=submit]');
  await waitText('#results', 'pot');
  await visible('#results .error');
  assert.equal(await value('#garden-inputs [name=diameter_cm]'), '1');
  await set('#garden-inputs [name=diameter_cm]', '30');
  await click('#garden-inputs [name=pet_safe_only]');
  await click('#garden-inputs [name=child_safe_only]');
  await click('#garden button[type=submit]');
  await waitText('#results', 'no plants met the current filters');
  await click('#garden-inputs [name=pet_safe_only]');
  await click('#garden-inputs [name=child_safe_only]');
  await visible('#analyze-result');
  await click('#analyze-result');
  await visible('#robust');
  assert.equal(await value('#garden-inputs [name=location]'), 'terrace');
  assert.equal(await js('document.querySelector("#robust").click();'
    + 'return document.querySelector("#garden-stability-results").getAttribute("aria-busy")==="true"'), true);
  await waitText('#garden-stability-results', 'Garden recommendation stability');
  await linkByText('#sidebar', 'Home Garden');
  await visible('#plant-search');
  await click('#plant-search button');
  await waitText('#catalogue-status', '77 plants found');
  await set('#search', 'tomato');
  await click('#plant-search button');
  await visible('#plants button');
  await click('#plants button');
  await waitText('#detail', 'tomato');
  await waitText('#detail', 'moisture check interval');
  await go('/dashboard');
  await waitText('#history-list', 'home garden recommendation');
  const gardenHistory = await api('/api/history?module=garden');
  assert.equal(gardenHistory.length, 3);
  await js('const select=document.getElementById("history-module");select.value="field";select.dispatchEvent(new Event("change"));');
  await waitText('#history-list', 'No results in this history');
  await js('const select=document.getElementById("history-module");select.value="garden";select.dispatchEvent(new Event("change"));');
  await waitText('#history-list', 'home garden recommendation');
  await button('#history-list', 'Save');
  await set('#saved-form [name=label]', 'QA garden bookmark');
  await click('#saved-submit');
  await waitText('#saved-list', 'QA garden bookmark');
  await button('#saved-list', 'Edit label or notes');
  await set('#saved-form [name=notes]', 'Updated synthetic container note.');
  await click('#saved-submit');
  await waitText('#saved-list', 'Updated synthetic container note.');
  await button('#saved-list', 'Delete saved prediction');
  await waitText('#saved-list', 'Use Save next to a history result');
  await button('#history-list', 'Remove from history');
  await waitText('#history-status', 'Result removed from history');
  assert.equal((await api('/api/history?module=garden')).length, 2);
  await button('#profiles-list', 'Delete');
  await until(() => js('return document.querySelectorAll("#profiles-list article").length === 1'), 'one garden profile remains');
  await button('#profiles-list', 'Delete');
  await waitText('#profiles-list', 'No growing profiles saved yet');
  await logout();
  await login('gardener', 'Home Gardener dashboard');
  await waitText('#profiles-list', 'No growing profiles saved yet');
  await logout();
  log('Gardener registration and login, indoor/balcony/terrace profiles, CRUD and refresh, private history, bookmarks, catalogue, child/pet filters, pot error feedback and robustness passed.');

  await go('/field-crops#insights');
  await visible('#field-model');
  await waitText('#field-model', 'random forest');
  await waitText('#field-model', 'permutation');
  assert.equal(await js('return document.querySelectorAll("#field-model .bar-list li").length >= 7'), true);
  assert.equal(await js('return Array.from(document.querySelectorAll("#field-model table")).some(table=>table.tBodies[0]?.rows.length === 7)'), true);
  await screenshot('04-model-insights');
  await js('Array.from(document.querySelectorAll("summary")).find(item => item.textContent.includes("confusion matrix")).click()');
  await until(() => js('const figure=document.querySelector("img.model-matrix");return figure.complete && figure.naturalWidth>100'), 'local confusion matrix');
  await linkByText('main', 'Home Garden Model');
  await waitPath('/home-garden#insights');
  await visible('#garden-model');
  await waitText('#garden-model', 'average precision');
  await waitText('#garden-model', 'permutation');
  await linkByText('main', 'Field Crop Model');
  await waitPath('/field-crops#insights');
  await visible('#field-model');
  await go('/field-crops#stability');
  await visible('#robustness-form');
  await linkByText('main', 'Home Garden Analysis');
  await waitPath('/home-garden#stability');
  await visible('#robust');
  assert.equal(await js('return document.querySelectorAll("#garden-inputs input,#garden-inputs select").length'), 16);
  await js('Array.from(document.querySelectorAll("summary")).find(item => item.textContent.includes("sensitivity")).click()');
  await until(() => js('return document.getElementById("garden-sensitivity").textContent.trim().length>150'), 'garden sensitivity artifact');
  await linkByText('main', 'Field Crop Analysis');
  await waitPath('/field-crops#stability');
  await visible('#robustness-form');
  log('Direct analytics URLs and both module switches loaded the correct views. Classifier comparison and populated permutation bars matched metadata; no prediction was required to open either analytics view.');

  for (const width of [320, 768, 1280]) {
    await viewport(width);
    for (const path of ['/', '/field-crops', '/home-garden', '/dashboard', '/field-crops#insights', '/home-garden#insights', '/field-crops#stability', '/home-garden#stability']) {
      await go(path);
      await waitText('#health', 'System online');
      if (path.includes('insights')) await waitText(path.startsWith('/field') ? '#field-model' : '#garden-model', 'permutation');
      if (path.includes('stability')) await visible(path.startsWith('/field') ? '#robustness-form' : '#robust');
      if (path === '/field-crops#insights') {
        await js('Array.from(document.querySelectorAll("summary")).find(item => item.textContent.includes("Compare classifiers")).click()');
        await until(() => js('return Array.from(document.querySelectorAll("#field-model table")).some(table=>table.offsetWidth && table.tBodies[0]?.rows.length === 7)'), 'expanded comparison table');
      }
      assert.equal(await js('return innerWidth'), width);
      assert.equal(await js('return document.documentElement.scrollWidth <= innerWidth'), true, `${path} at ${width}px`);
      const duplicates = await js('const ids=Array.from(document.querySelectorAll("[id]"),item=>item.id);return ids.filter((id,index)=>ids.indexOf(id)!==index)');
      assert.deepEqual(duplicates, [], path + ' has duplicate element IDs');
      const unlabeled = await js('return Array.from(document.querySelectorAll("input,select,textarea")).filter(e => e.getClientRects().length && !e.labels.length).length');
      assert.equal(unlabeled, 0, `${path} contains an unlabeled control at ${width}px`);
      await keyboardSkip();
      if (path.includes('#')) await visible(path.endsWith('insights') ? (path.startsWith('/field') ? '#field-model' : '#garden-model') : (path.startsWith('/field') ? '#robustness-form' : '#robust'));
    }
    if (width === 320 || width === 768) {
      await go('/');
      await visible('#menu-toggle');
      await click('#menu-toggle');
      assert.equal(await js('return document.getElementById("menu-toggle").getAttribute("aria-expanded")'), 'true');
      await visible('#menu-close');
      await click('#menu-close');
      assert.equal(await js('return document.getElementById("menu-toggle").getAttribute("aria-expanded")'), 'false');
      await click('#menu-toggle');
      for (const type of ['keyDown','keyUp']) await send('Input.dispatchKeyEvent', {type,key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
      assert.equal(await js('return document.activeElement.id'), 'menu-toggle');
      await click('#menu-toggle');
      await linkByText('#sidebar', 'Field Crops');
      await waitPath('/field-crops');
      await visible('#field-form');
      assert.equal(await js('return document.getElementById("menu-toggle").getAttribute("aria-expanded")'), 'false');
      if (width === 320) {
        await go('/');
        await waitText('#stat-samples', '2,200');
        await waitText('#health', 'System online');
        const statRows = await js('return Array.from(document.querySelectorAll(".stats article"),card=>Math.round(card.getBoundingClientRect().top))');
        assert.equal(new Set(statRows).size, 4, 'mobile statistics should stack');
        await screenshot('07-mobile-layout');
      }
    }
  }
  await go('/docs');
  await visible('#swagger-ui .swagger-ui');
  await go('/');
  assert.deepEqual(exceptions, []);
  assert.deepEqual(consoleErrors, []);
  assert.deepEqual(failed.filter(([, url]) => url?.startsWith(base)), []);
  const localErrors = respond.filter(([status, url]) => status >= 400 && url.startsWith(base));
  for (const item of localErrors) {
    const index = expectedFailures.findIndex(expected => expected[0] === item[0] && expected[1] === item[1]);
    assert(index >= 0, 'Unexpected local response ' + item.join(' '));
    expectedFailures.splice(index, 1);
  }
  assert.deepEqual(expectedFailures, []);
  assert(cacheResponses.some(id => urls.get(id) === base + '/assets/site.css'), 'Chrome should receive a 304 on stylesheet revalidation');
  for (const [path, expected] of [['/api/field/predict',2],['/api/field/robustness',1],['/api/garden/recommend',3],['/api/garden/robustness',1]]) {
    assert.equal(requests.filter(([method, route]) => method === 'POST' && route === path).length, expected, path + ' submission count');
  }
  log('Eight page/view URLs at 320, 768 and 1280px passed overflow, unique IDs, keyboard skip and visible control labels. The menu opened, closed and navigated on tablet and mobile. Swagger initialized.');
  log('Prediction and robustness network counts matched the number of form submissions, including the intentional validation failure. Seven screenshots captured.');
  log('Browser saw CSS 304 revalidation, zero unexpected local HTTP errors, no failed local requests, and no JavaScript exceptions or console.error calls.');
  writeFileSync(resolve(output, 'browser-run.txt'), evidence.join('\n') + '\n', 'utf8');
} finally {
  if (socket?.readyState === WebSocket.OPEN) {
    await send('Browser.close').catch(() => {});
    socket.close();
  }
  if (chrome.exitCode === null) chrome.kill();
  await delay(300);
  const resolvedProfile = realpathSync(profile);
  assert.equal(dirname(resolvedProfile), tempRoot);
  assert.match(basename(resolvedProfile), /^kyc-browser-qa-/);
  rmSync(resolvedProfile, { recursive: true, force: true, maxRetries: 3 });
}

