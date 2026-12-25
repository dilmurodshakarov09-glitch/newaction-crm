// director.html darslar banki (newActionContentV1) E2E testlari uchun yordamchi:
// soxta Supabase (brauzerda) -> Node -> mahalliy Postgres'dagi haqiqiy state_put / st_content_merge.
// Faqat soxta ma'lumot. Ishlatish: tests/content-bank/run.sh
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const vm = require('vm');

const ROOT = path.resolve(__dirname, '../..');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:8766/';
const DB = process.env.NA_DB;
const PSQL = (process.env.PSQL || 'psql').split(' ').filter(Boolean);
const UID = '00000000-0000-4000-8000-0000000000d1'; // soxta direktor
const CT = 'newActionContentV1';
const T_SRV = Date.now() - 86400000; // serverdagi darslar _t si (kecha)

function psql(sql) {
  return new Promise(res => {
    const p = spawn(PSQL[0], [...PSQL.slice(1), '-X', '-q', '-t', '-A', '-v', 'ON_ERROR_STOP=1', '-d', DB]);
    const out = [], err = [];
    p.stdout.on('data', d => out.push(d)); p.stderr.on('data', d => err.push(d));
    p.on('close', code => res({ code, out: Buffer.concat(out).toString('utf8'), err: Buffer.concat(err).toString('utf8') }));
    p.stdin.end(sql);
  });
}
const lit = s => { s = String(s); if (s.includes('$naj$')) throw new Error('dollar tag'); return '$naj$' + s + '$naj$' };
const errMsg = e => { const m = /ERROR:\s+(.*)/.exec(e); return m ? m[1].trim() : e.trim() };
async function q1(sql) { const r = await psql(sql); if (r.code) throw new Error(errMsg(r.err)); return r.out.trim() }

// SQL: 'old' — hozirgi production (item-merge), 'new' — item-merge + merge-guard
async function loadSql(mode) {
  const files = ['tests/content-merge/stubs.sql', 'tools/sql/2026-12-content-item-merge.sql'];
  if (mode === 'new') files.push('tools/sql/2026-12-content-merge-guard.sql');
  for (const f of files) { const r = await psql(fs.readFileSync(path.join(ROOT, f), 'utf8')); if (r.code) throw new Error(f + ': ' + errMsg(r.err)) }
}

// content-seed.js ni bo'sh localStorage'da ishga tushirib, faqat standart darslardan iborat bankni olish
function seedsOnlyBank() {
  const store = {}; const ls = { getItem: k => k in store ? store[k] : null, setItem: (k, v) => { store[k] = String(v) }, removeItem: k => { delete store[k] } };
  const win = { localStorage: ls }; win.window = win; vm.createContext(win);
  vm.runInContext(fs.readFileSync(path.join(ROOT, 'content-seed.js'), 'utf8'), win); win.NAContentSeed();
  return JSON.parse(store[CT]);
}

// Serverdagi "boy" bank: standart darslar + direktor tahrirlari + tashqi rasm manzillari (v299 ga o'xshash)
const K_WR = 'Pre-Intermediate|2|Writing 1', K_LI = 'Pre-Intermediate|9|Listening 1', K_ONLY = 'Pre-Intermediate|1|Speaking 9';
function serverBank() {
  const b = seedsOnlyBank();
  for (const [k, it] of Object.entries(b.items)) {
    it._t = T_SRV;
    if (it.qi) for (const n of Object.keys(it.qi)) it.qi[n] = 'https://img.invalid/content-img?id=' + encodeURIComponent(k) + '-' + n;
    if (it.img) it.img = 'https://img.invalid/content-img?id=' + encodeURIComponent(k);
  }
  const w = b.items[K_WR]; w.topic = 'SERVER EDIT: ' + w.topic; w.updatedAt = '2026-12-18 14:32';
  const l = b.items[K_LI]; l.qs = l.qs.concat([1, 2, 3, 4, 5, 6].map(i => Object.assign({}, l.qs[0], { extra: i }))); l.updatedAt = '2026-12-18 14:40';
  b.items[K_ONLY] = { title: 'Faqat serverda (direktor qo‘shgan)', qs: ['Q1', 'Q2'], time: 5, updatedAt: '2026-12-18 12:00', _t: T_SRV };
  b.deleted = {};
  return b;
}

async function resetDb(bank, ver = 300) {
  await q1(`truncate app_private.app_state_store; truncate app_private.state_backups;
   insert into app_private.app_state_store(key,data,version) values (${lit(CT)}, ${lit(JSON.stringify(bank))}::jsonb, ${ver}), ('newActionDemoOffV1', '1'::jsonb, 5);`);
}
async function serverRow(k = CT) {
  const s = await q1(`select json_build_object('data',data,'version',version)::text from app_private.app_state_store where key=${lit(k)}`);
  return s ? JSON.parse(s) : null;
}

