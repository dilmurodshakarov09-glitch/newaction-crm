// AI edge funksiyalari (Gemini / Anthropic yo'li) testlari — soxta Supabase va soxta Gemini bilan, internet kerak emas.
// Ishga tushirish (repo ildizidan): DENO=/path/to/deno node tests/ai/run.mjs [funksiya-nomi-qismi]
import { st, reset, server, DATA, U, today, gemOk, gemErr, claudeMsg, TASK, GROUP } from './fake.mjs';
import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const DENO = process.env.DENO || 'deno';
await new Promise((ok) => server.listen(5610, ok));
const FAKE = 'http://127.0.0.1:5610';
const base = { SUPABASE_URL: FAKE, SUPABASE_ANON_KEY: 'anon', SUPABASE_SERVICE_ROLE_KEY: 'svc', GEMINI_BASE_URL: FAKE, NO_PROXY: '127.0.0.1,localhost', no_proxy: '127.0.0.1,localhost', DENO_NO_UPDATE_CHECK: '1' };
const only = process.argv[2] || '';
let fails = 0, passes = 0;
const ok = (name, c, extra = '') => { if (c) passes++; else fails++; console.log((c ? 'PASS ' : 'FAIL ') + name, c ? '' : String(extra).slice(0, 700)); };
async function withFn(fn, env, body) {
  if (only && !fn.includes(only)) return;
  reset();
  const e = { ...process.env, ...base, ...env };
  for (const k of Object.keys(e)) if (e[k] === undefined) delete e[k];
  const p = spawn(DENO, ['run', '-A', `supabase/functions/${fn}/index.ts`], { env: e, cwd: ROOT });
  let log = ''; p.stdout.on('data', (d) => (log += d)); p.stderr.on('data', (d) => (log += d));
  for (let i = 0; i < 120 && !log.includes('Listening'); i++) await new Promise((r) => setTimeout(r, 250));
  if (!log.includes('Listening')) { ok(`${fn} starts`, false, log.slice(-1500)); p.kill(); return; }
  const call = async (tok, b) => { const r = await fetch('http://127.0.0.1:8000', { method: 'POST', headers: { authorization: 'Bearer ' + tok, 'content-type': 'application/json' }, body: JSON.stringify(b) }); return [r.status, await r.json().catch(() => null)]; };
  try { await body(call, () => log); } catch (err) { ok(`${fn} threw`, false, err.stack + '\n' + log.slice(-1500)); }
  p.kill(); await new Promise((r) => setTimeout(r, 300));
}
const S = (x) => JSON.stringify(x);
const lastGem = () => st.gemReqs.at(-1);
const gemText = (req) => S(req?.body) || '';

