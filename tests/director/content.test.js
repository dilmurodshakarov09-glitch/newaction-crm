// director.html "O‘quv kontenti": Writing 1 / Writing 2 bo‘limlarini saqlash.
// Prototip rejimi (Supabase yo‘q) va soxta Supabase (bulut) bilan; haqiqiy serverga hech narsa yozilmaydi.
const H = require('./harness');
const assert = require('assert');
const only = process.argv[2];
const results = [];
async function test(name, fn) {
  if (only && !name.includes(only)) return;
  const t0 = Date.now();
  try { const info = await fn(); results.push({ name, ok: true }); console.log('✔', name, info ? JSON.stringify(info) : '', ((Date.now() - t0) / 1000).toFixed(1) + 's'); }
  catch (e) { results.push({ name, ok: false }); console.log('✘', name, '\n   ', e.message); }
}
const freshTs = v => { assert.match(String(v), /^\d{4}-\d\d-\d\dT\d\d:\d\d$/, 'updatedAt formati: ' + v); assert.ok(Math.abs(Date.parse(v + 'Z') - Date.now()) < 3 * 60000, 'updatedAt yangilanmadi: ' + v) };
const QI = { '0': 'data:image/png;base64,iVBORw0KGgo=' };
const K_PI2W1 = 'Pre-Intermediate|2|Writing 1';

