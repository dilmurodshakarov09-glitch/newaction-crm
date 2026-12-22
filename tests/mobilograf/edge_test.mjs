// content-plan edge funksiyasi (mobilograf paneli serveri) testi — soxta Supabase bilan, internet kerak emas.
// Ishga tushirish (repo ildizidan): DENO=/path/to/deno node tests/mobilograf/edge_test.mjs
// Tekshiradi: ruxsatlar, o'z senariylari ro'yxati (+ topshirilgan vaqt), holat o'tishlari,
// oylik: tasdiqlangan oylik / mukofot / jarima / avans / qoldi (newActionPayAdjustV1 bilan), boshqalar ma'lumoti chiqmasligi.
import http from 'node:http';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const DENO = process.env.DENO || 'deno';
const PORT = 5620, FN_PORT = 8000;

const tz = (d) => new Date(d.getTime() + 5 * 3600e3).toISOString().slice(0, 10);
const today = tz(new Date());
const addD = (s, n) => { const d = new Date(s + 'T00:00:00Z'); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const dow = (s) => (new Date(s + 'T00:00:00Z').getUTCDay() + 6) % 7;
const thisMon = addD(today, -dow(today)), nextMon = addD(thisMon, 7), oldMon = addD(thisMon, -21);
const M = today.slice(0, 7);
const st = { puts: [], conflictOnce: false, hide: false, libFail: false };
const U = {
  mob: { id: 'u-mob', role: 'marketing', position: 'Mobilograf', phone: '+998911112233', full_name: 'Shahlo Karimova' },
  mkt2: { id: 'u-mkt2', role: 'marketing', position: 'Brandface', phone: '+998911119999', full_name: 'Brand Face' },
  dir: { id: 'u-dir', role: 'super_admin', position: null, phone: '+998901234567', full_name: 'Dilmurod' },
  mgr: { id: 'u-mgr', role: 'manager', position: null, phone: '+998905554433', full_name: 'Gulnur' },
  teach: { id: 'u-t', role: 'teacher', position: null, phone: '+998901002030', full_name: 'Nodira' },
};
const it = (id, o) => ({ id, weekId: 'w1', kind: 'reels', n: 1, title: 'T ' + id, hook: 'h', scenes: [{ shot: 's', say: 'g', onscreen: 'o' }], caption: 'cap ' + id, hashtags: ['#a'], cta: 'c', durationSec: 25, who: 'MK-01', dueDate: addD(today, 1), publishDate: addD(nextMon, 1), platform: 'Instagram', status: 'Yuborildi', drive: '', returnNote: '', log: [], ...o });
const DATA = {
  newActionContentPlanV1: { version: 5, data: { v: 1, weeks: [{ id: 'w1', weekStart: nextMon, status: 'Tasdiqlandi' }], items: [
    it('i1'), it('i2', { status: 'Qoralama' }), it('i3', { who: 'MK-03' }), it('i4', { status: 'Qabul qilindi', publishDate: today, submittedAt: '2026-12-22T20:30:00.000Z' }),
    it('i5', { status: 'Qabul qilindi', submittedAt: '2026-12-21T05:00:00.000Z' }), it('i6', { status: 'Tekshiruvda', drive: 'https://drive.google.com/x', submittedAt: '2026-12-23T07:00:00.000Z' }),
    it('i7', { status: 'Joylandi', publishDate: addD(oldMon, 2) }), it('i8', { status: 'Qaytarildi', returnNote: 'Ovoz past', submittedAt: '2026-12-20T09:00:00.000Z' }),
    // 3 hafta oldingi joylanmagan videolar: yangi hafta kelsa ham ko'rinib turadi (faqat «Joylandi» lar chiqadi)
    it('ib', { status: 'Yuborildi', dueDate: addD(oldMon, -2), publishDate: addD(oldMon, 3) }), it('ia', { status: 'Qabul qilindi', dueDate: addD(oldMon, -4), publishDate: addD(oldMon, 1), videoId: 'vX' })] } },
  // video kutubxona: eski qoida bilan qabul qilinganda qo'shilgan yozuv (ia) + qo'lda qo'shilgan video
  newActionVideoLibV1: { version: 4, data: { list: [{ id: 'vX', title: 'T ia', date: addD(oldMon, 1), platform: 'Instagram', contentItemId: 'ia' }, { id: 'vM', title: 'Qo‘lda', date: '2026-01-01' }] } },
  newActionStaffRegistryV1: { version: 3, data: { list: [
    { id: 'MK-01', name: 'Shahlo Karimova', role: 'Marketing xodimi', position: 'Mobilograf', branch: 'Markaz', phone: '+998 91 111 22 33', status: 'Faol', pin: '1122' },
    { id: 'MK-03', name: 'Brand Face', role: 'Marketing xodimi', position: 'Brandface', branch: 'Markaz', phone: '+998 91 111 99 99', status: 'Faol', pin: '7' },
    { id: 'T-1', name: 'Nodira', role: 'O‘qituvchi', branch: '26-mikrorayon', status: 'Faol' }] } },
  newActionPayrollDemoV1: { version: 9, data: { staff: { Mobilograf: { fixed: 4000000 } }, salaryVisibility: {}, approvals: [
    { branch: '26-mikrorayon', month: M, rows: [{ name: 'Mobilograf', role: 'Marketing', accrued: 2400000, reward: 100000 }, { name: 'Nodira', accrued: 5000000, reward: 777000 }] },
    { branch: '21-mikrorayon', month: M, rows: [{ name: 'Mobilograf', role: 'Marketing', accrued: 1600000 }] },
    { branch: '26-mikrorayon', month: '2026-10', rows: [{ name: 'Mobilograf', accrued: 2400000 }] }] } },
  newActionFinanceMockV1: { version: 11, data: { expenses: [
    { payrollWorker: 'Mobilograf', payrollMonth: M, payrollKind: 'advance', amount: 500000, branch: '26-mikrorayon', date: M + '-05', staff: 'Direktor', category: 'Avans' },
    { payrollWorker: 'Shahlo Karimova', payrollWorkerId: 'MK-01', payrollMonth: M, payrollKind: 'advance', amount: 300000, branch: '21-mikrorayon', date: M + '-08', staff: 'Filial menejeri', category: 'Avans' },
    { payrollWorker: 'Nodira', payrollMonth: M, payrollKind: 'advance', amount: 999000, branch: '26-mikrorayon', date: M + '-03' },
    { payrollWorkerId: 'MK-01', payrollWorker: 'Shahlo Karimova', payrollMonth: '2026-10', payrollKind: 'salary', amount: 2400000, branch: '26-mikrorayon', date: '2026-11-02', category: 'Ish haqi' }] } },
  newActionPayAdjustV1: { version: 2, data: [
    { id: 'a1', worker: 'Mobilograf', role: 'Marketing', branch: '26-mikrorayon', month: M, kind: 'bonus', amount: 200000, reason: 'Reels 100k ko‘rildi', by: 'Direktor', date: M + '-10', at: M + '-10T10:00:00Z' },
    { id: 'a2', worker: 'Mobilograf', role: 'Marketing', branch: '21-mikrorayon', month: M, kind: 'fine', amount: 50000, reason: 'Kechikish', by: 'Filial menejeri', date: M + '-11', at: M + '-11T10:00:00Z' },
    { id: 'a3', worker: 'Shahlo Karimova', role: 'Marketing', branch: '26-mikrorayon', month: M, kind: 'bonus', amount: 30000, reason: 'Yaxshi kadr', by: 'Direktor', date: M + '-12', at: M + '-12T10:00:00Z' },
    { id: 'a4', worker: 'Nodira', role: 'O‘qituvchi', branch: '26-mikrorayon', month: M, kind: 'bonus', amount: 444000, reason: 'Boshqa xodim sababi', by: 'Direktor', date: M + '-12' },
    { id: 'a5', worker: 'Mobilograf', role: 'Marketing', branch: '26-mikrorayon', month: '2026-01', kind: 'bonus', amount: 100000, reason: 'Yanvar mukofoti', by: 'Direktor', date: '2026-01-15' }] },
};
const server = http.createServer((q, r) => { let b = ''; q.on('data', (c) => (b += c)); q.on('end', () => {
  const u = decodeURIComponent(q.url); const J = (o, s = 200) => { r.writeHead(s, { 'content-type': 'application/json' }); r.end(JSON.stringify(o)); };
  const tok = (q.headers.authorization || '').replace('Bearer ', '');
  if (u.startsWith('/auth/v1/user')) return U[tok] ? J({ id: U[tok].id }) : J({}, 401);
  if (u.startsWith('/rest/v1/profiles')) { if (tok !== 'svc') return J([], 401); const id = u.match(/id=eq\.([^&]+)/)[1]; const p = Object.values(U).find((x) => x.id === id); return J(p ? [{ ...p, active: true }] : []); }
  if (u.startsWith('/rest/v1/app_state')) { if (tok !== 'svc') return J({ message: 'svc only' }, 403);
    DATA.newActionPayrollDemoV1.data.salaryVisibility = st.hide ? { 'Markaz|Shahlo Karimova': false } : {};
    const keys = (u.match(/key=in\.\(([^)]*)\)/) || [])[1]?.split(',') || Object.keys(DATA);
    return J(keys.filter((k) => DATA[k]).map((k) => ({ key: k, data: structuredClone(DATA[k].data), version: DATA[k].version }))); }
  if (u.startsWith('/rest/v1/rpc/state_put')) { const p = JSON.parse(b); st.puts.push({ tok, key: p.p_key, ver: p.p_version }); const cur = DATA[p.p_key];
    if (!U[tok]) return J({ message: 'jwt' }, 401);
    if (st.libFail && p.p_key === 'newActionVideoLibV1') return J({ message: 'boom' }, 500);
    if (st.conflictOnce) { st.conflictOnce = false; cur.data.items.push(it('i9', { title: 'Direktor qo‘shdi' })); cur.version++; }
    if (p.p_version !== cur.version) return J({ code: '40001', message: 'conflict' }, 409);
    cur.data = p.p_data; cur.version++; return J(cur.version); }
  J({ err: u }, 404); }); });
