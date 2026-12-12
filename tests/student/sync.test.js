// student.html: sinxronlash, xotira to'lishi, eskirgan darslar va Speaking oqimi testlari.
// Har test soxta Supabase bilan ishlaydi (haqiqiy serverga hech narsa yozilmaydi).
const H = require('./harness');
const assert = require('assert');
const only = process.argv[2];
const results = [];
async function test(name, fn) {
  if (only && !name.includes(only)) return;
  const t0 = Date.now();
  try { const info = await fn(); results.push({ name, ok: true, info }); console.log('✔', name, info ? JSON.stringify(info) : '', ((Date.now() - t0) / 1000).toFixed(1) + 's'); }
  catch (e) { results.push({ name, ok: false }); console.log('✘', name, '\n   ', e.message); }
}
const isOld = f => f === 'student_old.html';

(async () => {
  const jpeg = await H.makeJpeg();

  for (const file of H.FILES) {
    await test(`[${file}] student_put "uchib" turganda Keyingi bosilsa savol orqaga qaytmaydi`, async () => {
      const server = H.makeServer({ jpeg });
      const { browser, page, url } = await H.setup({ server, file });
      try {
        await page.goto(url); await H.openSpeaking(page); await H.sleep(3000);
        let release; server.hold = new Promise(r => release = r); server.holdCount = 1;
        await page.click('[data-act=spnext]');           // i 0 -> 1; flush 1,2 s dan keyin
        await H.sleep(1800);
        assert.strictEqual(server.holdCount, 0, 'student_put ushlab turilmadi');
        await page.click('[data-act=spnext]');           // i 1 -> 2 so'rov davomida
        release(); await H.sleep(4000);
        const st = await H.runState(page), srv = server.st.newActionStudentAppV1.data.u['7'];
        const info = { ui: (await H.qN(page))[0], local: st.run.i, server: srv.run.sp.i };
        await page.reload(); await H.sleep(3500); info.afterReload = (await H.runState(page)).run.i;
        if (isOld(file)) { assert.notStrictEqual(info.local, 2, 'eski kodda xato qayta chiqishi kutilgan edi'); return Object.assign(info, { note: 'eski kod: xato tasdiqlandi' }) }
        assert.deepStrictEqual(info, { ui: 3, local: 2, server: 2, afterReload: 2 });
        return info;
      } finally { await browser.close() }
    });

    await test(`[${file}] xotira to'la (QuotaExceededError): Keyingi ishlaydi, topshirish serverga yetadi`, async () => {
      const server = H.makeServer({ jpeg });
      const { browser, page, url } = await H.setup({ server, file, quota: 1e12 });
      try {
        await page.goto(url); await H.openSpeaking(page); await H.sleep(2500);
        await page.evaluate(() => { window.__quotaLimit = 1 });   // endi har bir localStorage yozuvi xato beradi
        if (isOld(file)) {
          await page.click('[data-act=spnext]'); await H.sleep(400); await page.click('[data-act=spnext]'); await H.sleep(400);
          const q = (await H.qN(page))[0]; assert.strictEqual(q, 1, 'eski kodda savol joyida qolishi kutilgan edi'); return { q, note: 'eski kod: xato tasdiqlandi' }
        }
        let toast = '';
        page.on('console', m => { if (/Qurilma xotirasi/.test(m.text())) toast = m.text() });
        await H.walk(page, { mic: 'fake' });
        const body = await page.innerText('body');
        assert.ok(/natijasi/.test(body), 'natija sahifasi chiqmadi');
        await H.sleep(5000);
        const fails = await page.evaluate(() => window.__quotaFails);
        assert.ok(fails > 0, 'kvota xatosi simulyatsiya qilinmadi');
        assert.ok(toast, 'ogohlantirish (console + toast) chiqmadi');
        const su = server.st.newActionStudentAppV1.data.u['7'];
        assert.strictEqual(su.attempts.length, 1, 'urinish serverga yetmadi');
        const audio = Object.keys((server.st.newActionSpeakAudioV1 || { data: {} }).data).length;
        assert.strictEqual(audio, 6, 'audio serverga yetmadi');
        return { quotaFails: fails, serverAttempts: 1, serverAudio: audio };
      } finally { await browser.close() }
    });

    await test(`[${file}] eskirgan darslar + "joriy" versiya: darslar qayta olinadi`, async () => {
      const server = H.makeServer({ jpeg });
      const oldContent = JSON.stringify({ items: { 'Pre-Intermediate|1|Old': { title: 'old', topic: 'x' } }, seeded: {}, mig: {} });
      const seedLS = {
        newActionContentV1: oldContent,
        newActionStuSyncVerV1: JSON.stringify({ newActionContentV1: 4, newActionDirectorSharedV1: 3, newActionStudentAppV1: 5, newActionStudentWorksV1: 2 }),
        newActionDirectorSharedV1: JSON.stringify(server.st.newActionDirectorSharedV1.data), newActionStudentAppV1: JSON.stringify({ v10: 1, u: {} }), newActionStudentWorksV1: JSON.stringify({ items: [] }),
      };
      const { browser, page, url } = await H.setup({ server, file, seedLS });
      try {
        await page.goto(url); await H.openSpeaking(page);
        const n = (await H.qN(page))[1], trending = (await page.innerText('body')).includes('Trending');
        if (isOld(file)) { assert.ok(!trending, 'eski kodda eski dars ko‘rinishi kutilgan edi'); return { questions: n, note: 'eski kod: xato tasdiqlandi' } }
        assert.strictEqual(n, 6); assert.ok(trending);
        for (let i = 0; i < 3; i++) { await page.click('[data-act=spnext]'); await H.sleep(250) }
        assert.strictEqual((await H.qN(page))[0], 4);
        assert.ok(await page.$('img[src^="data:image/jpeg"]'), '4-savol rasmi yo‘q');
        const idb = await H.idbDump(page);
        assert.ok(idb.content && idb.content.hasSpk && idb.content.ver === 4, 'IndexedDB’da yangi darslar yo‘q');
        const lsKeys = await page.evaluate(() => Object.keys(localStorage));
        assert.ok(!lsKeys.includes('newActionContentV1'), 'darslar localStorage’dan olib tashlanmadi');
        assert.ok(!lsKeys.includes('newActionStuSyncVerV1'), 'eski versiya kaliti qoldi');
        return { questions: n, image: true, idbContentVer: idb.content.ver };
      } finally { await browser.close() }
    });
  }

  for (const mic of ['fake', 'deny']) {
    await test(`Pre-Intermediate|1|Speaking 1 boshidan topshirishgacha (mikrofon: ${mic === 'fake' ? 'soxta' : 'rad etilgan'}) + audio`, async () => {
      const server = H.makeServer({ jpeg,
        serverAudio: { '7|P1|1|Speaking 1|0': 'data:audio/webm;base64,AAAA', '9|X|1|Speaking 1|0': 'data:audio/webm;base64,BBBB' },
        works: [{ id: 'wold', studentId: 7, group: 'P1', kind: 'Speaking', title: 'Speaking 1 · Module 1', spk: { pre: '7|P1|1|Speaking 1', qs: [], items: [] }, score: 4, status: 'done' }] });
      // eski qurilma: localStorage'da hech bir ishga bog'lanmagan (yetim) audio
      const seedLS = { newActionSpeakAudioV1: JSON.stringify({ '7|P1|1|Speaking 1#zzold|0': 'data:audio/webm;base64,CCCC' }) };
      const { browser, page, url, logs } = await H.setup({ server, mic, seedLS });
      try {
        await page.goto(url); await H.openSpeaking(page);
        const steps = await H.walk(page, { mic });
        assert.ok(/natijasi/.test(await page.innerText('body')), 'natija chiqmadi');
        await H.sleep(9000);
        const st = await H.runState(page);
        assert.strictEqual(st.attempts, 1); assert.strictEqual(st.run, null);
        const work = server.st.newActionStudentWorksV1.data.items.find(w => w.id !== 'wold');
        assert.ok(work && /^7\|P1\|1\|Speaking 1#/.test(work.spk.pre), 'ishda (work) yangi urinish kaliti yo‘q');
        assert.strictEqual(work.spk.items.length, 6);
        const srv = Object.keys((server.st.newActionSpeakAudioV1 || { data: {} }).data);
        assert.ok(srv.includes('7|P1|1|Speaking 1|0'), 'ustozdagi eski audio o‘chib ketdi');
        assert.ok(srv.includes('9|X|1|Speaking 1|0'), 'boshqa o‘quvchi audiosi o‘chib ketdi');
        assert.ok(!srv.some(k => k.includes('#zzold')), 'yetim audio serverda qoldi');
        const mine = srv.filter(k => k.startsWith(work.spk.pre + '|'));
        assert.strictEqual(mine.length, mic === 'fake' ? 6 : 0);
        const idb = await H.idbDump(page);
        assert.ok(!idb.audioKeys.some(k => k.includes('#zzold')), 'yetim audio qurilmada qoldi');
        assert.ok(!(await page.evaluate(() => Object.keys(localStorage).includes('newActionSpeakAudioV1'))), 'audio localStorage’da qoldi');
        assert.strictEqual(steps.filter(s => s.audio).length, mic === 'fake' ? 6 : 0);
        const badge = await page.evaluate(() => (document.getElementById('naCloudBadge') || {}).textContent);
        assert.strictEqual(badge, '☁ Saqlandi');
        assert.ok(!logs.some(l => /PAGEERROR/.test(l)), logs.filter(l => /PAGEERROR/.test(l)).join('\n'));
        return { steps: steps.map(s => s.q + (s.audio ? '🔊' : '·')).join(' '), serverAudioMine: mine.length, idbAudio: idb.audioKeys.length };
      } finally { await browser.close() }
    });
  }

  const bad = results.filter(r => !r.ok).length;
  console.log(`\n${results.length - bad}/${results.length} o'tdi`);
  process.exit(bad ? 1 : 0);
})();