// ---------------- ai-staff-assistant ----------------
const staffAns = (o = {}) => ({ title: '📊 Holat', answer: 'Eng katta qarz [O1] da. [X2] bilan gaplashing. Nodira emas, [X1] darsi.', tasks: [{ title: 'Qarzni undirish', desc: '[O1] ga qo‘ng‘iroq', who: '[X2]' }], ...o });
await withFn('ai-staff-assistant', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: 'sk-old', STAFF_AI_BASE_URL: FAKE }, async (call, log) => {
  st.gem = () => gemOk(staffAns(), { model: 'gemini-3.5-flash-lite', thought: true, thoughts: 40 });
  let r = await call('dir', { question: 'Nodira qaysi guruhlarda? Umida ham. Tel 90 664 33 77', branch: 'Barcha filiallar', period: 'Joriy oy', history: [{ q: 'Svetlana Petrova qanday?', a: 'Yaxshi' }] });
  ok('staff: gemini used when GEMINI_API_KEY set', r[0] === 200 && st.gemReqs.length === 1 && st.anthReqs.length === 0, S(r) + log().slice(-800));
  let q = lastGem();
  ok('staff: default model gemini-3.5-flash-lite + key header', q?.model === 'gemini-3.5-flash-lite' && q?.key === 'g-key', S(q?.model));
  ok('staff: JSON schema requested', q?.body?.generationConfig?.responseMimeType === 'application/json' && !!q?.body?.generationConfig?.responseJsonSchema?.properties?.tasks, S(q?.body?.generationConfig));
  ok('staff: system rules sent', /NEW ACTION AI/.test(S(q?.body?.systemInstruction)), '');
  const t = gemText(q);
  ok('staff: no phones / PINs sent', !/\+998|664 33 77|90 100 20|"pin"|1357|1010/.test(t), t.slice(0, 1500));
  ok('staff: no real names sent (staff, students, question, history)', !/Nodira|Umida|Svetlana|Hoshim|Madina|Karimova|Rasulova|Petrova|Aliyev|Yusupova/.test(t), t.match(/.{40}(Nodira|Umida|Svetlana|Hoshim|Madina).{40}/)?.[0] || t.slice(0, 600));
  ok('staff: codes present for people', /\[X\d+\]/.test(t) && /\[O\d+\]/.test(t), t.slice(0, 600));
  ok('staff: history sent as model turn', q?.body?.contents?.length === 3 && q.body.contents[1].role === 'model', S(q?.body?.contents?.map((c) => c.role)));
  const a = r[1]?.answer || '';
  ok('staff: codes mapped back to real names in answer', /Hoshim Aliyev/.test(a) && /Umida Rasulova|Nodira Karimova/.test(a) && !/\[[XO]\d+\]/.test(a), a);
  ok('staff: thought parts not in answer', !/thinking…/.test(a), a);
  ok('staff: task who mapped back to staff name', r[1]?.tasks?.[0]?.who && /Rasulova|Karimova|Petrova/.test(r[1].tasks[0].who) && /Hoshim Aliyev/.test(r[1].tasks[0].desc), S(r[1]?.tasks));
  ok('staff: ai_usage logged with gemini model + tokens', st.logs.at(-1)?.kind === 'staff-assistant' && st.logs.at(-1)?.model === 'gemini-3.5-flash-lite' && st.logs.at(-1)?.tokens_in === 1200 && st.logs.at(-1)?.tokens_out === 340, S(st.logs.at(-1)));
  ok('staff: response model is gemini', /gemini/.test(r[1]?.model || ''), S(r[1]?.model));
  st.gem = () => gemOk(staffAns(), {});
  r = await call('dir', { question: 'Nodiraning va Umidaning guruhlari? Madinaning qarzi? Jasur Toshmatov davomati? Karimovaga ayting. Svetlanaxonga ham. Ali Valiyevning holati?', period: 'Joriy oy', history: [{ q: 'Kim kechikdi?', a: 'Nodira Karimovaga va Hoshim Aliyevning qarzi bor. Umida Rasulovadan so‘rang.' }] });
  { const t2 = gemText(lastGem()); ok('staff: suffixed names, other students, leads and history surnames all masked', r[0] === 200 && !/Nodira|Umida|Madina|Jasur|Toshmatov|Karimova|Svetlana|Hoshim|Aliyev|Rasulova|Valiyev/.test(t2), t2.match(/.{60}(Nodira|Umida|Madina|Jasur|Toshmatov|Karimova|Svetlana|Hoshim|Aliyev|Rasulova|Valiyev).{60}/)?.[0]);
    ok('staff: suffix kept after code', /\[X\d+\]ga ayting/.test(t2) && /\[O\d+\]ning qarzi|\[ism\]ning qarzi/.test(t2), t2.match(/Savol:.{0,300}/)?.[0]); }
  // model 404 -> next model
  st.gem = (m) => (m === 'gemini-3.5-flash-lite' ? gemErr(404, 'models/gemini-3.5-flash-lite is not found', { status: 'NOT_FOUND' }) : gemOk(staffAns(), {}));
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: 404 model -> falls back to gemini-2.5-flash-lite', r[0] === 200 && st.gemReqs.at(-1).model === 'gemini-2.5-flash-lite' && st.logs.at(-1)?.model === 'gemini-2.5-flash-lite', S(r) + S(st.gemReqs.map((x) => x.model)));
  // 429 on all models -> busy message 503, nothing logged
  st.gem = () => gemErr(429, 'Resource has been exhausted (e.g. check quota).', { status: 'RESOURCE_EXHAUSTED' });
  let n0 = st.logs.length; r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: 429 everywhere -> 503 busy', r[0] === 503 && /band/.test(r[1]?.error || '') && st.logs.length === n0, S(r));
  st.gem = () => gemErr(429, 'Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 500', { status: 'RESOURCE_EXHAUSTED', details: [{ '@type': 'type.googleapis.com/google.rpc.QuotaFailure', violations: [{ quotaId: 'GenerateRequestsPerDayPerProjectPerModel-FreeTier' }] }] });
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: daily free quota -> clear daily message', r[0] === 429 && /kunlik/i.test(r[1]?.error || '') && /Gemini/.test(r[1]?.error || ''), S(r));
  // 400 with schema -> retry without schema
  st.gem = (m, body) => (body.generationConfig?.responseJsonSchema ? gemErr(400, 'Invalid JSON payload: unknown field additionalProperties', { status: 'INVALID_ARGUMENT' }) : gemOk(staffAns(), {}));
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: 400 on schema -> retried without schema', r[0] === 200 && st.gemReqs.length >= 2 && !st.gemReqs.at(-1).body.generationConfig.responseJsonSchema && /"tasks"/.test(st.gemReqs.at(-1).body.systemInstruction.parts[0].text), S(r));
  // blocked prompt -> 422
  st.gem = () => ({ status: 200, json: { promptFeedback: { blockReason: 'SAFETY' }, usageMetadata: { promptTokenCount: 10 } } });
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: blocked -> 422 refusal message', r[0] === 422, S(r));
  // bad key -> 502 generic
  st.gem = () => gemErr(400, 'API key not valid. Please pass a valid API key.', { status: 'INVALID_ARGUMENT', details: [{ reason: 'API_KEY_INVALID' }] });
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: invalid key -> 502 with key hint', r[0] === 502 && /GEMINI_API_KEY/.test(r[1]?.error || ''), S(r));
  // garbage JSON -> format error
  st.gem = () => gemOk('not json at all', {});
  r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: non-JSON -> format error', r[0] === 502 && /formati/.test(r[1]?.error || ''), S(r));
  // manager scope still enforced
  st.gem = () => gemOk(staffAns(), {});
  r = await call('mgr', { question: 'Holat', branch: '26-mikrorayon', period: 'Joriy oy' });
  ok('staff: manager sees only own branch (26 group not sent)', r[0] === 200 && !/R 1/.test(gemText(lastGem())) && /A 101/.test(gemText(lastGem())), gemText(lastGem()).slice(0, 400));
  st.usage = 40; r = await call('dir', { question: 'Holat' }); ok('staff: daily limit kept', r[0] === 429, S(r)); st.usage = 0;
  r = await call('dir', { action: 'usage' }); ok('staff: usage action', r[0] === 200 && r[1].limit === 40, S(r));
  r = await call('teach', { question: 'salom' }); ok('staff: teacher 403', r[0] === 403, S(r));
});
await withFn('ai-staff-assistant', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: 'sk-old', AI_PROVIDER: 'anthropic', STAFF_AI_BASE_URL: FAKE }, async (call, log) => {
  st.anth = () => claudeMsg({ title: 'T', answer: 'Claude javobi', tasks: [{ title: 'x', desc: 'y', who: 'Umida Rasulova' }] });
  const r = await call('dir', { question: 'Umumiy holat', period: 'Joriy oy' });
  ok('staff: AI_PROVIDER=anthropic -> old Claude path, no Gemini', r[0] === 200 && st.anthReqs.length >= 1 && st.gemReqs.length === 0 && r[1].answer === 'Claude javobi' && r[1].tasks[0].who === 'Umida Rasulova', S(r) + log().slice(-600));
  ok('staff: anthropic path unchanged (real names as before)', /Umida Rasulova/.test(S(st.anthReqs.at(-1))), '');
});
await withFn('ai-staff-assistant', { GEMINI_API_KEY: undefined, ANTHROPIC_API_KEY: 'sk-old', STAFF_AI_BASE_URL: FAKE }, async (call) => {
  st.anth = () => claudeMsg({ title: 'T', answer: 'Claude', tasks: [] });
  const r = await call('dir', { question: 'Umumiy holat' });
  ok('staff: no Gemini key -> Anthropic (as today)', r[0] === 200 && st.gemReqs.length === 0 && st.anthReqs.length >= 1, S(r));
});
await withFn('ai-staff-assistant', { GEMINI_API_KEY: undefined, ANTHROPIC_API_KEY: undefined }, async (call) => {
  const r = await call('dir', { question: 'Umumiy holat' });
  ok('staff: no keys -> 503 tells to add GEMINI_API_KEY', r[0] === 503 && /GEMINI_API_KEY/.test(r[1]?.error || ''), S(r));
});
await withFn('ai-staff-assistant', { GEMINI_API_KEY: undefined, ANTHROPIC_API_KEY: undefined, AI_PROVIDER: 'anthropic' }, async (call) => {
  const r = await call('dir', { question: 'Umumiy holat' });
  ok('staff: AI_PROVIDER=anthropic + no key -> ANTHROPIC_API_KEY message', r[0] === 503 && /ANTHROPIC_API_KEY/.test(r[1]?.error || ''), S(r));
});
await withFn('ai-staff-assistant', { GEMINI_API_KEY: 'g-key', GEMINI_MODEL: 'gemini-9-test', STAFF_AI_GEMINI_MODEL: undefined }, async (call) => {
  st.gem = () => gemOk(staffAns(), {});
  const r = await call('dir', { question: 'Umumiy holat' });
  ok('staff: GEMINI_MODEL env used first', r[0] === 200 && st.gemReqs[0].model === 'gemini-9-test', S(st.gemReqs.map((x) => x.model)));
});