await new Promise((ok) => server.listen(PORT, ok));

let fails = 0, passes = 0;
const ok = (name, c, extra = '') => { if (c) passes++; else fails++; console.log((c ? 'PASS ' : 'FAIL ') + name, c ? '' : String(extra).slice(0, 800)); };
const S = (x) => JSON.stringify(x);
const env = { ...process.env, SUPABASE_URL: `http://127.0.0.1:${PORT}`, SUPABASE_ANON_KEY: 'anon', SUPABASE_SERVICE_ROLE_KEY: 'svc', NO_PROXY: '127.0.0.1,localhost', no_proxy: '127.0.0.1,localhost', DENO_NO_UPDATE_CHECK: '1' };
const p = spawn(DENO, ['run', '-A', 'supabase/functions/content-plan/index.ts'], { env, cwd: ROOT });
let log = ''; p.stdout.on('data', (d) => (log += d)); p.stderr.on('data', (d) => (log += d));
for (let i = 0; i < 120 && !log.includes('Listening'); i++) await new Promise((r) => setTimeout(r, 250));
const call = async (tok, body) => { const r = await fetch(`http://127.0.0.1:${FN_PORT}`, { method: 'POST', headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: JSON.stringify(body) }); return [r.status, await r.json().catch(() => null)]; };
const item = (id) => DATA.newActionContentPlanV1.data.items.find((x) => x.id === id);
try {
  ok('function starts', log.includes('Listening'), log.slice(-1500));
  let r;
  for (const t of ['dir', 'teach', 'mkt2', 'mgr']) { r = await call(t, { action: 'list' }); ok('403 ' + t, r[0] === 403, S(r)); }
  r = await call('nobody', { action: 'list' }); ok('401 no auth', r[0] === 401, S(r));
  r = await call('mob', { action: 'list' });
  const ids = (r[1]?.items || []).map((x) => x.id).sort();
  ok('list: own non-draft current items + old unposted (old posted hidden)', r[0] === 200 && S(ids) === S(['i1', 'i4', 'i5', 'i6', 'i8', 'ia', 'ib']), S([r[0], ids]));
  ok('list: today and me', r[1]?.today === today && r[1]?.me?.id === 'MK-01', S(r[1]?.me));
  const i6 = (r[1]?.items || []).find((x) => x.id === 'i6');
  ok('list: submittedAt returned for submitted video', i6?.submittedAt === '2026-12-23T07:00:00.000Z', S(i6));
  ok('list: Drive folder link (NEW ACTION videolar) for mobilograf', r[1]?.folder === 'https://drive.google.com/drive/folders/1u94fv99j6yVR7RQ2CRPjeIYQB2CyDXCX', S(r[1]?.folder));
  ok('list: no other person / pin data', !S(r[1]).includes('MK-03') && !S(r[1]).includes('pin') && !S(r[1]).includes('1122'), '');
  r = await call('mob', { action: 'start', id: 'i1' }); ok('start Yuborildi → Suratga olinmoqda', r[0] === 200 && item('i1').status === 'Suratga olinmoqda', S(r));
  st.conflictOnce = true;
  r = await call('mob', { action: 'submit', id: 'i1', drive: 'https://drive.google.com/file/d/abc/view' });
  ok('submit → Tekshiruvda (after version conflict retry), submittedAt set', r[0] === 200 && item('i1').status === 'Tekshiruvda' && /^\d{4}-\d{2}-\d{2}T/.test(item('i1').submittedAt || '') && !!item('i9'), S(r));
  ok('submit: response item has submittedAt', /^\d{4}-\d{2}-\d{2}T/.test(r[1]?.item?.submittedAt || ''), S(r[1]?.item));
  r = await call('mob', { action: 'submit', id: 'i5', drive: 'https://evil.com/x' }); ok('submit bad url 400', r[0] === 400, S(r));
  const lib = () => DATA.newActionVideoLibV1.data.list;
  const vbefore = DATA.newActionVideoLibV1.version;
  r = await call('mob', { action: 'posted', id: 'i4' }); ok('posted today ok', r[0] === 200 && item('i4').status === 'Joylandi', S(r));
  // video kutubxonaga faqat joylanganda tushadi: sana = haqiqiy joylangan kun (Dilmurod, 2026-12-20)
  const v4 = lib().find((v) => v.contentItemId === 'i4');
  ok('posted: video added to library with real post date', !!v4 && v4.date === today && v4.title === 'T i4' && v4.platform === 'Instagram' && /^v/.test(v4.id || ''), S(lib()));
  ok('posted: plan item linked to library video (videoId, postedBy)', !!v4 && item('i4').videoId === v4.id && item('i4').postedBy === 'Shahlo Karimova', S(item('i4')));
  ok('posted: library written with mobilograf JWT and version lock', st.puts.some((x) => x.key === 'newActionVideoLibV1' && x.tok === 'mob' && x.ver === vbefore) && DATA.newActionVideoLibV1.version === vbefore + 1, S(st.puts.slice(-2)));
  r = await call('mob', { action: 'posted', id: 'ia' });
  const vx = lib().filter((v) => v.contentItemId === 'ia');
  ok('posted old-rule video: existing library entry date updated, no duplicate', r[0] === 200 && vx.length === 1 && vx[0].id === 'vX' && vx[0].date === today && lib().length === 3 && lib().some((v) => v.id === 'vM'), S(lib()));
  st.libFail = true; item('i5').publishDate = today;
  r = await call('mob', { action: 'posted', id: 'i5' }); st.libFail = false;
  ok('posted: library write failure does not block posting (director panel adds it later)', r[0] === 200 && item('i5').status === 'Joylandi' && !lib().some((v) => v.contentItemId === 'i5'), S([r, lib().length]));
  // ---- oylik
  r = await call('mob', { action: 'salary', month: M }); const s = r[1] || {};
  ok('salary: approved month = sum of branch shares', r[0] === 200 && s.approved === 4000000 && s.state === 'tasdiqlangan' && s.hidden === false, S(r));
  ok('salary: reward = approved row reward + adjustments (Mobilograf + own name)', s.reward === 330000, S(s));
  ok('salary: penalty from adjustments', s.penalty === 50000, S(s));
  ok('salary: advances merged (old name + id), others excluded', s.advanceTotal === 800000 && (s.advances || []).length === 2, S(s.advances));
  ok('salary: remaining = approved + reward − penalty − advance − paid', s.remaining === 4000000 + 330000 - 50000 - 800000 && s.paid === 0, S(s));
  ok('salary: adjustments listed with reasons (own only)', (s.adjustments || []).length === 3 && s.adjustments.some((a) => a.reason === 'Kechikish' && a.kind === 'fine') && !S(s).includes('Boshqa xodim') && !S(s).includes('444000') && !S(s).includes('777000'), S(s.adjustments));
  ok('salary: compat accrued kept (approved + reward − penalty)', s.accrued === 4000000 + 330000 - 50000, S(s));
  r = await call('mob', { action: 'salary', month: '2026-01' }); const o = r[1] || {};
  ok('salary open month: not approved, FIX estimate + adjustments', o.state === 'ochiq' && o.approved === null && o.fixed === 4000000 && o.reward === 100000 && o.penalty === 0 && o.remaining === 4100000, S(o));
  r = await call('mob', { action: 'salary', month: '2026-10' }); ok('salary closed month', r[1]?.state === 'yopilgan' && r[1]?.paid === 2400000 && r[1]?.remaining === 0 && r[1]?.approved === 2400000, S(r));
  r = await call('mob', { action: 'salary', month: 'bad' }); ok('salary bad month 400', r[0] === 400, S(r));
  st.hide = true; r = await call('mob', { action: 'salary', month: M }); ok('salary hidden', r[1]?.hidden === true && r[1]?.remaining === undefined && r[1]?.reward === undefined, S(r)); st.hide = false;
} catch (e) { ok('threw', false, e.stack + '\n' + log.slice(-1500)); }
p.kill(); server.close();
console.log(`\n${passes} PASS, ${fails} FAIL`);
process.exit(fails ? 1 : 0);
