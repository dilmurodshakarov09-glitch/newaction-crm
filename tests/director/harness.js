// Playwright harness for director.html: fake Supabase (state kept in Node), login, "O‘quv kontenti" navigation.
// Run: tests/director/run.sh
const { chromium } = require('playwright');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:8766/';
const USER = { id: 'u-dir', full_name: 'Dilmurod Test', phone: '998901234567', role: 'super_admin', active: true, branch_id: null, position: null };
const LV = { Beginner: 0, Elementary: 1, 'Pre-Intermediate': 2, Intermediate: 3, 'Upper-Intermediate': 4 };
const clone = x => JSON.parse(JSON.stringify(x));
const sleep = ms => new Promise(r => setTimeout(r, ms));

// app_state jadvalining soxta nusxasi. `state` — { kalit: { data, version } }.
function makeServer(state = {}) {
  const S = { st: clone(state), puts: [], user: null };
  const row = (k, cols) => { const r = { key: k, data: clone(S.st[k].data), version: S.st[k].version }; return Object.fromEntries(cols.map(c => [c, r[c]])) };
  S.handle = (op, a) => {
    if (op === 'session') return { user: S.user ? { id: S.user.id } : null };
    if (op === 'signIn') { if (a.email !== '998901234567@accounts.newaction.invalid') return { error: { message: 'Invalid login credentials' } }; S.user = USER; return { error: null } }
    if (op === 'signOut') { S.user = null; return {} }
    if (op === 'from') {
      const eq = a.filters.filter(f => f[0] === 'eq'), inn = a.filters.find(f => f[0] === 'in');
      let rows = [];
      if (a.table === 'profiles') rows = S.user && eq.every(f => USER[f[1]] === f[2]) ? [clone(USER)] : [];
      else if (a.table === 'app_state') {
        const cols = a.cols.split(',').map(x => x.trim());
        rows = Object.keys(S.st).filter(k => eq.every(f => f[1] === 'key' && f[2] === k) && (!inn || inn[2].includes(k))).map(k => row(k, cols));
      } else return { data: null, error: { message: 'unknown table ' + a.table } };
      return { data: a.single ? (rows[0] || null) : rows, error: null };
    }
    if (op === 'rpc') {
      const { n, a: p } = a;
      if (!S.user) return { data: null, error: { message: 'not authenticated' } };
      if (n === 'state_acl') return { data: { all: true }, error: null };
      if (n === 'state_put') {
        const k = p.p_key, cur = S.st[k];
        if ((cur ? cur.version : 0) !== Number(p.p_version || 0)) return { data: null, error: { message: 'conflict' } };
        S.puts.push({ k, v: clone(p.p_data), version: cur ? cur.version : 0 });
        let nd = p.p_data;
        // darslar banki: SQL'dagi st_content_merge kabi element darajasida birlashtirish (soddalashtirilgan)
        if (k === 'newActionContentV1' && cur) nd = Object.assign({}, cur.data, p.p_data, { items: Object.assign({}, cur.data.items, p.p_data.items) });
        if (cur && JSON.stringify(nd) === JSON.stringify(cur.data)) return { data: cur.version, error: null };
        S.st[k] = { data: clone(nd), version: (cur ? cur.version : 0) + 1 };
        return { data: S.st[k].version, error: null };
      }
      if (n === 'state_del') { delete S.st[p.p_key]; return { data: null, error: null } }
      return { data: null, error: { message: 'unknown rpc ' + n } };
    }
    return { error: { message: 'unknown op ' + op } };
  };
  S.lastPut = k => [...S.puts].reverse().find(x => x.k === k);
  return S;
}

const FAKE_SB = `window.supabase={createClient:function(){
 var call=async function(op,a){return JSON.parse(await window.__sb(op,JSON.stringify(a||{})))};
 var q=function(table){var st={table:table,cols:'*',filters:[]};var api={
  select:function(c){st.cols=c||'*';return api},eq:function(c,v){st.filters.push(['eq',c,v]);return api},in:function(c,v){st.filters.push(['in',c,v]);return api},
  maybeSingle:function(){st.single=true;return call('from',st)},then:function(res,rej){return call('from',st).then(res,rej)}};return api};
 return {auth:{
   getSession:async function(){var r=await call('session');return {data:{session:r.user?{user:r.user}:null}}},
   getUser:async function(){var r=await call('session');return {data:{user:r.user}}},
   signInWithPassword:async function(c){return call('signIn',c)},signOut:async function(){return call('signOut')},
   onAuthStateChange:function(){return {data:{subscription:{unsubscribe:function(){}}}}}},
  from:q,rpc:function(n,a){return call('rpc',{n:n,a:a||{}})},functions:{invoke:async function(){return {data:null}}}}}};`;

// cloud: true — soxta Supabase; false — prototip rejimi (Supabase kutubxonasi yuklanmaydi).
async function setup({ server = null, cloud = false } = {}) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1300, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  page.setDefaultTimeout(8000);
  const logs = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()) });
  page.on('pageerror', e => logs.push('PAGEERROR: ' + e.message));
  if (cloud) await page.exposeFunction('__sb', async (op, a) => JSON.stringify(server.handle(op, JSON.parse(a))));
  await page.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ contentType: 'application/javascript', body: cloud ? FAKE_SB : '/* supabase yo‘q */' }));
  return { browser, ctx, page, logs, url: BASE + 'director.html' };
}

// Direktor Dilmurod: 90 123 45 67 / 4826
async function login(page, url) {
  await page.goto(url);
  await page.waitForSelector('#auth-phone', { timeout: 15000 });
  await page.fill('#auth-phone', '90 123 45 67'); await page.fill('#auth-pin', '4826');
  await Promise.all([page.waitForEvent('load', { timeout: 20000 }), page.click('.auth-submit')]);
  await page.waitForFunction(() => document.documentElement.classList.contains('auth-ok'), null, { timeout: 15000 });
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

module.exports = { makeServer, setup, login, openContent, pick, item, msg, sleep, USER };
