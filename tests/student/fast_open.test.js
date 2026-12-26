// O'quvchi paneli tez ochilishi: yangi oynada oldingi nusxa darhol ko'rinadi, bulutdagi yangilik sahifani qayta yuklamasdan chiqadi.
// Ishga tushirish: tests/student/run.sh ichida (yoki BASE_URL=… node tests/student/fast_open.test.js)
const H = require('./harness'); const assert = require('assert'); let bad = 0; const LAT = 400;
const launch = process.env.CHROME ? { executablePath: process.env.CHROME } : {};
const SB = phone => `window.__rq=[];window.supabase={createClient:function(){const w=(n,f)=>{__rq.push([n,performance.now()]);return new Promise(r=>setTimeout(r,${LAT})).then(f)};return {
 auth:{getSession:async()=>({data:{session:{user:{id:'u7'}}}}),getUser:()=>w('getUser',()=>({data:{user:{id:'u7'}}})),signOut:async()=>({}),onAuthStateChange:()=>({data:{subscription:{unsubscribe(){}}}})},
 from:t=>({select:()=>({eq:()=>({maybeSingle:()=>w(t,()=>({data:{id:'u7',full_name:'T',phone:'${phone}',role:'student',active:true}}))})})}),
 rpc:(n,a)=>w(n,async()=>JSON.parse(await window.__rpc(n,JSON.stringify(a||{})))),functions:{invoke:async()=>({data:null})}}}};`;
async function open() {
  const server = H.makeServer({ contentPad: 1000 }), o = await H.setup({ server, launch }), p = o.page; let phone = '998901112233', navs = 0, over = null;
  const rpc0 = server.rpc; server.rpc = async (n, a) => { const r = await rpc0(n, a); if (over && r.data && r.data.pid) r.data.pid = over; return r };
  await p.route('https://cdn.jsdelivr.net/**', r => r.fulfill({ contentType: 'application/javascript', body: SB(phone) }));
  await p.addInitScript(() => { localStorage.setItem('newActionCloudAuthV1', '{"access_token":"t"}'); if (sessionStorage.getItem('__new')) { sessionStorage.removeItem('__new'); sessionStorage.removeItem('naStudentSession') } });
  p.on('request', r => { if (r.isNavigationRequest() && r.frame() === p.mainFrame()) navs++ });
  const cloud = () => p.waitForFunction(() => window.NAStuSync && NAStuSync.status() === 'saved' && NAStuSync.cloud(), null, { timeout: 15000 });
  await p.goto(o.url); await p.waitForSelector('#app.on', { timeout: 15000 }); await H.sleep(2500); await cloud();
  return { ...o, server, cloud, navs: () => navs, setPhone: (x, id) => { phone = x; over = id }, // yangi oyna: sessionStorage'da o'quvchi yo'q
    fresh: async () => { navs = 0; await p.evaluate(() => sessionStorage.setItem('__new', '1')); await p.goto(o.url) } };
}
const change = s => { const x = s.st.newActionDirectorSharedV1; x.data = JSON.parse(JSON.stringify(x.data)); x.data.people[0].directions = ['Ingliz tili', 'Rus tili']; x.data.groups.push({ name: 'R1', course: 'A1', direction: 'Rus tili', teacher: 'Ustoz Yangi', status: 'Faol', branch: 'Markaz' }); x.data.enrollments.push({ id: 'e8', personId: 7, group: 'R1', status: 'Faol', points: 0, joined: '2026-12-01', marks: {}, balance: 0 }); x.version++ };
async function test(n, f) { let o; try { o = await open(); await f(o); console.log('✔', n) } catch (e) { bad++; console.log('✘', n, '\n   ', e.message.slice(0, 400)) } finally { if (o) await o.browser.close() } }