// Serverdagi bank holati: test tekshiruvlari uchun qisqa xulosa
function summary(b) {
  const it = b.items || {}, ks = Object.keys(it);
  const qiVals = ks.flatMap(k => it[k].qi ? Object.values(it[k].qi) : []), imgVals = ks.map(k => it[k].img).filter(Boolean);
  return {
    items: ks.length,
    writingEdit: !!(it[K_WR] && /^SERVER EDIT/.test(it[K_WR].topic || '')),
    listeningQs: it[K_LI] ? it[K_LI].qs.length : null,
    qiUrl: qiVals.filter(v => /^https:/.test(v)).length, qiData: qiVals.filter(v => /^data:/.test(v)).length,
    imgUrl: imgVals.filter(v => /^https:/.test(v)).length, imgData: imgVals.filter(v => /^data:/.test(v)).length,
    serverOnly: !!it[K_ONLY],
    withB: ks.filter(k => '_b' in it[k]).length,
    newerT: ks.filter(k => it[k]._t > T_SRV).length,
  };
}

// Soxta Supabase mijoz: so'rovlar Node orqali mahalliy Postgres'ga boradi
const FAKE_SB = `window.supabase={createClient:function(){
 var UID=${JSON.stringify(UID)};
 function Q(table){var st={table:table,op:'select',cols:'*',f:[],single:false};var b={
  select:function(c){if(st.op==='select')st.cols=c||'*';return b},
  eq:function(c,v){st.f.push(['eq',c,v]);return b},in:function(c,v){st.f.push(['in',c,v]);return b},
  contains:function(c,v){st.f.push(['contains',c,v]);return b},filter:function(c,o,v){st.f.push(['filter',c,o,v]);return b},
  match:function(o){Object.keys(o).forEach(function(c){st.f.push(['eq',c,o[c]])});return b},
  order:function(){return b},limit:function(){return b},range:function(){return b},
  delete:function(){st.op='delete';return b},upsert:function(v){st.op='upsert';st.v=v;return b},insert:function(v){st.op='insert';st.v=v;return b},update:function(v){st.op='update';st.v=v;return b},
  maybeSingle:function(){st.single=true;return b},single:function(){st.single=true;return b},
  then:function(ok,no){return window.__q(JSON.stringify(st)).then(function(s){return JSON.parse(s)}).then(ok,no)}};return b}
 return {
  auth:{getSession:async function(){return{data:{session:{user:{id:UID},access_token:'test'}}}},getUser:async function(){return{data:{user:{id:UID}}}},
   onAuthStateChange:function(){return{data:{subscription:{unsubscribe:function(){}}}}},signOut:async function(){return{}},signInWithPassword:async function(){return{error:{message:'test'}}}},
  from:Q,
  rpc:async function(n,a){return JSON.parse(await window.__rpc(n,JSON.stringify(a||{})))},
  functions:{invoke:async function(){return{data:null,error:null}}},
  channel:function(){var c={on:function(){return c},subscribe:function(){return c},unsubscribe:function(){}};return c},removeChannel:function(){}
 }}};`;

function makeServer() {
  const S = { puts: [], calls: [] };
  S.rpc = async (name, a) => {
    S.calls.push(name);
    if (name === 'state_acl') return { data: { all: true, deny: [] } };
    if (name === 'staff_pin_list') return { data: {} };
    if (name === 'state_put' || name === 'state_del') {
      const sql = name === 'state_put'
        ? `set test.uid=${lit(UID)}; select public.state_put(${lit(a.p_key)}, ${lit(JSON.stringify(a.p_data))}::jsonb, ${Number(a.p_version) || 0});`
        : `set test.uid=${lit(UID)}; select public.state_del(${lit(a.p_key)});`;
      const r = await psql(sql);
      const rec = { name, k: a.p_key, size: name === 'state_put' ? Buffer.byteLength(JSON.stringify(a.p_data)) : 0, at: Date.now() };
      if (name === 'state_put' && a.p_key === CT) rec.sent = a.p_data;
      S.puts.push(rec);
      if (r.code) { rec.error = errMsg(r.err); return { error: { message: rec.error } } }
      rec.ver = name === 'state_put' ? Number(r.out.trim().split('\n').pop()) : null;
      return { data: rec.ver };
    }
    return { data: null };
  };
  S.query = async st => {
    S.calls.push('from:' + st.table + ':' + st.op);
    if (st.table === 'profiles') { const p = { id: UID, full_name: 'Test Direktor', phone: '998900000001', role: 'super_admin', branch_id: null, active: true, position: 'Direktor' }; return { data: st.single ? p : [p], error: null } }
    if (st.table !== 'app_state' || st.op !== 'select') return { data: st.single ? null : [], error: null };
    const cols = String(st.cols).split(',').map(s => s.trim()).filter(c => ['key', 'data', 'version'].includes(c));
    const where = st.f.map(([op, c, v]) => {
      if (c !== 'key') return 'true';
      if (op === 'eq') return 'key=' + lit(v);
      if (op === 'in') return 'key in (' + (v.length ? v.map(lit).join(',') : 'null') + ')';
      return 'true';
    });
    const sql = `select coalesce(json_agg(json_build_object(${cols.map(c => `'${c}',${c}`).join(',')})),'[]'::json)::text from app_private.app_state_store${where.length ? ' where ' + where.join(' and ') : ''}`;
    const r = await psql(sql);
    if (r.code) return { data: null, error: { message: errMsg(r.err) } };
    const rows = JSON.parse(r.out.trim() || '[]');
    return { data: st.single ? (rows[0] || null) : rows, error: null };
  };
  return S;
}

