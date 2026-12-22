// Playwright harness for director.html: fake Supabase (state kept in Node), seeded staff session, "O‘quv kontenti" navigation.
// Haqiqiy Supabase'ga hech qanday so'rov ketmaydi: kutubxona soxta, *.supabase.co bloklangan (S_BLOCKED bo'sh qolishi kerak).
// Run: tests/director/run.sh
const { chromium } = require('playwright');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:8766/';
const USER = { id: 'u-dir', full_name: 'Test Direktor', phone: '+998901234567', role: 'super_admin', active: true, branch_id: null, position: '' };
const REG = { list: [{ id: 'D-001', name: 'Test Direktor', role: 'Direktor', position: 'Direktor', phone: '+998 90 123 45 67', branch: 'Markaz', pin: '4826', status: 'Faol', v: 1 }], history: [] };
const LV = { Beginner: 0, Elementary: 1, 'Pre-Intermediate': 2, Intermediate: 3, 'Upper-Intermediate': 4 };
const clone = x => JSON.parse(JSON.stringify(x));
const sleep = ms => new Promise(r => setTimeout(r, ms));
const S_BLOCKED = []; // bloklangan haqiqiy Supabase so'rovlari (bo'sh bo'lishi kerak)

// app_state jadvalining soxta nusxasi. `state` — { kalit: { data, version } }.
function makeServer(state = {}) {
  const S = { st: clone(state), puts: [], rpcs: [] };
  const row = (k, cols) => { const r = { key: k, data: clone(S.st[k].data), version: S.st[k].version }; return cols.includes('*') ? r : Object.fromEntries(cols.map(c => [c, r[c]])) };
  S.handle = (op, a) => {
    if (op === 'from') {
      const eq = a.filters.filter(f => f[0] === 'eq'), inn = a.filters.find(f => f[0] === 'in');
      let rows = [];
      if (a.table === 'profiles') rows = [clone(USER)];
      else if (a.table === 'app_state') {
        const cols = a.cols.split(',').map(x => x.trim());
        rows = Object.keys(S.st).filter(k => eq.every(f => f[1] !== 'key' || f[2] === k) && (!inn || inn[2].includes(k))).map(k => row(k, cols));
      }
      return { data: a.single ? (rows[0] || null) : rows, error: null };
    }
    if (op === 'rpc') {
      const { n, a: p } = a; S.rpcs.push(n);
      if (n === 'state_acl') return { data: { all: true, rw: [], deny: [], prefix_rw: [] }, error: null };
      if (n === 'state_put') {
        const k = p.p_key, cur = S.st[k];
        if ((cur ? cur.version : 0) !== Number(p.p_version || 0)) return { data: null, error: { message: 'conflict', code: '40001' } };
        S.puts.push({ k, v: clone(p.p_data), version: cur ? cur.version : 0 });
        let nd = p.p_data;
        // darslar banki: SQL'dagi st_content_merge kabi element darajasida birlashtirish (soddalashtirilgan)
        if (k === 'newActionContentV1' && cur) nd = Object.assign({}, cur.data, p.p_data, { items: Object.assign({}, cur.data.items, p.p_data.items) });
        if (cur && JSON.stringify(nd) === JSON.stringify(cur.data)) return { data: cur.version, error: null };
        S.st[k] = { data: clone(nd), version: (cur ? cur.version : 0) + 1 };
        return { data: S.st[k].version, error: null };
      }
      // ds_pull/ds_put va boshqalar: "funksiya yo'q" — panel app_state yo'liga qaytadi. state_del ataylab yo'q.
      return { data: null, error: { code: 'PGRST202', message: 'function ' + n + ' not found' } };
    }
    return { data: null, error: { message: 'unknown op ' + op } };
  };
  S.lastPut = k => [...S.puts].reverse().find(x => x.k === k);
  return S;
}