// ---------------- ai-marketing-script ----------------
const variant = (i) => ({ title: 'V' + i, hook: 'Hook', scenes: [{ shot: 's', say: 'g', onscreen: 'o' }], caption: 'cap', hashtags: ['#ielts', '# a b'], cta: 'Direct', why: 'sabab' });
await withFn('ai-marketing-script', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: undefined }, async (call, log) => {
  st.gem = () => gemOk({ variants: [variant(1), variant(2), variant(3), variant(4)] }, { model: 'gemini-3.5-flash-lite' });
  let r = await call('mkt', { count: 3, direction: 'IELTS', knowledge: 'Narx 500 000', videos: [{ title: 'Natija', leads: 10, trial: 4, active: 2 }], extra: 'kulgili' });
  ok('mkt: gemini used without Anthropic key', r[0] === 200 && r[1].variants?.length === 3 && st.gemReqs.length === 1, S(r) + log().slice(-600));
  ok('mkt: hashtags cleaned as before', S(r[1]?.variants?.[0]?.hashtags) === S(['#ielts', '#ab']), S(r[1]?.variants?.[0]?.hashtags));
  ok('mkt: schema + prompt sent', !!lastGem()?.body?.generationConfig?.responseJsonSchema?.properties?.variants && /Narx 500 000/.test(gemText(lastGem())) && /senior short-form video marketer/.test(S(lastGem()?.body?.systemInstruction)), '');
  ok('mkt: usage logged', st.logs.at(-1)?.kind === 'mkt-script' && /gemini/.test(st.logs.at(-1)?.model), S(st.logs.at(-1)));
  ok('mkt: response model gemini', /gemini/.test(r[1]?.model || ''), S(r[1]?.model));
  st.gem = () => gemOk({ variants: [] }, {});
  r = await call('mkt', { count: 1 }); ok('mkt: empty -> format error 502', r[0] === 502 && /formati/.test(r[1]?.error || ''), S(r));
  st.gem = () => gemErr(503, 'The model is overloaded. Please try again later.', { status: 'UNAVAILABLE' });
  { const n0 = st.gemReqs.length; r = await call('mkt', { count: 1 }); ok('mkt: 503 overloaded -> each model tried once, then busy 503', r[0] === 503 && /band/.test(r[1]?.error || '') && st.gemReqs.length - n0 === 2 && S(st.gemReqs.slice(n0).map((x) => x.model)) === S(['gemini-3.5-flash-lite', 'gemini-2.5-flash-lite']), S(r) + ' reqs=' + (st.gemReqs.length - n0)); }
  st.usage = 30; r = await call('mkt', { count: 1 }); ok('mkt: limit kept', r[0] === 429, S(r)); st.usage = 0;
});

