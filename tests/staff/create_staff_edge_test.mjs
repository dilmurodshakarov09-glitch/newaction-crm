// create-staff edge funksiyasi testi — soxta Supabase bilan, internet va haqiqiy baza kerak emas.
// Ishga tushirish (repo ildizidan): DENO=/path/to/deno node tests/staff/create_staff_edge_test.mjs
// Tekshiradi: marketing xodimi hisobini direktor va faqat 21-mikrorayon menejeri (bazadagi mk_staff_can qoidasi) boshqaradi;
// filiali «Markaz» (branch_id = null) bo'lib qoladi, qo'shish/o'chirish/rol almashtirish yo'q; qolgan rollar avvalgidek.
import http from 'node:http';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const DENO = process.env.DENO || 'deno', PORT = 5630, FN_PORT = 8000;
const B21 = 'b21', B26 = 'b26';
const P = (id, role, branch_id, phone, o = {}) => ({ id, role, branch_id, phone, active: true, full_name: id, position: null, directions: [], ...o });
let U, PW, PINS, REG, calls, st;
function reset() {
  U = [P('dir', 'super_admin', null, '+998900000001'), P('m21', 'manager', B21, '+998900000021'), P('m26', 'manager', B26, '+998900000026'), P('ba26', 'branch_admin', B26, '+998900000027'),
    P('adm21', 'admin', B21, '+998900000022'), P('mob', 'marketing', null, '+998900000009', { position: 'Mobilograf' }), P('t21', 'teacher', B21, '+998900000041'), P('t26', 'teacher', B26, '+998900000042'),
    P('exmk', 'marketing', null, '+998900000077', { active: false })];
  PW = {}; PINS = []; calls = []; st = { canStatus: 200, lateAfter: 0, n: 0 };
  // reestr: faol marketing xodimlari (telefon -> lavozim)
  REG = { '+998900000009': 'Mobilograf', '+998900000031': 'Brandface', '+998900000041': 'Brandface', '+998900000077': 'Grafik dizayner' };
}
const by = (id) => U.find((x) => x.id === id);
const server = http.createServer((q, r) => { let b = ''; q.on('data', (c) => (b += c)); q.on('end', () => {
  const u = decodeURIComponent(q.url), J = (o, s = 200) => { r.writeHead(s, { 'content-type': 'application/json' }); r.end(JSON.stringify(o)); };
  const tok = (q.headers.authorization || '').replace('Bearer ', ''), body = b ? JSON.parse(b) : null, svc = tok === 'svc'; let m;
  calls.push({ u, tok, body, method: q.method });
  if (u.startsWith('/auth/v1/user')) return by(tok) ? J({ id: tok }) : J({}, 401);
  if (u.startsWith('/rest/v1/rpc/mk_staff_can')) { // bazadagi qoida: faqat 21-mikrorayon menejeri, o'z JWT'i bilan
    if (st.canStatus !== 200) return J({ message: 'x' }, st.canStatus);
    const w = by(tok); if (!w || w.role !== 'manager' || w.branch_id !== B21) return J(null);
    st.n++; const pos = st.n > st.lateAfter ? REG[body.p_phone] : undefined; return J({ found: !!pos, position: pos || null }); }
  if (!svc) return J({ message: 'svc only' }, 403);
  if (u.startsWith('/rest/v1/rpc/staff_pin_put')) { PINS.push(body); return J(null); }
  if (u.startsWith('/rest/v1/branches')) { const n = (u.match(/name=ilike\.([^&]+)/) || [])[1]; return J(n === '21-mikrorayon' ? [{ id: B21 }] : n === '26-mikrorayon' ? [{ id: B26 }] : []); }
  if ((m = u.match(/^\/auth\/v1\/admin\/users\/(.+)$/))) { if (q.method === 'DELETE') { U = U.filter((x) => x.id !== m[1]); return J({}); } PW[m[1]] = body.password; return J({}); }
  if (u.startsWith('/auth/v1/admin/users')) { const id = 'new' + (U.length + 1); U.push(P(id, 'student', null, null)); PW[id] = body.password; return J({ id }); }
  if (u.startsWith('/rest/v1/students')) return J([{}]);
  if (u.startsWith('/rest/v1/profiles')) {
    const id = (u.match(/[?&]id=eq\.([^&]+)/) || [])[1], ph = (u.match(/[?&]phone=eq\.([^&]+)/) || [])[1];
    const f = U.filter((x) => (id ? x.id === id : x.phone === ph)); if (q.method === 'PATCH') f.forEach((x) => Object.assign(x, body)); return J(f); }
  J({ err: u }, 404); }); });