const FAKE_SB = `window.supabase={createClient:function(){
 var call=async function(op,a){return JSON.parse(await window.__sb(op,JSON.stringify(a||{})))};
 var ok=function(d){return Promise.resolve({data:d,error:null})},U={id:'${USER.id}'};
 var q=function(table){var st={table:table,cols:'*',filters:[]};var api={
  select:function(c){st.cols=c||'*';return api},eq:function(c,v){st.filters.push(['eq',c,v]);return api},in:function(c,v){st.filters.push(['in',c,v]);return api},
  order:function(){return api},limit:function(){return api},
  maybeSingle:function(){st.single=true;return call('from',st)},single:function(){st.single=true;return call('from',st)},
  then:function(res,rej){return call('from',st).then(res,rej)}};return api};
 return {auth:{getSession:function(){return ok({session:{user:U,access_token:'t'}})},getUser:function(){return ok({user:U})},
   signOut:function(){return ok(null)},onAuthStateChange:function(){return {data:{subscription:{unsubscribe:function(){}}}}}},
  from:q,rpc:function(n,a){return call('rpc',{n:n,a:a||{}})},functions:{invoke:function(){return ok({})}},
  channel:function(){return {on:function(){return this},subscribe:function(){return this}}},removeChannel:function(){}}}};`;

// cloud: true — soxta Supabase bilan bulut rejimi; false — prototip rejimi (Supabase kutubxonasi yuklanmaydi).
async function setup({ server = null, cloud = false } = {}) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1300, height: 900 }, deviceScaleFactor: 1 });
  await ctx.route(/supabase\.(co|in)\b/, r => { S_BLOCKED.push(r.request().url()); return r.abort() });
  const page = await ctx.newPage();
  page.setDefaultTimeout(8000);
  const logs = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()) });
  page.on('pageerror', e => logs.push('PAGEERROR: ' + e.message));
  if (cloud) await page.exposeFunction('__sb', async (op, a) => JSON.stringify(server.handle(op, JSON.parse(a))));
  const lib = r => r.fulfill({ contentType: 'application/javascript', body: cloud ? FAKE_SB : '/* supabase yo‘q */' });
  await page.route('https://cdn.jsdelivr.net/**', lib);
  await page.route('**/vendor/*supabase*.js', lib);
  // Direktor sessiyasi (tests/staff, tests/sync dagidek): reyestr + kirish belgisi; bulutda — bulut hisobi ham.
  const seed = { newActionStaffRegistryV1: REG, newActionAuthSessionV1: { staffId: 'D-001', v: 1, at: 1 } };
  if (cloud) Object.assign(seed, { newActionDemoOffV1: '1', newActionCloudUserV1: { name: USER.full_name, role: USER.role, phone: USER.phone }, newActionCloudAuthV1: { access_token: 't', user: { id: USER.id } }, newActionSyncRecoverV1: '1' });
  await page.addInitScript(s => {
    if (!sessionStorage.getItem('__seeded')) { localStorage.clear(); for (const k in s) localStorage.setItem(k, typeof s[k] === 'string' ? s[k] : JSON.stringify(s[k])); sessionStorage.setItem('__seeded', '1') }
    sessionStorage.setItem('newActionAuthSessionV1', JSON.stringify(s.newActionAuthSessionV1)); sessionStorage.setItem('naGuardRl', '1');
  }, seed);
  return { browser, ctx, page, logs, url: BASE + 'director.html' };
}

// Panelni ochish: kirish belgisi va NASync tayyor bo‘lguncha kutiladi.
async function open(page, url) {
  await page.goto(url);
  await page.waitForFunction(() => document.documentElement.classList.contains('auth-ok'), null, { timeout: 20000 });
  await page.evaluate(() => window.NASync && NASync.ready);
}

async function openContent(page) {
  await page.evaluate(() => showDirectorView('content'));
  await page.waitForSelector('#view-content #ct-save', { timeout: 30000 });
}

// Daraja / modul / bo‘lim tanlash (har biri qayta chizadi).
async function pick(page, level, module, sec) {
  await page.selectOption('#ct-l', String(LV[level]));
  await page.selectOption('#ct-m', String(module));
  await page.selectOption('#ct-s', sec);
  await page.waitForFunction(s => document.querySelector('#ct-s').value === s, sec);
}

const item = (page, key) => page.evaluate(k => (JSON.parse(localStorage.getItem('newActionContentV1') || '{}').items || {})[k] || null, key);
const msg = page => page.textContent('#ct-msg');

module.exports = { S_BLOCKED, REG, USER, makeServer, setup, open, openContent, pick, item, msg, sleep };