// ---------------- ai-content-plan ----------------
const scen = (i) => ({ title: 'Senariy ' + i, goal: 'g', course: 'Ingliz tili', branch: '21-mikrorayon', hook: 'h', scenes: [{ shot: 's', say: 'g', onscreen: 'o' }], caption: 'c', hashtags: ['#x'], cta: 'cta', durationSec: 25, platform: 'Instagram' });
await withFn('ai-content-plan', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: 'sk-old', CONTENT_AI_BASE_URL: FAKE }, async (call, log) => {
  st.gem = () => gemOk({ insights: ['Ingliz tiliga talab'], questions: ['Yangilik bormi?', 'Chegirma?'] }, { model: 'gemini-3.5-flash-lite' });
  let r = await call('dir', { action: 'analyze' });
  ok('cplan: analyze via gemini', r[0] === 200 && r[1].insights?.length === 1 && r[1].questions?.length === 2 && st.anthReqs.length === 0, S(r) + log().slice(-600));
  ok('cplan: no PII in gemini request', !/\+998|"pin"|Hoshim|Ali Valiyev|Vali"|93 555/.test(gemText(lastGem())), gemText(lastGem()).slice(0, 800));
  ok('cplan: usage logged', st.logs.at(-1)?.kind === 'content-plan' && /gemini/.test(st.logs.at(-1)?.model), S(st.logs.at(-1)));
  st.gem = () => gemOk({ items: [scen(1), scen(2), scen(3)] }, {});
  r = await call('dir', { action: 'write', order: { posts: 0, reels: 6, reelSec: '20-30', platforms: ['Instagram'] }, batch: { kind: 'reels', from: 1, count: 3 }, news: 'Yangi guruh', qa: [] });
  ok('cplan: write via gemini, server dates kept', r[0] === 200 && r[1].items?.length === 3 && r[1].items.every((x) => x.kind === 'reels' && /^\d{4}-\d{2}-\d{2}$/.test(x.publishDate)), S(r));
  ok('cplan: write schema items', !!lastGem()?.body?.generationConfig?.responseJsonSchema?.properties?.items, '');
  st.gem = () => gemOk('{"insights":["a', { finish: 'MAX_TOKENS' });
  r = await call('dir', { action: 'analyze' }); ok('cplan: MAX_TOKENS -> own "uzun" message', r[0] === 502 && /uzun/.test(r[1]?.error || ''), S(r));
  st.gem = () => ({ status: 200, json: { candidates: [{ finishReason: 'SAFETY', content: { parts: [] } }] } });
  r = await call('dir', { action: 'analyze' }); ok('cplan: SAFETY -> 422', r[0] === 422, S(r));
  st.gem = () => gemErr(500, 'Internal error', { status: 'INTERNAL' });
  r = await call('dir', { action: 'analyze' }); ok('cplan: 500 -> 502 AI vaqtincha', r[0] === 502 && /vaqtincha/.test(r[1]?.error || ''), S(r));
  r = await call('mgr', { action: 'analyze' }); ok('cplan: manager 403', r[0] === 403, S(r));
});
await withFn('ai-content-plan', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: 'sk-old', AI_PROVIDER: 'anthropic', CONTENT_AI_BASE_URL: FAKE }, async (call) => {
  st.anth = () => claudeMsg({ insights: ['c'], questions: ['q'] });
  const r = await call('dir', { action: 'analyze' });
  ok('cplan: AI_PROVIDER=anthropic -> Claude', r[0] === 200 && st.gemReqs.length === 0 && st.anthReqs.length >= 1, S(r));
});