(async () => {
  // ---------- prototip rejimi: bitta sahifa, ketma-ket tekshiruvlar ----------
  const P = await H.setup({ cloud: false });
  try {
    await H.open(P.page, P.url); await H.openContent(P.page);
    const page = P.page;

    await test('[prototip] Pre-Intermediate M2 Writing 1: mavzu maydoni chiqadi va saqlanadi', async () => {
      await H.pick(page, 'Pre-Intermediate', 2, 'Writing 1');
      const before = await H.item(page, K_PI2W1);
      assert.ok(before && before.topic, 'standart dars yuklanmagan');
      assert.ok(await page.$('#ct-a'), '#ct-a (mavzu) maydoni yo‘q');
      assert.strictEqual(await page.inputValue('#ct-a'), before.topic, 'mavzu maydoni joriy mavzu bilan to‘ldirilmagan');
      for (const s of ['#ct-min', '#ct-rb', '#ct-r']) assert.ok(await page.$(s), s + ' yo‘q');
      // eski yozuvda qi (savol rasmi) bor deb olamiz — saqlashda yo‘qolmasligi kerak
      await page.evaluate(([k, qi]) => { const d = JSON.parse(localStorage.getItem('newActionContentV1')); d.items[k].qi = qi; localStorage.setItem('newActionContentV1', JSON.stringify(d)) }, [K_PI2W1, QI]);
      const topic = 'Write an email to your old friend (TEST).';
      await page.fill('#ct-a', topic); await page.fill('#ct-min', '90'); await page.selectOption('#ct-rb', 'about-friend');
      await page.fill('#ct-r', 'Birinchi qoida\n\n  Ikkinchi qoida  ');
      await page.click('#ct-save');
      assert.match(await H.msg(page), /Saqlandi/, 'saqlanmadi: ' + await H.msg(page));
      const it = await H.item(page, K_PI2W1);
      assert.strictEqual(it.topic, topic); assert.strictEqual(it.min, 90); assert.strictEqual(it.rubric, 'about-friend');
      assert.deepStrictEqual(it.rules, ['Birinchi qoida', 'Ikkinchi qoida']);
      assert.strictEqual(it.title, before.title, 'title yo‘qoldi'); assert.deepStrictEqual(it.qi, QI, 'qi yo‘qoldi');
      assert.strictEqual(it.time, before.time); assert.strictEqual(it.by, 'Direktor'); freshTs(it.updatedAt);
      // qayta chizilganda yangi qiymatlar ko‘rinadi
      await H.pick(page, 'Pre-Intermediate', 2, 'Reading 1'); await H.pick(page, 'Pre-Intermediate', 2, 'Writing 1');
      assert.strictEqual(await page.inputValue('#ct-a'), topic); assert.strictEqual(await page.inputValue('#ct-min'), '90');
      assert.strictEqual(await page.inputValue('#ct-rb'), 'about-friend');
      return { updatedAt: it.updatedAt };
    });

    await test('[prototip] bo‘sh mavzu: "Mavzuni kiriting." va yozuv o‘zgarmaydi', async () => {
      await H.pick(page, 'Pre-Intermediate', 2, 'Writing 1');
      const before = await H.item(page, K_PI2W1);
      await page.fill('#ct-a', '   '); await page.click('#ct-save');
      assert.strictEqual((await H.msg(page)).trim(), 'Mavzuni kiriting.');
      assert.deepStrictEqual(await H.item(page, K_PI2W1), before);
    });

    await test('[prototip] Writing 2: img, form, para, note, title saqlanib qoladi', async () => {
      const out = {};
      for (const [lv, m, key] of [['Pre-Intermediate', 4, 'Pre-Intermediate|4|Writing 2'], ['Beginner', 3, 'Beginner|3|Writing 2']]) {
        await H.pick(page, lv, m, 'Writing 2');
        const before = await H.item(page, key);
        assert.ok(before, key + ' standart darsi yo‘q');
        assert.strictEqual(await page.inputValue('#ct-a'), before.topic);
        await page.click('#ct-save');
        assert.match(await H.msg(page), /Saqlandi/, key + ': ' + await H.msg(page));
        const it = await H.item(page, key);
        const keep = ['topic', 'title', 'img', 'form', 'para', 'note', 'min', 'time'].filter(f => before[f] != null);
        keep.forEach(f => assert.deepStrictEqual(it[f], before[f], key + ': ' + f + ' o‘zgardi/yo‘qoldi'));
        freshTs(it.updatedAt); out[key] = keep;
      }
      return out;
    });

    await test('[prototip] Intermediate Writing 2 (Part 2 yorlig‘i) va oddiy Writing ham saqlanadi', async () => {
      await H.pick(page, 'Intermediate', 1, 'Writing 2');
      const lab = await page.evaluate(() => document.querySelector('#ct-a').previousElementSibling.textContent);
      assert.match(lab, /Mavzu va topshiriq matni.*Part 2/, 'yorliq: ' + lab);
      await page.fill('#ct-a', 'Intermediate W2 test topic'); await page.click('#ct-save');
      assert.match(await H.msg(page), /Saqlandi/);
      assert.strictEqual((await H.item(page, 'Intermediate|1|Writing 2')).topic, 'Intermediate W2 test topic');
      await H.pick(page, 'Beginner', 1, 'Writing');
      const before = await H.item(page, 'Beginner|1|Writing');
      await page.click('#ct-save');
      assert.match(await H.msg(page), /Saqlandi/);
      const it = await H.item(page, 'Beginner|1|Writing');
      assert.strictEqual(it.topic, before.topic); assert.strictEqual(it.rubric, before.rubric); freshTs(it.updatedAt);
      return { rubric: it.rubric };
    });
    const bad = P.logs.filter(l => /PAGEERROR/.test(l));
    if (bad.length) console.log('   sahifa xatolari:', bad.slice(0, 5).join(' | '));
  } finally { await P.browser.close() }

  // ---------- bulut rejimi: soxta Supabase, saqlangan dars state_put bilan serverga yetadi ----------
  await test('[bulut] Pre-Intermediate Writing 1 tahriri serverga yetadi (qi, img, _t bilan)', async () => {
    const custom = { time: 25, min: 70, title: 'Server title', topic: 'Server topic', rules: ['Server rule'], rubric: '', img: 'img/test.png', qi: QI, updatedAt: '2026-12-01T10:00', by: 'Direktor', _t: 1000 };
    const server = H.makeServer({
      newActionContentV1: { data: { items: { [K_PI2W1]: custom }, seeded: {}, deleted: {} }, version: 5 },
      newActionStaffRegistryV1: { data: H.REG, version: 3 }, newActionDemoOffV1: { data: 1, version: 1 },
    });
    const C = await H.setup({ server, cloud: true });
    try {
      const page = C.page;
      await H.open(page, C.url);
      await H.openContent(page);
      await H.pick(page, 'Pre-Intermediate', 2, 'Writing 1');
      assert.strictEqual(await page.inputValue('#ct-a'), 'Server topic', 'serverdagi dars ko‘rinmadi');
      await page.fill('#ct-a', 'Cloud edited topic'); await page.fill('#ct-r', 'Cloud rule');
      await page.click('#ct-save');
      assert.match(await H.msg(page), /Saqlandi/, await H.msg(page));
      let put = null;
      for (let i = 0; i < 40 && !put; i++) { await H.sleep(500); const p = server.lastPut('newActionContentV1'); if (p && p.v.items[K_PI2W1] && p.v.items[K_PI2W1].topic === 'Cloud edited topic') put = p }
      assert.ok(put, 'tahrir serverga yuborilmadi (state_put yo‘q)');
      const it = server.st.newActionContentV1.data.items[K_PI2W1];
      assert.strictEqual(it.topic, 'Cloud edited topic'); assert.deepStrictEqual(it.rules, ['Cloud rule']);
      assert.strictEqual(it.title, 'Server title'); assert.strictEqual(it.img, 'img/test.png'); assert.deepStrictEqual(it.qi, QI);
      assert.strictEqual(it.time, 25); assert.strictEqual(it.min, 70); freshTs(it.updatedAt);
      assert.ok(it._t > 1000, '_t yangilanmadi');
      return { serverVersion: server.st.newActionContentV1.version, puts: server.puts.filter(p => p.k === 'newActionContentV1').length };
    } finally { await C.browser.close() }
  });

  await test('[himoya] haqiqiy Supabase\'ga so\'rov ketmadi', async () => { assert.deepStrictEqual(H.S_BLOCKED, []) });
  const fail = results.filter(r => !r.ok).length;
  console.log(`\n${results.length - fail}/${results.length} o‘tdi`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error(e); process.exit(1) });
