// Soxta Supabase REST + soxta Gemini + soxta Anthropic (port 5610)
import http from 'node:http';
export const st = { usage: 0, logs: [], gemReqs: [], anthReqs: [], gem: null, anth: null, attempts: [], stateAuth: [] };
const now = new Date(Date.now() + 5 * 3600e3).toISOString().slice(0, 10);
export const today = now;
export const U = {
  dir: { id: 'u-dir', role: 'super_admin', full_name: 'Dilmurod' },
  mgr: { id: 'u-mgr', role: 'manager', branch_id: 'b21', full_name: 'Gulnur' },
  mkt: { id: 'u-mkt', role: 'marketing', full_name: 'Aziza' },
  stu: { id: 'u-stu', role: 'student', full_name: 'Hoshim' },
  teach: { id: 'u-t', role: 'teacher', full_name: 'Nodira' },
};
export const DATA = {
  newActionDirectorSharedV1: { groups: [
      { name: 'A 101', branch: '21-mikrorayon', teacher: 'Nodira Karimova', direction: 'Ingliz tili', capacity: 12, days: 'Du-Chor-Ju', time: '14:00' },
      { name: 'R 1', branch: '26-mikrorayon', teacher: 'Svetlana Petrova', direction: 'Rus tili', capacity: 10 }],
    people: [{ id: 1, name: 'Hoshim Aliyev', phone: '+998901234567', pin: '1234' }, { id: 2, name: 'Madina Yusupova', phone: '+998907778899', pin: '4321' }, { id: 3, name: 'Jasur Toshmatov', phone: '+998905551212' }, { id: 4, name: 'Nodira Rahimova' }],
    enrollments: [{ group: 'A 101', personId: 1, status: 'Faol', balance: -350000 }, { group: 'A 101', personId: 2, status: 'Faol', balance: -120000 }, { group: 'R 1', personId: 2, status: 'Sinov' }] },
  newActionStaffRegistryV1: { list: [
      { id: 'T-1', name: 'Nodira Karimova', role: 'O‘qituvchi', branch: '21-mikrorayon', phone: '+998 90 100 20 30', pin: '1010', status: 'Faol' },
      { id: 'A-1', name: 'Umida Rasulova', role: 'Administrator', branch: '21-mikrorayon', phone: '+998 90 664 33 77', pin: '1357', status: 'Faol' },
      { id: 'T-2', name: 'Svetlana Petrova', role: 'O‘qituvchi', branch: '26-mikrorayon', phone: '+998 90 100 20 39', pin: '1100', status: 'Faol' }] },
  newActionTasksV2: { tasks: [{ title: 'Umida, 90 664 33 77 raqamli lidga qo‘ng‘iroq qiling', assignees: [{ id: 'A-1', name: 'Umida Rasulova', role: 'Administrator', branch: '21-mikrorayon' }], deadline: '2020-01-01T10:00', by: { name: 'Gulnur' } }] },
  newActionFinanceMockV1: { payments: [{ branch: '21-mikrorayon', amount: 500000, method: 'Naqd', date: now }], expenses: [], debts: [] },
  newActionDirectorLeadsDemoV1: { leads: [{ id: 1, name: 'Ali Valiyev', phone: '+998935551111', branch: '21-mikrorayon', created: now, status: 'Lidda', source: 'Instagram', course: 'Ingliz tili' }], deleted: [{ id: 2, name: 'Vali', phone: '+998935552222', branch: '21-mikrorayon', created: now, status: 'O‘chirildi', reason: 'Qimmat, tel 93 555 22 22', deletedAt: now }] },
  newActionAttendanceV2: { records: {}, schedules: {} },
  newActionVideoLibV1: { list: [{ id: 'v1', title: 'IELTS 7.5 natija', platform: 'Instagram', date: now }] },
  newActionContentPlanV1: { weeks: [], items: [] },
  newActionDirectorSettingsDemoV1: { holidays: [] },
};
export const TASK = { id: '11111111-1111-1111-1111-111111111111', module_id: 'm1', section: 'Writing', title: 'My family', instructions: 'Write 80 words', content: {}, grading_rubric: 'r', max_points: 10, max_attempts: 3 };
export const GROUP = '22222222-2222-2222-2222-222222222222';
export const gemOk = (obj, o = {}) => ({ status: 200, json: { candidates: [{ content: { role: 'model', parts: [...(o.thought ? [{ text: 'thinking…', thought: true }] : []), { text: typeof obj === 'string' ? obj : JSON.stringify(obj) }] }, finishReason: o.finish || 'STOP' }], usageMetadata: { promptTokenCount: 1200, candidatesTokenCount: 300, thoughtsTokenCount: o.thoughts ?? 0, totalTokenCount: 1500 }, modelVersion: o.model } });
export const gemErr = (status, message, extra = {}) => ({ status, json: { error: { code: status, message, status: extra.status || 'ERROR', details: extra.details || [] } } });
export const claudeMsg = (obj) => ({ id: 'm', type: 'message', role: 'assistant', model: 'claude-opus-5-5', content: [{ type: 'text', text: JSON.stringify(obj) }], stop_reason: 'end_turn', usage: { input_tokens: 3000, output_tokens: 900 } });
export function reset() { Object.assign(st, { usage: 0, logs: [], gemReqs: [], anthReqs: [], gem: null, anth: null, attempts: [], stateAuth: [] }); }
export const server = http.createServer((q, r) => {
  let b = ''; q.on('data', (c) => (b += c)); q.on('end', () => {
    const u = decodeURIComponent(q.url);
    const J = (o, s = 200, h = {}) => { r.writeHead(s, { 'content-type': 'application/json', ...h }); r.end(JSON.stringify(o)); };
    const tok = (q.headers.authorization || '').replace('Bearer ', '');
    const gm = u.match(/^\/v1beta\/models\/([^:]+):generateContent/);
    if (gm) { const body = JSON.parse(b); st.gemReqs.push({ model: gm[1], key: q.headers['x-goog-api-key'], body }); const out = st.gem ? st.gem(gm[1], body, st.gemReqs.length) : { status: 500, json: { error: { message: 'no gem handler' } } }; return J(out.json, out.status); }
    if (u.startsWith('/v1/messages')) { const body = JSON.parse(b); st.anthReqs.push(body); const out = st.anth ? st.anth(body) : null; return out ? J(out) : J({ type: 'error', error: { type: 'api_error', message: 'no anth' } }, 500); }
    if (u.startsWith('/auth/v1/user')) return U[tok] ? J({ id: U[tok].id }) : J({}, 401);
    if (u.startsWith('/rest/v1/profiles')) {
      const id = (u.match(/id=eq\.([^&]+)/) || [])[1]; const p = Object.values(U).find((x) => x.id === id);
      return J(p ? [{ ...p, active: true }] : []);
    }
    if (u.startsWith('/rest/v1/branches')) return J([{ name: '21-mikrorayon' }]);
    if (u.startsWith('/rest/v1/app_state')) {
      st.stateAuth.push(tok);
      const keys = (u.match(/key=in\.\(([^)]*)\)/) || [])[1]?.split(',') || Object.keys(DATA);
      return J(keys.filter((k) => DATA[k]).map((k) => ({ key: k, data: structuredClone(DATA[k]) })));
    }
    if (u.startsWith('/rest/v1/ai_usage') && q.method === 'GET') return J([], 200, { 'content-range': '0-0/' + st.usage });
    if (u.startsWith('/rest/v1/ai_usage') && q.method === 'POST') { st.logs.push(JSON.parse(b)); return J({}, 201); }
    if (u.startsWith('/rest/v1/group_memberships')) return J([{ id: 'gm1' }]);
    if (u.startsWith('/rest/v1/tasks')) return J([TASK]);
    if (u.startsWith('/rest/v1/group_module_access')) return J([{ group_id: GROUP }]);
    if (u.startsWith('/rest/v1/learning_modules')) return J([{ level: 'Pre-Intermediate', module_number: 3, title: 'M3' }]);
    if (u.startsWith('/rest/v1/task_attempts') && q.method === 'GET') return J(st.attempts);
    if (u.startsWith('/rest/v1/task_attempts') && q.method === 'POST') { const row = JSON.parse(b); st.attempts.push(row); return J([{ id: 'att1', ...row }], 201); }
    J({ err: u }, 404);
  });
});