// ---------------- ai-writing-check ----------------
const wr = { score: 7.3, criteria: [2, 2, 1.5, 2], feedback: 'Yaxshi', strengths: ['a'], improvements: ['b'], corrected_sentences: [{ from: 'x', to: 'y' }] };
const longText = 'My family is big. I have two brothers and one sister. We live in Tashkent. My father is a doctor and my mother is a teacher.';
await withFn('ai-writing-check', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: undefined, STUDENT_AI_PROVIDER: 'gemini' }, async (call, log) => {
  st.gem = () => gemOk(wr, { model: 'gemini-3.5-flash-lite' });
  let r = await call('stu', { kind: 'writing', text: longText, level: 'Elementary', title: 'Family', topic: 'Write about your family', minWords: 20 });
  ok('wcheck: writing via gemini without Anthropic key', r[0] === 200 && r[1].score === 7.5 && r[1].engine === 'gemini' && r[1].audio !== true && st.gemReqs.length === 1, S(r) + log().slice(-600));
  ok('wcheck: response json mime + system prompt', lastGem()?.body?.generationConfig?.responseMimeType === 'application/json' && /WRITING task/.test(S(lastGem()?.body?.systemInstruction)) && /student_text/.test(gemText(lastGem())), '');
  ok('wcheck: usage logged (kind writing, gemini model)', st.logs.at(-1)?.kind === 'writing' && /gemini/.test(st.logs.at(-1)?.model), S(st.logs.at(-1)));
  st.gem = () => gemOk({ items: [{ i: 1, ok: true, note: 'To‘g‘ri' }, { i: 2, ok: 'yes', note: 'x' }] }, {});
  r = await call('stu', { kind: 'exercises', items: [{ i: 1, instr: 'Fill', q: 'I ___ a student', key: ['am'], ans: "'m" }, { i: 2, instr: 'Fill', q: 'x', key: ['y'], ans: 'z' }] });
  ok('wcheck: exercises via gemini', r[0] === 200 && r[1].items?.[0]?.ok === true && r[1].items?.[1]?.ok === false && r[1].engine === 'gemini', S(r));
  st.gem = () => gemOk({ score: 6, criteria: [2, 1, 1, 1], feedback: 'ok', strengths: [], improvements: [], better_answers: [] }, {});
  r = await call('stu', { kind: 'speaking', qs: ['Tell me about you'], answers: [{ t: 'I am a student from Tashkent and I like football', dur: 20 }] });
  ok('wcheck: speaking (text only) via gemini', r[0] === 200 && r[1].score === 6 && r[1].engine === 'gemini' && !r[1].audio, S(r));
  const audio = 'data:audio/webm;base64,' + 'A'.repeat(400);
  st.gem = () => gemOk({ heard: ['hello'], score: 8, criteria: [2, 2, 1.5, 1.5, 1], feedback: 'ok', strengths: [], improvements: [], better_answers: [] }, {});
  r = await call('stu', { kind: 'speaking', qs: ['Q1'], answers: [{ t: 'hello there my friend', dur: 10, audio }] });
  ok('wcheck: speaking audio -> gemini with inline_data (as before)', r[0] === 200 && r[1].audio === true && r[1].heard?.[0] === 'hello' && /inline_data/.test(gemText(lastGem())), S(r));
  st.gem = (m) => (m === 'gemini-3.5-flash-lite' ? gemErr(404, 'not found', { status: 'NOT_FOUND' }) : gemOk(wr, {}));
  r = await call('stu', { kind: 'writing', text: longText });
  ok('wcheck: model fallback works', r[0] === 200 && st.gemReqs.at(-1).model === 'gemini-2.5-flash-lite', S(r));
  ok('wcheck: temperature only for gemini-2.x (Gemini 3 keeps default 1.0)', st.gemReqs.at(-2).body.generationConfig.temperature === undefined && st.gemReqs.at(-1).body.generationConfig.temperature === 0.2, S(st.gemReqs.slice(-2).map((x) => [x.model, x.body.generationConfig.temperature])));
  st.gem = () => gemErr(429, 'exhausted', { status: 'RESOURCE_EXHAUSTED' });
  r = await call('stu', { kind: 'writing', text: longText });
  ok('wcheck: 429 -> 503 busy (no Claude fallback needed)', r[0] === 503 && /band/.test(r[1]?.error || ''), S(r));
  r = await call('stu', { kind: 'writing', text: 'short' }); ok('wcheck: short text 400 kept', r[0] === 400, S(r));
  st.usage = 30; r = await call('stu', { kind: 'writing', text: longText }); ok('wcheck: limit kept', r[0] === 429, S(r)); st.usage = 0;
});
await withFn('ai-writing-check', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: 'sk-old', STUDENT_AI_PROVIDER: undefined }, async (call) => {
  st.gem = () => gemOk(wr, {});
  const r = await call('stu', { kind: 'writing', text: longText });
  ok('wcheck: students NOT on Gemini by default (no STUDENT_AI_PROVIDER) -> old path', st.gemReqs.length === 0 && r[0] === 502, S(r));
  const audio = 'data:audio/webm;base64,' + 'A'.repeat(400);
  st.gem = () => gemOk({ heard: ['hi'], score: 7, criteria: [2, 2, 1, 1, 1], feedback: 'ok', strengths: [], improvements: [], better_answers: [] }, {});
  const r2 = await call('stu', { kind: 'speaking', qs: ['Q1'], answers: [{ t: 'hello there my friend', dur: 10, audio }] });
  ok('wcheck: audio speaking keeps its old Gemini path when the key exists', r2[0] === 200 && r2[1].audio === true && st.gemReqs.length === 1, S(r2));
});
await withFn('ai-writing-check', { GEMINI_API_KEY: 'g-key', ANTHROPIC_API_KEY: undefined, STUDENT_AI_PROVIDER: undefined }, async (call) => {
  const r = await call('stu', { kind: 'writing', text: longText });
  ok('wcheck: default + no Anthropic key -> old 503 message', r[0] === 503 && /ANTHROPIC_API_KEY/.test(r[1]?.error || '') && st.gemReqs.length === 0, S(r));
});
await withFn('ai-writing-check', { GEMINI_API_KEY: undefined, ANTHROPIC_API_KEY: undefined, STUDENT_AI_PROVIDER: 'gemini' }, async (call) => {
  const r = await call('stu', { kind: 'writing', text: longText });
  ok('wcheck: opted in but no Gemini key -> 503 GEMINI_API_KEY hint', r[0] === 503 && /GEMINI_API_KEY/.test(r[1]?.error || ''), S(r));
});

