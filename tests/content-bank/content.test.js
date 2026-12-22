// director.html + darslar banki: v301 hodisasini qayta hosil qilish va tuzatishni tekshirish (faqat soxta ma'lumot, mahalliy Postgres).
// Ishlatish: tests/content-bank/run.sh [ssenariy nomlari...]
const { execSync } = require('child_process');
const H = require('./harness');
const { CT } = H;
const K_ED = 'Beginner|1|Writing'; // C ssenariysida tahrirlanadigan dars

const INCIDENT_REF = process.env.INCIDENT_REF || '8081227'; // 2026-12-19 07:30 da ishlagan director.html
const BEFORE_REF = process.env.BEFORE_REF || '7bf7991';     // lazy-load bor, lekin want()/_b tuzatishisiz
const git = ref => execSync(`git show ${ref}:director.html`, { cwd: require('path').resolve(__dirname, '../..'), maxBuffer: 64 << 20 }).toString('utf8');

const INTACT = s => s.writingEdit && s.listeningQs === 16 && s.qiData === 0 && s.qiUrl > 0 && s.imgData === 0 && s.serverOnly && s.withB === 0 && s.newerT === 0;
const DAMAGED = s => !s.writingEdit || s.listeningQs !== 16 || s.qiData > 0;

// A: hodisa (eski director, inline seeds, bank brauzerda yo'q, VER'da CT versiyasi bor).
// Productionda boot standart darslar tugagach ishlagan va faqat standart darslar yuborilgan; bu yerda boot ular orasida
// ishlashi mumkin — unda m3 birlashtirishda ham mahalliy (standart) qiymatlar serverdagilarni bosadi. Ikkalasi ham buzilish.
async function scenarioA({ sql, file, html, expect }) {
  await H.loadSql(sql); await H.resetDb(H.serverBank());
  const S = H.makeServer();
  const { browser, page, logs } = await H.open({ server: S, file, variants: html ? { [file]: html } : {}, seedLS: H.cloudLS() });
  try {
    const put = await H.waitFor(() => H.ctPuts(S).find(p => !p.error), 300000, 500);
    await H.sleep(3000);
    return { put, S, logs, page };
  } finally { await browser.close() }
}

// B: lazy-load director; bank brauzerda yo'q, lekin boot paytida CT "dirty" edi
async function scenarioB({ sql, file, html }) {
  await H.loadSql(sql); await H.resetDb(H.serverBank());
  const S = H.makeServer();
  const { browser, page, logs } = await H.open({ server: S, file, variants: html ? { [file]: html } : {}, seedLS: H.cloudLS({ dirty: [CT] }) });
  try {
    const view = await H.openContent(page);
    await H.waitFor(() => H.ctPuts(S).length, 8000);
    await H.sleep(2500);
    return { view, S, logs };
  } finally { await browser.close() }
}

// C: oddiy tahrir (bank serverdan olingan): Beginner 1 Writing mavzusiga " [E2E]" qo'shiladi
async function scenarioC({ sql, file, html }) {
  await H.loadSql(sql); await H.resetDb(H.serverBank());
  const S = H.makeServer();
  const seed = H.cloudLS(); seed.newActionSyncVerV1 = JSON.stringify({ newActionDemoOffV1: 5 });
  const { browser, page, logs } = await H.open({ server: S, file, variants: html ? { [file]: html } : {}, seedLS: seed });
  try {
    const view = await H.openContent(page);
    if (view !== 'editor') return { view, S, logs };
    await page.selectOption('#ct-l', '0'); await page.selectOption('#ct-m', '1'); await page.selectOption('#ct-s', 'Writing');
    const before = await page.inputValue('#ct-a'); // Writing mavzusi
    await page.fill('#ct-a', before + ' [E2E]');
    await page.click('#ct-save');
    const msg = await page.textContent('#ct-msg');
    const put = await H.waitFor(() => H.ctPuts(S).find(p => !p.error), 15000);
    await H.sleep(1500);
    const local = await page.evaluate(([k, e]) => { const b = JSON.parse(localStorage.getItem(k)); return b.items[e] }, [CT, K_ED]);
    return { view, msg, put, S, logs, local };
  } finally { await browser.close() }
}

