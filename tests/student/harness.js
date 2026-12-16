// Playwright harness for student.html: fake Supabase (state kept in Node), seeded data, simulated storage quota.
// Run: tests/student/run.sh
const { chromium } = require('playwright');
const fs = require('fs');
const BASE = process.env.BASE_URL || 'http://127.0.0.1:8765/';
const OLD_HTML = process.env.OLD_HTML || ''; // ixtiyoriy: eski student.html nusxasi (taqqoslash uchun)
const PID = '7';

const SPK_ITEM = { by: 'Direktor', qs: ["🗣️ Part 1.1 — Trending\nWhat are you up to these days? Are you studying or working at the moment?", "What do you usually do at the weekend? Are you doing anything special this weekend?", "Which social media apps are popular with you and your friends? Why?", "🗣️ Part 1.2 — Then and now\nLook at the two pictures: a mobile phone from 1983 and a smartphone today. What is different about them?", "What did people use to do before mobile phones?", "Which do you prefer, life in the past or life now? Why?"], max: 5, sec: 30, prep: [0, 0, 0, 0, 0, 0], secs: [30, 30, 30, 45, 30, 30], time: 5, title: 'Trends, free time and then & now', updatedAt: '2026-12-11 22:08' };

function makeServer(opts = {}) {
  const jpeg = opts.jpeg;
  const item = Object.assign({}, SPK_ITEM, { qi: { '3': jpeg } });
  const filler = 'x'.repeat(opts.contentPad == null ? 2000000 : opts.contentPad);
  const content = { items: { 'Pre-Intermediate|1|Speaking 1': item, 'Pre-Intermediate|1|Filler': { title: 'filler', topic: 'f', pad: filler } }, seeded: {}, mig: {} };
  const ds = {
    groups: [{ name: 'P1', course: 'Pre-Intermediate', module: '1-modul', direction: 'Ingliz tili', teacher: 'Nodira Test', status: 'Faol', branch: 'Markaz', skills: { 1: ['Speaking'] }, part: 'a/b' }],
    people: [{ id: 7, name: 'Test Student', phone: '+998 90 111 22 33' }],
    enrollments: [{ id: 'e7', personId: 7, group: 'P1', status: 'Faol', points: 0, joined: '2026-12-01', marks: {}, balance: 0 }],
    events: [],
  };
  const st = {
    newActionDirectorSharedV1: { data: ds, version: 3 },
    newActionContentV1: { data: content, version: 4 },
    newActionStudentAppV1: { data: { v10: 1, u: {} }, version: 5 },
    newActionStudentWorksV1: { data: { items: [] }, version: 2 },
  };
  if (opts.serverAudio) st.newActionSpeakAudioV1 = { data: opts.serverAudio, version: 1 };
  if (opts.works) st.newActionStudentWorksV1.data.items = opts.works;
  const S = { st, puts: [], hold: null, holdCount: 0, calls: [] };
  S.rpc = async (name, args) => {
    S.calls.push(name);
    if (name === 'student_state_since') {
      const known = args.p_known || {}, keys = {};
      for (const k of Object.keys(st)) {
        let d = st[k].data;
        if (k === 'newActionSpeakAudioV1') d = Object.fromEntries(Object.entries(d).filter(([x]) => x.startsWith(PID + '|')));
        keys[k] = (known[k] != null && Number(known[k]) === st[k].version) ? { version: st[k].version, same: true } : { data: JSON.parse(JSON.stringify(d)), version: st[k].version };
      }
      return { data: { pid: PID, keys } };
    }
    if (name === 'student_put') {
      const k = args.p_key, v = args.p_data;
      if (S.hold && S.holdCount > 0) { S.holdCount--; await S.hold; }
      S.puts.push({ k, size: JSON.stringify(v).length, v: k === 'newActionSpeakAudioV1' ? Object.keys(v) : v });
      if (JSON.stringify(v).length > 6000000) return { error: { message: 'Ma’lumot juda katta' } };
      const cur = st[k] || (st[k] = { data: {}, version: 0 });
      let nv;
      if (k === 'newActionStudentAppV1' || k === 'newActionWordTestV1') { if (!v.u || !v.u[PID]) return { data: null }; nv = JSON.parse(JSON.stringify(cur.data)); nv.u = nv.u || {}; nv.u[PID] = v.u[PID]; }
      else if (k === 'newActionSpeakAudioV1') { nv = Object.fromEntries(Object.entries(cur.data).filter(([x]) => !x.startsWith(PID + '|'))); Object.entries(v).forEach(([x, y]) => { if (x.startsWith(PID + '|')) nv[x] = y }); }
      else if (k === 'newActionStudentWorksV1') { const items = (cur.data.items || []).slice(); (v.items || []).forEach(y => { if (String(y.studentId) === PID && !items.some(w => w.id === y.id)) items.push(y) }); nv = Object.assign({}, cur.data, { items }); }
      else if (k === 'newActionDirectorSharedV1') { nv = cur.data; }
      else return { error: { message: 'Ruxsat yo‘q' } };
      if (JSON.stringify(nv) !== JSON.stringify(cur.data)) { cur.data = nv; cur.version++; }
      return { data: cur.version };
    }
    return { error: { message: 'unknown rpc ' + name } };
  };
  return S;
}