// ---------------- ai-evaluate ----------------
await withFn('ai-evaluate', { GEMINI_API_KEY: 'g-key', OPENAI_API_KEY: undefined, STUDENT_AI_PROVIDER: 'gemini' }, async (call, log) => {
  st.gem = () => gemOk({ score: 14, feedback: 'Good', strengths: ['a'], improvements: ['b'] }, { model: 'gemini-3.5-flash-lite' });
  const r = await call('stu', { taskId: TASK.id, groupId: GROUP, submission: { text: 'My family' } });
  ok('eval: gemini path saves attempt with clamped score', r[0] === 200 && st.attempts.at(-1)?.score === 10 && st.attempts.at(-1)?.feedback?.feedback === 'Good' && st.gemReqs.length === 1, S(r) + log().slice(-600));
  ok('eval: json output requested', lastGem()?.body?.generationConfig?.responseMimeType === 'application/json', '');
});
await withFn('ai-evaluate', { GEMINI_API_KEY: 'g-key', OPENAI_API_KEY: undefined, STUDENT_AI_PROVIDER: undefined }, async (call) => {
  const r = await call('stu', { taskId: TASK.id, groupId: GROUP, submission: { text: 'x' } });
  ok('eval: not on Gemini by default -> old OPENAI message', r[0] === 503 && /OPENAI_API_KEY/.test(r[1]?.error || '') && st.gemReqs.length === 0, S(r));
});
await withFn('ai-evaluate', { GEMINI_API_KEY: undefined, OPENAI_API_KEY: undefined }, async (call) => {
  const r = await call('stu', { taskId: TASK.id, groupId: GROUP, submission: { text: 'x' } });
  ok('eval: no keys -> 503', r[0] === 503, S(r));
});

console.log(`\n${passes} passed, ${fails} failed`);
server.close(); process.exit(fails ? 1 : 0);