await new Promise((ok) => server.listen(PORT, ok));
let fails = 0, passes = 0;
const ok = (name, c, extra = '') => { if (c) passes++; else fails++; console.log((c ? 'PASS ' : 'FAIL ') + name, c ? '' : String(typeof extra === 'string' ? extra : JSON.stringify(extra)).slice(0, 800)); };
const env = { ...process.env, SUPABASE_URL: `http://127.0.0.1:${PORT}`, SUPABASE_ANON_KEY: 'anon', SUPABASE_SERVICE_ROLE_KEY: 'svc', NO_PROXY: '127.0.0.1,localhost', no_proxy: '127.0.0.1,localhost', DENO_NO_UPDATE_CHECK: '1' };
const p = spawn(DENO, ['run', '-A', process.env.FN_FILE || 'supabase/functions/create-staff/index.ts'], { env, cwd: ROOT });
let log = ''; p.stdout.on('data', (d) => (log += d)); p.stderr.on('data', (d) => (log += d));
for (let i = 0; i < 120 && !log.includes('Listening'); i++) await new Promise((r) => setTimeout(r, 250));
const call = async (tok, body) => { const r = await fetch(`http://127.0.0.1:${FN_PORT}`, { method: 'POST', headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: JSON.stringify(body) }); return [r.status, await r.json().catch(() => null)]; };
const mk = (o) => ({ phone: '+998 90 000 00 09', fullName: 'Test Mobilograf', password: null, role: 'marketing', branchName: null, position: 'Mobilograf', directions: [], active: true, ...o });
const same = (f) => { const a = JSON.stringify([U, PW, PINS]); return f().then((r) => [r, JSON.stringify([U, PW, PINS]) === a]); };
try {
  ok('funksiya ishga tushdi', log.includes('Listening'), log.slice(-1500)); let r, s;
  reset(); r = await call('m21', mk({ password: '123456' }));
  ok('21 menejer: mavjud marketing xodimiga parol qo‘yadi', r[0] === 200 && PW.mob === '123456' && PINS.length === 1, [r, PW]);
  ok('21 menejer: filial «Markaz» (branch_id null), rol marketing bo‘lib qoladi', by('mob').branch_id === null && by('mob').role === 'marketing' && by('mob').active === true, by('mob'));
  r = await call('m21', mk({ fullName: 'Yangi Ism' })); ok('21 menejer: ismini tahrirlaydi (parolsiz)', r[0] === 200 && by('mob').full_name === 'Yangi Ism' && PW.mob === '123456', [r, by('mob')]);
  reset(); r = await call('m21', mk({ phone: '+998900000031', fullName: 'Test Yuz', position: 'Boshqa narsa', password: '222222', branchName: '21-mikrorayon' }));
  let n = U.find((x) => x.phone === '+998900000031');
  ok('21 menejer: reestrda bor, hisobi yo‘q xodimga hisob ochiladi; lavozim reestrdan, filial Markaz', r[0] === 200 && n && n.role === 'marketing' && n.branch_id === null && n.position === 'Brandface' && PW[n.id] === '222222', [r, n]);
  reset(); [r, s] = await same(() => call('m21', mk({ phone: '+998900000099', fullName: 'Reestrda Yo‘q', password: '333333' })));
  ok('21 menejer: reestrda yo‘q odamga marketing hisobi ochilmaydi (409 — navbatda qoladi)', r[0] === 409 && s, r);
  reset(); st.lateAfter = 2; r = await call('m21', mk({ phone: '+998900000031', fullName: 'Test Yuz', password: '222222' }));
  ok('21 menejer: telefon hozirgina o‘zgargan bo‘lsa (reestr 1–3 s kech) kutib, bajaradi', r[0] === 200 && !!U.find((x) => x.phone === '+998900000031'), r);
  reset(); st.canStatus = 500; [r, s] = await same(() => call('m21', mk({ password: '123456' }))); ok('baza vaqtincha javob bermasa 503 (qayta uriniladi), hech narsa o‘zgarmaydi', r[0] === 503 && s, r);
  reset(); st.canStatus = 404; [r, s] = await same(() => call('m21', mk({ password: '123456' }))); ok('bazada qoida yo‘q bo‘lsa (rollback) — 403', r[0] === 403 && s, r);
  reset(); [r, s] = await same(() => call('m21', mk({ active: false }))); ok('21 menejer: marketing xodimini o‘chira olmaydi', r[0] === 403 && s, r);
  [r, s] = await same(() => call('m21', mk({ phone: '+998900000041', fullName: 'Test Ustoz', password: '444444' }))); ok('21 menejer: o‘qituvchi hisobini marketingga aylantira olmaydi', r[0] === 403 && s, r);
  [r, s] = await same(() => call('m21', mk({ role: 'teacher', position: '', password: '444444', branchName: '21-mikrorayon' }))); ok('21 menejer: marketing hisobini o‘z filiali o‘qituvchisiga aylantira olmaydi', r[0] === 403 && s, r);
  reset(); r = await call('m21', mk({ phone: '+998900000077', fullName: 'Qaytgan', password: '777777' })); ok('21 menejer: reestrda yana faol bo‘lgan xodimning eski hisobi ochiladi', r[0] === 200 && by('exmk').active === true && by('exmk').branch_id === null && by('exmk').position === 'Grafik dizayner', [r, by('exmk')]);
  for (const t of ['m26', 'ba26', 'adm21', 't21', 'mob']) { reset(); [r, s] = await same(() => call(t, mk({ password: '555555' }))); ok(`${t}: marketing xodimiga parol qo‘ya olmaydi`, r[0] === 403 && s, r);
    [r, s] = await same(() => call(t, mk({ phone: '+998900000031', password: '555555' }))); ok(`${t}: marketing hisobi ocha olmaydi`, r[0] === 403 && s, r); }
  reset(); r = await call('dir', mk({ password: '123456' })); ok('direktor: avvalgidek (parol)', r[0] === 200 && PW.mob === '123456' && by('mob').branch_id === null, r);
  ok('direktor uchun qo‘shimcha so‘rov yo‘q', !calls.some((c) => c.u.includes('mk_staff_can')));
  r = await call('dir', mk({ active: false })); ok('direktor: marketing xodimini o‘chiradi', r[0] === 200 && by('mob').active === false, r);
  r = await call('dir', mk({ phone: '+998900000055', fullName: 'Yangi Marketolog', password: '123456' })); ok('direktor: yangi marketing hisobi', r[0] === 200 && U.some((x) => x.phone === '+998900000055' && x.role === 'marketing' && x.branch_id === null), r);
  reset(); r = await call('m21', { phone: '+998900000041', fullName: 'Test Ustoz', password: '666666', role: 'teacher', branchName: '21-mikrorayon', position: '', directions: ['Ingliz tili'], active: true });
  ok('21 menejer: o‘z o‘qituvchisi avvalgidek', r[0] === 200 && PW.t21 === '666666' && by('t21').branch_id === B21, r);
  [r, s] = await same(() => call('m21', { phone: '+998900000042', fullName: 'Boshqa Ustoz', password: '666666', role: 'teacher', active: true })); ok('21 menejer: boshqa filial o‘qituvchisi — 403', r[0] === 403 && s, r);
  r = await call('m26', { phone: '+998900000061', fullName: 'Yangi Ustoz', password: '666666', role: 'teacher', active: true }); ok('26 menejer: yangi o‘qituvchi avvalgidek, o‘z filialida', r[0] === 200 && U.find((x) => x.phone === '+998900000061')?.branch_id === B26, r);
  [r, s] = await same(() => call('nobody', mk({}))); ok('kirmagan — 401', r[0] === 401 && s, r);
} catch (e) { ok('istisno: ' + e.stack, false); } finally { p.kill(); server.close(); }
console.log(`\nNATIJA: ${passes} o'tdi, ${fails} xato`); process.exit(fails ? 1 : 0);