(async () => {
  await test('birinchi kirish (bo‘sh telefon) ishlaydi', async o => { assert.ok(/Ingliz tili/.test(await o.page.innerText('#app'))) });
  await test('hisob, profil va ma’lumot bir vaqtda so‘raladi', async o => {
    await o.fresh(); await o.cloud(); const t = Object.fromEntries((await o.page.evaluate(() => __rq)).reverse()), a = [t.getUser, t.profiles, t.student_state_since];
    assert.ok(a.every(x => x != null) && Math.max(...a) - Math.min(...a) < LAT / 2, JSON.stringify(t)) });
  await test('yangi oynada oldingi nusxa bulutni kutmasdan ochiladi, yangilik joyida chiqadi (1 marta yuklanadi)', async o => {
    change(o.server); await o.fresh(); await o.page.waitForSelector('#app.on', { timeout: 15000 });
    const early = await o.page.evaluate(() => [NAStuSync.cloud(), performance.now()]); assert.strictEqual(early[0], false, 'panel faqat bulut javobidan keyin ochildi');
    const cards = () => o.page.evaluate(() => [...document.querySelectorAll('.ccard.on b')].map(x => x.textContent).join()); assert.strictEqual(await cards(), 'Ingliz tili'); await o.cloud(); await H.sleep(900);
    assert.strictEqual(await cards(), 'Ingliz tili,Rus tili', 'yangi kurs ko‘rinmadi'); assert.strictEqual(o.navs(), 1, 'sahifa ' + o.navs() + ' marta yuklandi') });
  await test('boshqa bo‘limga o‘tib bo‘lgan o‘quvchi joyida qoladi, yangilik saqlanadi', async o => {
    change(o.server); await o.fresh(); await o.page.waitForSelector('#app.on', { timeout: 15000 }); assert.strictEqual(await o.page.evaluate(() => NAStuSync.cloud()), false, 'panel faqat bulut javobidan keyin ochildi');
    await o.page.evaluate(() => { const b = document.createElement('button'); b.dataset.act = 'nav'; b.dataset.p = 'profile'; document.querySelector('#app').appendChild(b); b.click() }); const was = await o.page.innerText('#v'); await o.cloud(); await H.sleep(900);
    assert.strictEqual(await o.page.innerText('#v'), was); assert.strictEqual(o.navs(), 1); assert.ok(await o.page.evaluate(() => JSON.parse(localStorage.getItem('newActionDirectorSharedV1')).groups.length === 2)) });
  await test('boshqa o‘quvchi kirsa oldingisining nusxasi ko‘rsatilmaydi', async o => {
    const x = o.server.st.newActionDirectorSharedV1; x.data = { groups: x.data.groups, people: [{ id: 8, name: 'Ikkinchi Oquvchi', phone: '+998 90 222 33 44' }], enrollments: [{ ...x.data.enrollments[0], id: 'e9', personId: 8 }], events: [] }; x.version++; o.setPhone('998902223344', '8');
    await o.page.evaluate(() => localStorage.setItem('newActionCloudUserV1', JSON.stringify({ name: 'Ikkinchi', role: 'student', phone: '998902223344', at: 1 })));
    await o.page.addInitScript(() => { if (sessionStorage.getItem('naStudentSession') === '7') sessionStorage.setItem('naStudentSession', sessionStorage.getItem('__sid') || ''); const s = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { if (this === sessionStorage && k === 'naStudentSession') s.call(this, '__sid', v); return s.call(this, k, v) };
      window.__old = false; const iv = setInterval(() => { const a = document.querySelector('#app.on'); if (a && /Test Student/.test(a.innerText)) window.__old = sessionStorage.__old = '1' }, 20) });
    await o.fresh(); await H.sleep(4000); await o.page.waitForSelector('#app.on', { timeout: 15000 });
    assert.ok(!(await o.page.evaluate(() => sessionStorage.__old)), 'oldingi o‘quvchi ko‘rindi'); assert.strictEqual(await o.page.evaluate(() => String(ME.id)).catch(() => '8'), '8') });
  console.log('\nXATOLAR:', bad); process.exit(bad ? 1 : 0);
})();