const FAKE_SB = `window.supabase={createClient:function(){return {
 auth:{getSession:async()=>({data:{session:{user:{id:'u7'}}}}),getUser:async()=>({data:{user:{id:'u7'}}}),signOut:async()=>({}),signInWithPassword:async()=>({error:{message:'no'}})},
 from:()=>({select:()=>({eq:()=>({maybeSingle:async()=>({data:{id:'u7',full_name:'Test Student',phone:'998901112233',role:'student',active:true}})})})}),
 rpc:async(n,a)=>JSON.parse(await window.__rpc(n,JSON.stringify(a||{}))),
 functions:{invoke:async()=>({data:null})}}}};`;

async function setup({ server, file = 'student.html', quota = null, mic = 'fake', seedLS = null, launch = {} } = {}) {
  const args = mic === 'fake' ? ['--use-fake-device-for-media-stream', '--use-fake-ui-for-media-stream'] : ['--deny-permission-prompts'];
  const browser = await chromium.launch({ args, ...launch });
  const ctx = await browser.newContext({ viewport: { width: 420, height: 900 }, deviceScaleFactor: 1 });
  if (mic === 'fake') await ctx.grantPermissions(['microphone'], { origin: BASE.slice(0, -1) });
  const page = await ctx.newPage();
  const logs = [];
  page.on('console', m => logs.push(m.type() + ': ' + m.text()));
  page.on('pageerror', e => logs.push('PAGEERROR: ' + e.message));
  await page.exposeFunction('__rpc', async (n, a) => JSON.stringify(await server.rpc(n, JSON.parse(a))));
  await page.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ contentType: 'application/javascript', body: FAKE_SB }));
  if (OLD_HTML) await page.route('**/student_old.html', r => r.fulfill({ contentType: 'text/html', body: fs.readFileSync(OLD_HTML, 'utf8') }));
  await page.addInitScript(({ quota, seedLS }) => { window.NA_SP_MIC = true;
    if (seedLS && !sessionStorage.getItem('__seeded')) { sessionStorage.setItem('__seeded', '1'); localStorage.clear(); Object.entries(seedLS).forEach(([k, v]) => localStorage.setItem(k, v)); }
    if (!localStorage.getItem('newActionCloudUserV1')) localStorage.setItem('newActionCloudUserV1', JSON.stringify({ name: 'Test Student', role: 'student', phone: '998901112233', at: 1 }));
    sessionStorage.setItem('naStudentSession', '7');
    if (quota !== null) {
      const raw = Storage.prototype.setItem;
      window.__quotaFails = 0;
      Storage.prototype.setItem = function (k, v) {
        if (this === localStorage) {
          let tot = 0; for (let i = 0; i < localStorage.length; i++) { const kk = localStorage.key(i); if (kk !== k) tot += kk.length + (localStorage.getItem.call(localStorage, kk) || '').length; }
          const lim = window.__quotaLimit != null ? window.__quotaLimit : quota; if (lim != null && tot + k.length + String(v).length > lim) { window.__quotaFails++; throw new DOMException('Simulated quota', 'QuotaExceededError'); }
        }
        return raw.call(this, k, v);
      };
    }
  }, { quota, seedLS });
  return { browser, ctx, page, logs, url: BASE + file };
}

async function makeJpeg() {
  const b = await chromium.launch(); const p = await b.newPage();
  const d = await p.evaluate(() => { const c = document.createElement('canvas'); c.width = 120; c.height = 80; const x = c.getContext('2d'); x.fillStyle = '#c33'; x.fillRect(0, 0, 60, 80); x.fillStyle = '#33c'; x.fillRect(60, 0, 60, 80); return c.toDataURL('image/jpeg', 0.8); });
  await b.close(); return d;
}