const SCEN = {
  A_incident_oldsql: async () => {
    const r = await scenarioA({ sql: 'old', file: 'director_incident.html', html: git(INCIDENT_REF) });
    const row = await H.serverRow(), s = H.summary(row.data);
    return { ok: !!r.put && DAMAGED(s), want: 'hodisa qayta hosil bo‘ladi (server bank buziladi)', s, ver: row.version, put: r.put && { size: r.put.size, ver: r.put.ver } };
  },
  A_incident_newsql: async () => {
    const r = await scenarioA({ sql: 'new', file: 'director_incident.html', html: git(INCIDENT_REF) });
    const row = await H.serverRow(), s = H.summary(row.data);
    return { ok: !!r.put && INTACT(s) && row.version === 300, want: 'eski director yuborsa ham server bank o‘zgarmaydi', s, ver: row.version, put: r.put && { size: r.put.size, ver: r.put.ver } };
  },
  B_before_oldsql: async () => {
    const r = await scenarioB({ sql: 'old', file: 'director_before.html', html: git(BEFORE_REF) });
    const row = await H.serverRow(), s = H.summary(row.data);
    return { ok: DAMAGED(s), want: `tuzatishgacha (${BEFORE_REF}) teshik: faqat standart darslar yuboriladi`, view: r.view, s, ver: row.version, puts: H.ctPuts(r.S).length };
  },
  B_fixed_oldsql: async () => {
    const r = await scenarioB({ sql: 'old', file: 'director.html' });
    const row = await H.serverRow(), s = H.summary(row.data);
    return { ok: r.view === 'editor' && INTACT(s) && row.version === 300, want: 'tuzatilgan director: bank serverdan olinadi, hech narsa bosilmaydi (eski SQL bilan ham)', view: r.view, s, ver: row.version, puts: H.ctPuts(r.S).length };
  },
  B_fixed_newsql: async () => {
    const r = await scenarioB({ sql: 'new', file: 'director.html' });
    const row = await H.serverRow(), s = H.summary(row.data);
    return { ok: r.view === 'editor' && INTACT(s) && row.version === 300, want: 'tuzatilgan director + yangi SQL', view: r.view, s, ver: row.version, puts: H.ctPuts(r.S).length };
  },
  C_fixed_newsql_edit: async () => {
    const r = await scenarioC({ sql: 'new', file: 'director.html' });
    const row = await H.serverRow(), s = H.summary(row.data), it = row.data.items[K_ED];
    const ok = !!r.put && /\[E2E\]/.test(JSON.stringify(it)) && !('_b' in it) && it._t > H.T_SRV && s.withB === 0 && s.qiData === 0 && s.listeningQs === 16 && s.serverOnly && s.newerT === 1 && row.version === 301;
    return { ok, want: 'oddiy tahrir qabul qilinadi, _b saqlanmaydi, boshqa darslar va rasmlar joyida', view: r.view, msg: r.msg, s, ver: row.version, sentB: r.put && r.put.sent.items[K_ED]._b, localB: r.local && r.local._b };
  },
  C_before_newsql_edit: async () => {
    const r = await scenarioC({ sql: 'new', file: 'director_before.html', html: git(BEFORE_REF) });
    const row = await H.serverRow(), s = H.summary(row.data), it = row.data.items[K_ED];
    const ok = !!r.put && /\[E2E\]/.test(JSON.stringify(it)) && s.withB === 0 && s.qiData === 0 && s.listeningQs === 16 && s.newerT === 1 && row.version === 301;
    return { ok, want: `ochiq qolgan eski oyna (${BEFORE_REF}, _b yo‘q) tahriri yangi SQL bilan ham qabul qilinadi`, view: r.view, s, ver: row.version };
  },
  C_fixed_oldsql_edit: async () => {
    const r = await scenarioC({ sql: 'old', file: 'director.html' });
    const row = await H.serverRow(), s = H.summary(row.data), it = row.data.items[K_ED];
    const ok = !!r.put && /\[E2E\]/.test(JSON.stringify(it)) && s.qiData === 0 && s.listeningQs === 16 && s.newerT === 1 && row.version === 301;
    return { ok, want: 'tuzatilgan director hozirgi (eski) SQL bilan ham ishlaydi (_b vaqtincha saqlanishi mumkin)', view: r.view, s, ver: row.version, storedB: '_b' in it };
  },
};

(async () => {
  const names = process.argv.slice(2).filter(Boolean);
  const run = names.length ? names : Object.keys(SCEN);
  let fail = 0;
  for (const n of run) {
    if (!SCEN[n]) { console.log('?? ' + n); fail++; continue }
    const t0 = Date.now();
    let r; try { r = await SCEN[n]() } catch (e) { r = { ok: false, error: e.message } }
    if (!r.ok) fail++;
    console.log(`${r.ok ? 'PASS' : 'FAIL'} ${n} (${((Date.now() - t0) / 1000).toFixed(0)} s) — ${r.want || ''}`);
    const { ok, want, ...rest } = r; console.log('     ' + JSON.stringify(rest));
  }
  console.log(`\n${run.length - fail}/${run.length} o‘tdi`);
  process.exit(fail ? 1 : 0);
})();