// Sahifani ochish. file: brauzer ochadigan yo'l; variants: { 'director_x.html': html matni } (bir xil origin)
async function open({ server, file, seedLS, variants = {} }) {
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1, serviceWorkers: 'block' });
  await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await ctx.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ contentType: 'application/javascript', body: FAKE_SB }));
  for (const [name, html] of Object.entries(variants)) await ctx.route('**/' + name, r => r.fulfill({ contentType: 'text/html; charset=utf-8', body: html }));
  await ctx.exposeFunction('__rpc', async (n, a) => JSON.stringify(await server.rpc(n, JSON.parse(a))));
  await ctx.exposeFunction('__q', async s => JSON.stringify(await server.query(JSON.parse(s))));
  await ctx.addInitScript(seed => {
    if (seed && !sessionStorage.getItem('__seeded')) { sessionStorage.setItem('__seeded', '1'); localStorage.clear(); Object.entries(seed).forEach(([k, v]) => localStorage.setItem(k, v)) }
  }, seedLS || null);
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', m => { if (m.type() === 'error' || m.type() === 'warning') logs.push(m.type() + ': ' + m.text()) });
  page.on('pageerror', e => logs.push('PAGEERROR: ' + e.message));
  await page.goto(BASE + file, { waitUntil: 'commit', timeout: 300000 });
  return { browser, ctx, page, logs };
}

// Bulut rejimidagi brauzer holati: hisob tayyor, demo o'chirilgan, darslar banki brauzerda YO'Q (boshqa panel o'chirgan)
function cloudLS({ verCT = 300, dirty = [] } = {}) {
  return {
    newActionSyncReadyV1: UID, newActionDemoOffV1: '1', newActionSyncRecoverV1: '1',
    newActionSyncVerV1: JSON.stringify({ [CT]: verCT, newActionDemoOffV1: 5 }),
    newActionSyncDirtyV1: JSON.stringify(dirty),
  };
}

const sleep = ms => new Promise(r => setTimeout(r, ms));
async function waitFor(fn, ms, step = 250) { const end = Date.now() + ms; while (Date.now() < end) { const v = await fn(); if (v) return v; await sleep(step) } return null }
const ctPuts = S => S.puts.filter(p => p.name === 'state_put' && p.k === CT);

// "O'quv kontenti" bo'limini ochish va yuklanishini kutish
async function openContent(page) {
  // NASync boot ma'lumot o'zgarsa sahifani bir marta qayta yuklaydi (naSyncReload) — shundan keyin bo'lim ochiladi
  const end = Date.now() + 120000; let last = '';
  while (Date.now() < end) {
    try {
      await page.waitForFunction(() => typeof window.showDirectorView === 'function' && window.NASync && NASync.ready, null, { timeout: 60000 });
      const st = await page.evaluate(async () => { await NASync.ready; return { s: NASync.status(), rl: sessionStorage.getItem('naSyncReload') } });
      last = JSON.stringify(st);
      if (st.rl === '1' || st.s === 'loading') { await sleep(500); continue }
      // test: PIN kirish oynasi yashiriladi (NASync va darslar banki unga bog'liq emas)
      await page.evaluate(() => { document.documentElement.classList.add('auth-ok'); const st = document.createElement('style'); st.textContent = '#auth-overlay{display:none!important}'; document.head.append(st); showDirectorView('content') });
      const el = await page.waitForSelector('#ct-save, #ct-retry', { state: 'attached', timeout: 60000 });
      return (await el.getAttribute('id')) === 'ct-save' ? 'editor' : await page.textContent('.ct-msg');
    } catch (e) { last = e.message.split('\n')[0]; if (/closed/.test(e.message)) throw e; await sleep(500) }
  }
  throw new Error('kontent bo‘limi ochilmadi: ' + last + ' | ' + await page.evaluate(() => { const v = document.querySelector('#view-content'); return location.href + ' ' + (v ? v.className + ' ' + v.innerText.slice(0, 160) : '-') }).catch(e => e.message));
}

module.exports = { BASE, UID, CT, T_SRV, K_WR, K_LI, K_ONLY, psql, q1, loadSql, seedsOnlyBank, serverBank, resetDb, serverRow, summary, makeServer, open, cloudLS, sleep, waitFor, ctPuts, openContent };