const sleep = ms => new Promise(r => setTimeout(r, ms));

// Navigate from the courses page to Speaking 1 (Module 1, Part a/b) and press start.
async function openSpeaking(page) {
  await sleep(3500); await page.waitForLoadState('load'); await page.waitForSelector('#app.on', { timeout: 15000 });
  await sleep(300);
  const tryClick = async sel => { const el = await page.$(sel); if (el && await el.isVisible()) { await el.click(); await sleep(250); return true } return false };
  await tryClick('[data-act=course][data-c="Ingliz tili"]');
  if (!(await page.$('[data-act=task][data-s="Speaking"]'))) await tryClick('[data-act=nav][data-p="modules"]');
  if (!(await page.$('[data-act=task][data-s="Speaking"]'))) { await tryClick('[data-act=mod][data-m="1"][data-p="1"]') || await tryClick('[data-act=mod][data-m="1"]'); }
  if (!(await tryClick('[data-act=task][data-s="Speaking"][data-p="1"]'))) await tryClick('[data-act=task][data-s="Speaking"]');
  if (process.env.DBG) console.log(await page.evaluate(() => [...document.querySelectorAll('[data-act]')].map(b => b.dataset.act + ' ' + JSON.stringify(b.dataset) + ' ' + b.textContent.trim().slice(0, 30)).join('\n')));
  await page.waitForSelector('[data-act=start]', { timeout: 5000 });
  await page.click('[data-act=start]');
  await page.waitForSelector('text=/Savol 1\//', { timeout: 5000 });
}
const qNo = async page => { const t = await page.textContent('body'); const m = /Savol (\d+)\/(\d+)/.exec(t); return m ? +m[1] : null };
const runState = page => page.evaluate(() => { const s = JSON.parse(localStorage.getItem('newActionStudentAppV1') || 'null'); const u = s && s.u && s.u['7']; return u ? { run: u.run && { i: u.run.sp && u.run.sp.i, key: u.run.key, rid: u.run.rid, ans: u.run.sp && u.run.sp.ans }, attempts: (u.attempts || []).length } : null });
const idbDump = page => page.evaluate(() => new Promise((res, rej) => { const q = indexedDB.open('newActionStudentDB', 1); q.onsuccess = () => { const db = q.result; const t = db.transaction(['kv', 'audio']); const out = {}; const a = t.objectStore('kv').get('content'); const ak = t.objectStore('audio').getAllKeys(); const am = t.objectStore('kv').get('audMeta'); t.oncomplete = () => { const c = a.result; out.content = c ? { ver: c.ver, len: c.data && c.data.length, hasSpk: !!(c.data && c.data.includes('Pre-Intermediate|1|Speaking 1')) } : null; out.audioKeys = ak.result; out.audMeta = am.result && { ver: am.result.ver, pend: am.result.pend, gone: Object.keys(am.result.gone || {}) }; db.close(); res(out) }; t.onerror = () => rej(t.error) }; q.onerror = () => rej(q.error) }));

const FILES = OLD_HTML ? ['student_old.html', 'student.html'] : ['student.html'];
module.exports = { FILES, makeServer, setup, makeJpeg, sleep, openSpeaking, qNo, runState, idbDump, PID, BASE };

async function qN(page){const t=await page.innerText('body');const m=/Savol (\d+)\/(\d+)/.exec(t);return m?[+m[1],+m[2]]:null}
// Speaking'ni boshidan topshirishgacha yurish
async function walk(page,{mic='fake',log=()=>{}}={}){const out=[];
  for(let q=1;q<=6;q++){
    const cur=await qN(page);if(!cur||cur[0]!==q)throw new Error('kutilgan savol '+q+', ekranda '+JSON.stringify(cur));
    await page.click('[data-act=sprec]');
    if(mic==='fake'){await page.waitForSelector('[data-act=spstop]',{timeout:5000});await sleep(1200);await page.click('[data-act=spstop]');}
    await page.waitForSelector('#spt',{timeout:5000});
    await page.fill('#spt','I am a student and I like learning English very much '+q+'.');
    await sleep(200);
    out.push({q,audio:!!(await page.$('audio[src^="data:audio"]'))});
    if(q<6){await page.click('[data-act=spnext]');await sleep(300)}
  }
  await page.click('[data-act=submit]');await sleep(300);if(await page.$('#okb'))await page.click('#okb');await sleep(800);
  return out}
module.exports.walk=walk;module.exports.qN=qN;
