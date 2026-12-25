// student.html: «Supporterga yozilish» (supbook.js + student_sup_* RPC) testlari. Soxta Supabase, haqiqiy serverga tegilmaydi.
const H = require('./harness');
const assert = require('assert');
const results = [];
async function test(name, fn) {
  const t0 = Date.now();
  try { const info = await fn(); results.push({ name, ok: true }); console.log('✔', name, info ? JSON.stringify(info) : '', ((Date.now() - t0) / 1000).toFixed(1) + 's'); }
  catch (e) { results.push({ name, ok: false }); console.log('✘', name, '\n   ', e.message); }
}
const NOW = '2026-12-21T10:00';
function addDays(iso, n) { const d = new Date(iso + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
function fakeBoard(S) {
  const days = [];
  for (let i = 0; i < 7; i++) { const date = addDays('2026-12-21', i), dow = new Date(date + 'T12:00:00Z').getUTCDay(); days.push({ date, dow, slots: { S1: dow === 0 ? [] : ['14:00', '14:30', '15:00', '15:30', '16:00'], S2: dow === 0 ? [] : ['09:00', '09:30', '10:00'] } }); }
  return { now: NOW, branches: ['Markaz'], supporters: [{ id: 'S1', name: 'Shaxnaz Supporter', branch: 'Markaz' }, { id: 'S2', name: 'Ziyada Supporter', branch: 'Markaz' }], days, items: JSON.parse(JSON.stringify(S.sup.items)) };
}
function withSupRpc(S) {
  S.sup = { items: [{ sup: 'S1', date: '2026-12-22', time: '14:30' }, { id: 'old1', sup: 'S1', date: '2026-12-22', time: '15:00', mine: true, name: 'Test Student', group: 'P1', module: 'Module 1', note: 'oldingi' }], calls: [], failBook: null };
  const orig = S.rpc;
  S.rpc = async (name, args) => {
    if (name === 'student_sup_board') { S.sup.calls.push(['board']); return { data: fakeBoard(S) }; }
    if (name === 'student_sup_book') {
      S.sup.calls.push(['book', args]);
      if (S.sup.failBook) return { error: { message: S.sup.failBook } };
      args.p_slots.forEach(t => S.sup.items.push({ id: 'n' + t, sup: args.p_sup, date: args.p_date, time: t, mine: true, name: args.p_name, group: args.p_group, module: args.p_module, note: args.p_note }));
      return { data: fakeBoard(S) };
    }
    if (name === 'student_sup_cancel') { S.sup.calls.push(['cancel', args.p_id]); S.sup.items = S.sup.items.filter(x => x.id !== args.p_id); return { data: fakeBoard(S) }; }
    return orig(name, args);
  };
  return S;
}
async function toHome(page) { await H.sleep(3500); await page.waitForSelector('#app.on', { timeout: 15000 }); await H.sleep(300); }

(async () => {
  await test('Bosh sahifada «Supporterga yozilish» tugmasi bor; bosilsa grafik ochiladi; ism/guruh/modul oldindan to‘ldirilgan', async () => {
    const S = withSupRpc(H.makeServer({ contentPad: 0 }));
    const { browser, page, logs, url } = await H.setup({ server: S, mic: 'none' });
    try {
      await page.goto(url); await toHome(page);
      if (!(await page.$('[data-act=supbook]'))) { const c = await page.$('[data-act=course][data-c="Ingliz tili"]'); if (c) { await c.click(); await H.sleep(300); } }
      await page.waitForSelector('[data-act=supbook]', { timeout: 5000 });
      await page.click('[data-act=supbook]');
      await page.waitForSelector('dialog.sbk-modal .sbk-day', { timeout: 5000 });
      assert.strictEqual(await page.locator('.sbk-sup').count(), 2, '2 supporter tugmasi kutilgan');
      assert.strictEqual(await page.locator('.sbk-day').count(), 7);
      assert.strictEqual(await page.locator('.sbk-s').count(), 5);
      // 22-dek: 14:30 band (ism ko‘rinmaydi), 15:00 «Siz»
      await page.click('.sbk-day >> nth=1');
      const st = await page.evaluate(() => [...document.querySelectorAll('.sbk-s')].map(b => b.className.replace('sbk-s ', '') + ':' + b.querySelector('small').textContent));
      assert.ok(st[1].startsWith('busy:Band') && st[2].startsWith('mine:Siz'), JSON.stringify(st));
      assert.strictEqual(await page.locator('.sbk-seg').count(), 0, 'o‘quvchida «Faqat izoh» bo‘lmasligi kerak');
      // shu kunga allaqachon yozilgan: tanlab bo‘lmaydi
      await page.click('.sbk-s.free >> nth=0'); assert.strictEqual(await page.locator('.sbk-s.sel').count(), 0, 'yozilgan kunda ikkinchi vaqt tanlanmasin');
      // boshqa kun: ikkinchisi bosilsa birinchisi o‘rniga tanlanadi
      await page.click('.sbk-day >> nth=2'); await page.click('.sbk-s >> nth=0'); await page.click('.sbk-s >> nth=3'); assert.strictEqual(await page.locator('.sbk-s.sel').count(), 1);
      await page.click('[data-sbk=book]'); await page.waitForSelector('dialog.sbk-dlg');
      const v = await page.evaluate(() => { const f = document.querySelector('dialog.sbk-dlg form').elements; return [f.name.value, f.group.value, f.module.value, f.note.value]; });
      assert.strictEqual(v[0], 'Test Student'); assert.strictEqual(v[1], 'P1'); assert.ok(/^Module \d+$/.test(v[2]) || v[2] === '', 'modul: ' + v[2]);
      // majburiy maydonlar
      await page.fill('dialog.sbk-dlg [name=name]', ''); await page.click('dialog.sbk-dlg button[type=submit]');
      assert.strictEqual(await page.innerText('dialog.sbk-dlg [data-err]'), 'Ism va familiyani kiriting.');
      await page.fill('dialog.sbk-dlg [name=name]', 'Test Student'); await page.fill('dialog.sbk-dlg [name=group]', ''); await page.click('dialog.sbk-dlg button[type=submit]');
      assert.strictEqual(await page.innerText('dialog.sbk-dlg [data-err]'), 'Guruhni kiriting.');
      await page.fill('dialog.sbk-dlg [name=group]', 'P1'); await page.fill('dialog.sbk-dlg [name=module]', ''); await page.click('dialog.sbk-dlg button[type=submit]');
      assert.strictEqual(await page.innerText('dialog.sbk-dlg [data-err]'), 'O‘tiladigan modulni kiriting.');
      assert.strictEqual(S.sup.calls.filter(c => c[0] === 'book').length, 0, 'majburiy maydon to‘lmaguncha serverga so‘rov ketmasligi kerak');
      // izohsiz (ixtiyoriy) yuborish
      await page.fill('dialog.sbk-dlg [name=module]', 'Module 2'); await page.click('dialog.sbk-dlg button[type=submit]'); await H.sleep(400);
      const book = S.sup.calls.find(c => c[0] === 'book');
      assert.ok(book, 'student_sup_book chaqirilmadi');
      assert.deepStrictEqual({ s: book[1].p_sup, d: book[1].p_date, t: book[1].p_slots, n: book[1].p_name, g: book[1].p_group, m: book[1].p_module, note: book[1].p_note }, { s: 'S1', d: '2026-12-23', t: ['15:30'], n: 'Test Student', g: 'P1', m: 'Module 2', note: '' });
      assert.strictEqual(await page.locator('dialog.sbk-dlg').count(), 0);
      const mine = await page.locator('.sbk-row').count();
      assert.strictEqual(mine, 2, 'Mening bandlarim: 2 ta kutilgan (1 eski + 1 yangi), bor: ' + mine);
      assert.ok(!logs.some(l => /PAGEERROR/.test(l)), logs.filter(l => /PAGEERROR/.test(l)).join('\n'));
      await page.screenshot({ path: '/tmp/sup2/shot_student.png' });
      return { mine };
    } finally { await browser.close(); }
  });

  await test('Server xatosi (band vaqt) ko‘rsatiladi, o‘z bandini bekor qilish ikki bosqichli, bir kunda 1 ta', async () => {
    const S = withSupRpc(H.makeServer({ contentPad: 0 }));
    const { browser, page, url } = await H.setup({ server: S, mic: 'none' });
    try {
      await page.goto(url); await toHome(page);
      if (!(await page.$('[data-act=supbook]'))) { const c = await page.$('[data-act=course][data-c="Ingliz tili"]'); if (c) { await c.click(); await H.sleep(300); } }
      await page.click('[data-act=supbook]'); await page.waitForSelector('dialog.sbk-modal .sbk-day');
      // server xatosi
      S.sup.failBook = 'Bu vaqt band (14:00). Sahifani yangilang.';
      await page.click('.sbk-s.free >> nth=0'); await page.click('[data-sbk=book]'); await page.waitForSelector('dialog.sbk-dlg');
      await page.fill('dialog.sbk-dlg [name=module]', 'Module 1'); await page.click('dialog.sbk-dlg button[type=submit]'); await H.sleep(400);
      assert.strictEqual(await page.innerText('dialog.sbk-dlg [data-err]'), 'Bu vaqt band (14:00). Sahifani yangilang.');
      assert.strictEqual(await page.locator('dialog.sbk-dlg button[type=submit]').isDisabled(), false, 'xatodan keyin tugma qayta yoqilishi kerak');
      await page.click('dialog.sbk-dlg [data-x]'); S.sup.failBook = null;
      // bekor qilish: 22-dek 15:00 (oldingi)
      await page.click('.sbk-row [data-sbk=cancel] >> nth=0'); await page.waitForSelector('dialog.sbk-dlg [data-del]');
      await page.click('dialog.sbk-dlg [data-del]');
      assert.strictEqual(S.sup.calls.filter(c => c[0] === 'cancel').length, 0, 'birinchi bosishda bekor qilinmasligi kerak');
      await page.click('dialog.sbk-dlg [data-del]'); await H.sleep(400);
      assert.deepStrictEqual(S.sup.calls.find(c => c[0] === 'cancel'), ['cancel', 'old1']);
      assert.strictEqual(await page.locator('.sbk-row').count(), 0);
      // bir kunda faqat bitta
      await page.click('.sbk-day >> nth=0');
      for (let i = 0; i < 5; i++) await page.click('.sbk-s.free >> nth=0');
      assert.strictEqual(await page.locator('.sbk-s.sel').count(), 1);
      return { limit: 1 };
    } finally { await browser.close(); }
  });

  const bad = results.filter(r => !r.ok).length;
  console.log(`\n${results.length - bad}/${results.length} o'tdi`);
  process.exit(bad ? 1 : 0);
})();
