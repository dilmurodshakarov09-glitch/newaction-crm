// Standart darslar alohida faylda (student-seed.js): faqat kerak bo'lganda yuklanadi. tests/student/run.sh ichida.
const H = require('./harness'), fs = require('fs'), path = require('path'), assert = require('assert');
const R = path.join(__dirname, '../..');
const w = {}; new Function('window', fs.readFileSync(R + '/student-seed.js', 'utf8'))(w); const full = () => JSON.parse(w.NAStudentSeed(null));
let bad = 0; const T = async (n, f) => { try { const r = await f(); console.log('✔', n, r ? JSON.stringify(r) : '') } catch (e) { bad++; console.log('✘', n, e.message.slice(0, 400)) } };
async function open(server, { sess = true, pre } = {}) {
  const S = await H.setup({ server }); const files = []; S.page.on('request', r => { if (/student-seed/.test(r.url())) files.push(r.url()) });
  if (sess) await S.page.addInitScript(() => localStorage.setItem('newActionCloudAuthV1', '{}'));
  return Object.assign(S, { files, bank: () => S.page.evaluate(() => { const b = JSON.parse(localStorage.getItem('newActionContentV1') || 'null'); return b && { n: Object.keys(b.items).length, mig: b.mig, l: (b.items['Beginner|1|Listening'] || {}).audio, r: !!b.items['Elementary|2|Reading 2'] } }) });
}
const srv = c => { const s = H.makeServer({ contentPad: 0 }); s.st.newActionContentV1.data = c; return s };
(async () => {
  await T('birinchi kirish: bank kelguncha «Darslar yuklanmoqda», keyin panel; katta fayl yuklanmaydi; ikkinchi ochilish darhol', async () => {
    const s = srv(full()), rpc = s.rpc; let slow = true; s.rpc = async (n, a) => { if (n === 'student_state_since' && slow) await H.sleep(3000); return rpc(n, a) };
    const { browser, page, url, files, bank } = await open(s); await page.goto(url);
    await page.waitForSelector('text=Darslar yuklanmoqda', { timeout: 2500 }); await page.waitForSelector('#app.on', { timeout: 15000 });
    const b = await bank(); assert.ok(b.n >= 348 && b.mig.v29); await H.sleep(600); assert.equal(files.length, 0);
    slow = true; const t = Date.now(); await page.goto(url); await page.waitForSelector('#app.on', { timeout: 2500 }); const ms = Date.now() - t;
    assert.equal(files.length, 0); assert.equal(await page.evaluate(() => (localStorage.getItem('naStuSeedOk') || '').split('|')[1]), '4'); await browser.close(); return { darslar: b.n, ikkinchi_ms: ms };
  });
  await T('server banki eski (kichik tuzatishlar yo‘q): faylsiz tuzatiladi va saqlanadi', async () => {
    const c = full(); delete c.mig.v29; c.items['Beginner|1|Listening'].audio = 'audio/b1-m1-listening.mp3';
    const { browser, page, url, files, bank } = await open(srv(c)); await page.goto(url); await page.waitForSelector('#app.on', { timeout: 15000 }); await H.sleep(500);
    const b = await bank(); assert.equal(b.l, 'audio/b1-m1-listening-v2.mp3'); assert.equal(files.length, 0);
    await page.goto(url); await page.waitForSelector('#app.on'); assert.equal((await bank()).l, 'audio/b1-m1-listening-v2.mp3'); await browser.close();
  });
  await T('bankda standart dars yetishmasa: fayl bir marta yuklanadi, dars qo‘shiladi', async () => {
    const c = full(); delete c.items['Elementary|2|Reading 2']; delete c.seeded['Elementary|2|Reading 2'];
    const { browser, page, url, files, bank } = await open(srv(c)); await page.goto(url); await page.waitForSelector('#app.on', { timeout: 15000 }); await H.sleep(800);
    assert.ok((await bank()).r); const n = files.length; assert.ok(n >= 1); await page.goto(url); await page.waitForSelector('#app.on'); await H.sleep(500); assert.equal(files.length, n); assert.ok((await bank()).r); await browser.close();
  });
  await T('direktor o‘chirgan dars (seeded belgisi bor) qaytib kelmaydi', async () => {
    const c = full(); delete c.items['Elementary|2|Reading 2'];
    const { browser, page, url, files, bank } = await open(srv(c)); await page.goto(url); await page.waitForSelector('#app.on', { timeout: 15000 }); await H.sleep(500);
    assert.equal((await bank()).r, false); assert.equal(files.length, 0); await browser.close();
  });
  await T('birinchi kirishda server javob bermasa: standart darslar fayldan', async () => {
    const s = srv(full()); s.rpc = async () => ({ error: { message: 'x' } });
    const { browser, page, url, files, bank } = await open(s); await page.goto(url); await page.waitForFunction(() => { const a = document.getElementById('auth'); return localStorage.getItem('newActionContentV1') && !/yuklanmoqda/.test(a.textContent) }, null, { timeout: 15000 });
    const b = await bank(); assert.ok(b.n >= 348); assert.equal(files.length, 1); await browser.close();
  });
  console.log(bad ? 'XATO ' + bad : "5/5 o'tdi"); process.exit(bad ? 1 : 0);
})();
