import "jsr:@supabase/functions-js/edge-runtime.d.ts";

// Mobilograf paneli uchun server: faqat o'z senariylari (haftalik kontent reja) va o'z oyligi.
// Mobilograf brauzeri app_state'ni o'qimaydi. Server o'qishni service key bilan qiladi,
// yozishni esa foydalanuvchining o'z JWT'i bilan state_put orqali (versiya qulfi bilan).
const cors = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, apikey, content-type, x-client-info",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
  "Content-Type": "application/json",
};
const json = (body: unknown, status = 200) => new Response(JSON.stringify(body), { status, headers: cors });

const PLAN = "newActionContentPlanV1";
const REG = "newActionStaffRegistryV1";
const PAY = "newActionPayrollDemoV1";
const FIN = "newActionFinanceMockV1";
const ADJ = "newActionPayAdjustV1"; // mukofot/jarima yozuvlari (direktor/menejer Moliya → Ish haqi)
const LIB = "newActionVideoLibV1"; // video kutubxona (operator lid formasidagi «Qaysi video?»)
const POSITION = "Mobilograf";
// Videolar yuklanadigan Drive papkasi («NEW ACTION videolar», Dilmurod Drive'i). Sahifa kodida emas,
// faqat kirgan mobilografga shu server orqali beriladi.
export const DRIVE_FOLDER = "https://drive.google.com/drive/folders/1u94fv99j6yVR7RQ2CRPjeIYQB2CyDXCX";
const arr = (v: unknown): any[] => (Array.isArray(v) ? v : []);
const num = (v: unknown) => (Number.isFinite(Number(v)) ? Number(v) : 0);
const d9 = (s: unknown) => String(s ?? "").replace(/\D/g, "").slice(-9);
const nm = (s: unknown) => String(s ?? "").trim().toLowerCase();

export const tashkentToday = () => new Date(Date.now() + 5 * 3600 * 1000).toISOString().slice(0, 10);
const addDays = (s: string, n: number) => { const d = new Date(s + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
export const mondayOf = (s: string) => addDays(s, -((new Date(s + "T00:00:00Z").getUTCDay() + 6) % 7));

export function isDriveUrl(u: unknown): boolean {
  try {
    const x = new URL(String(u ?? "").trim());
    return x.protocol === "https:" && (x.hostname === "drive.google.com" || x.hostname === "docs.google.com");
  } catch { return false; }
}

// Ruxsat etilgan holat o'tishlari (mobilograf tomoni)
const MOVES: Record<string, { from: string[]; to: string; text: string }> = {
  start: { from: ["Yuborildi", "Qaytarildi"], to: "Suratga olinmoqda", text: "Suratga olish boshlandi" },
  submit: { from: ["Suratga olinmoqda", "Qaytarildi"], to: "Tekshiruvda", text: "Video yuborildi (Drive)" },
  posted: { from: ["Qabul qilindi"], to: "Joylandi", text: "Ijtimoiy tarmoqqa joylandi" },
};

// Mobilografga ko'rinadigan senariylar: o'ziniki, qoralama emas; o'tgan haftadan beri yoki hali joylanmagan
// (eski haftaning suratga olinmagan / joylanmagan videolari yangi hafta kelsa ham yo'qolmaydi)
export function visibleItems(plan: any, meId: string, today: string) {
  const from = addDays(mondayOf(today), -7);
  return arr(plan?.items).filter((x) => x && x.who === meId && x.status && x.status !== "Qoralama" && (x.status !== "Joylandi" || String(x.publishDate || "") >= from))
    .map((x) => ({
      id: x.id, kind: x.kind, n: x.n, title: x.title, goal: x.goal, course: x.course, branch: x.branch,
      hook: x.hook, scenes: arr(x.scenes), caption: x.caption, hashtags: arr(x.hashtags), cta: x.cta, durationSec: x.durationSec,
      dueDate: x.dueDate, publishDate: x.publishDate, platform: x.platform, status: x.status, drive: x.drive || "", returnNote: x.returnNote || "",
      submittedAt: x.submittedAt || "", postedAt: x.postedAt || "",
    }))
    .sort((a, b) => String(a.dueDate).localeCompare(String(b.dueDate)) || String(a.publishDate).localeCompare(String(b.publishDate)));
}

// Video kutubxonaga faqat joylangan video tushadi (Dilmurod, 2026-12-20): sana = haqiqiy joylangan kun.
// Eski qoida bilan (qabul qilinganda) qo'shilgan yozuv bo'lsa — dublikat emas, sanasi yangilanadi.
export const vidId = () => "v" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
export function libUpsert(lib: any, item: any, date: string, at: string) {
  const data = lib && typeof lib === "object" && Array.isArray(lib.list) ? lib : { ...(lib && typeof lib === "object" ? lib : {}), list: [] };
  const v = data.list.find((x: any) => x && (x.contentItemId === item.id || (item.videoId && x.id === item.videoId)));
  if (v) { v.date = date; if (!v.contentItemId) v.contentItemId = item.id; return { data, id: String(v.id) }; }
  const e = {
    id: String(item.videoId || vidId()), title: String(item.title || "").slice(0, 120), date, platform: item.platform || "Instagram", drive: item.drive || "",
    notes: [item.hook, item.caption].filter(Boolean).join("\n\n").slice(0, 3000), topic: item.course || "", contentItemId: item.id, createdAt: at,
  };
  data.list.push(e);
  return { data, id: e.id };
}

// Oylik: lavozim nomi ('Mobilograf') ostidagi eski yozuvlar va odam ismi/ID'si ostidagi yangi yozuvlar birlashtiriladi.
// Boshqa xodimlar (o'qituvchi) panelidagidek: Tasdiqlangan oylik, Mukofot, Jarima, Avans, (Oylik sifatida berilgan), Qoldi.
// Tasdiqlangan oy qatoridagi mukofot/jarima + newActionPayAdjustV1 yozuvlari (direktor paneli ham ularni qator ustiga qo'shadi).
export function salaryFor(payroll: any, finance: any, adjust: any, person: { id: string; name: string }, month: string) {
  const names = new Set([nm(person.name), nm(POSITION)]);
  const vis = payroll?.salaryVisibility && typeof payroll.salaryVisibility === "object" ? payroll.salaryVisibility : {};
  const hidden = Object.entries(vis).some(([k, v]) => v === false && names.has(nm(k.split("|").slice(1).join("|"))));
  if (hidden) return { month, hidden: true };
  const staff = payroll?.staff || {};
  const fixed = num(staff[person.name]?.fixed ?? staff[POSITION]?.fixed) || null;
  const rows = arr(payroll?.approvals).filter((a) => a?.month === month)
    .flatMap((a) => arr(a.rows).filter((r) => names.has(nm(r?.name))).map((r) => ({ branch: a.branch, approved: num(r.accrued ?? r.approved), reward: num(r.reward), penalty: num(r.penalty) })));
  const approved = rows.length ? rows.reduce((s, r) => s + r.approved, 0) : null;
  const adjustments = arr(adjust).filter((a) => a && a.month === month && names.has(nm(a.worker)) && (a.kind === "bonus" || a.kind === "fine"))
    .map((a) => ({ kind: a.kind, amount: num(a.amount), reason: String(a.reason ?? "").slice(0, 300), date: String(a.date || String(a.at || "").slice(0, 10)), by: String(a.by ?? "") }))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const reward = rows.reduce((s, r) => s + r.reward, 0) + adjustments.filter((a) => a.kind === "bonus").reduce((s, a) => s + a.amount, 0);
  const penalty = rows.reduce((s, r) => s + r.penalty, 0) + adjustments.filter((a) => a.kind === "fine").reduce((s, a) => s + a.amount, 0);
  const inMonth = arr(finance?.expenses).filter((x) => x && x.payrollMonth === month);
  // id bor yozuv faqat o'sha odamniki; id'siz (eski) yozuv ism yoki lavozim nomi bo'yicha
  const mine = inMonth.filter((x) => x.payrollWorkerId ? x.payrollWorkerId === person.id : names.has(nm(x.payrollWorker)));
  // Bu oyda lavozim bo'yicha faqat boshqa odamning yozuvlari bo'lsa — bu oldingi xodim davri, ko'rsatilmaydi
  const others = inMonth.filter((x) => x.payrollWorkerId && x.payrollWorkerId !== person.id && (nm(x.payrollKey) === nm(POSITION) || nm(x.workerRole) === nm(POSITION)));
  if (others.length && !mine.some((x) => x.payrollWorkerId === person.id)) return { month, hidden: false, other: true };
  const advances = mine.filter((x) => x.payrollKind !== "salary").map((x) => ({ date: x.date || String(x.createdAt || "").slice(0, 10), amount: num(x.amount), branch: x.branch || "", by: x.staff || "" }))
    .sort((a, b) => String(a.date).localeCompare(String(b.date)));
  const paid = mine.filter((x) => x.payrollKind === "salary").reduce((s, x) => s + num(x.amount), 0);
  const advSum = advances.reduce((s, x) => s + x.amount, 0);
  const state = mine.some((x) => x.payrollKind === "salary") ? "yopilgan" : rows.length ? "tasdiqlangan" : "ochiq";
  const base = approved ?? fixed ?? 0;
  return {
    month, hidden: false, fixed, approved, reward, penalty, adjustments, advances, advanceTotal: advSum, paid,
    remaining: Math.max(0, base + reward - penalty - advSum - paid), state, branches: rows,
    accrued: approved == null ? null : approved + reward - penalty, // eski panel nusxasi uchun
  };
}

Deno.serve(async (req: Request) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: cors });
  if (req.method !== "POST") return json({ error: "POST so‘rovi kerak." }, 405);
  const auth = req.headers.get("Authorization");
  const url = Deno.env.get("SUPABASE_URL");
  const publicKey = Deno.env.get("SUPABASE_ANON_KEY") ?? Deno.env.get("SUPABASE_PUBLISHABLE_KEY");
  const serviceKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY") ?? Deno.env.get("SUPABASE_SECRET_KEY");
  if (!auth || !url || !publicKey || !serviceKey) return json({ error: "Server sozlamasi to‘liq emas." }, 503);

  const ar = await fetch(`${url}/auth/v1/user`, { headers: { apikey: publicKey, Authorization: auth } });
  if (!ar.ok) return json({ error: "Kirish muddati tugagan. Qayta kiring." }, 401);
  const user = await ar.json();
  const svc = { apikey: serviceKey, Authorization: `Bearer ${serviceKey}`, "Content-Type": "application/json" };
  const pr = await fetch(`${url}/rest/v1/profiles?id=eq.${encodeURIComponent(user.id)}&select=role,active,position,phone,full_name`, { headers: svc });
  const me = pr.ok ? (await pr.json())[0] : null;
  if (!me?.active || me.role !== "marketing" || nm(me.position) !== nm(POSITION)) return json({ error: "Bu panel faqat mobilograf uchun." }, 403);

  if (Number(req.headers.get("content-length") ?? 0) > 20_000) return json({ error: "So‘rov hajmi juda katta." }, 413);
  let body: Record<string, any>;
  try { body = await req.json(); } catch { return json({ error: "JSON noto‘g‘ri." }, 400); }

  const readKeys = async (keys: string[]) => {
    const r = await fetch(`${url}/rest/v1/app_state?select=key,data,version&key=in.(${keys.join(",")})`, { headers: svc });
    if (!r.ok) throw new Error(`app_state ${r.status}`);
    const out: Record<string, { data: any; version: number }> = {};
    (await r.json()).forEach((x: any) => { out[x.key] = { data: x.data, version: Number(x.version) || 0 }; });
    return out;
  };
  let S: Record<string, { data: any; version: number }>;
  try { S = await readKeys([PLAN, REG, PAY, FIN, ADJ]); } catch (e) { console.error(e); return json({ error: "Ma’lumotlarni o‘qib bo‘lmadi." }, 502); }

  // Registrdagi odamni telefon (oxirgi 9 raqam), bo'lmasa ism bo'yicha topamiz
  const list = arr(S[REG]?.data?.list).filter((x) => x && x.status !== "Arxiv");
  const person = list.find((x) => d9(x.phone) && d9(x.phone) === d9(me.phone)) ?? list.find((x) => nm(x.name) === nm(me.full_name) && nm(x.position) === nm(POSITION));
  if (!person) return json({ error: "Xodimlar ro‘yxatida sizning yozuvingiz topilmadi. Direktorga murojaat qiling." }, 403);
  const P = { id: String(person.id), name: String(person.name) };
  const today = tashkentToday();
  const action = String(body.action || "");

  if (action === "list") {
    return json({ me: P, today, folder: DRIVE_FOLDER, items: visibleItems(S[PLAN]?.data, P.id, today) });
  }
  if (action === "salary") {
    const month = String(body.month || "");
    if (!/^\d{4}-(0[1-9]|1[0-2])$/.test(month)) return json({ error: "Oy noto‘g‘ri." }, 400);
    return json(salaryFor(S[PAY]?.data, S[FIN]?.data, S[ADJ]?.data, P, month));
  }
  const move = MOVES[action];
  if (!move) return json({ error: "Noma’lum amal." }, 400);
  const id = String(body.id || "");
  const drive = String(body.drive || "").trim();
  if (action === "submit" && (!isDriveUrl(drive) || drive.length > 500)) return json({ error: "Faqat Google Drive havolasini yuboring (https://drive.google.com/…)." }, 400);

  // Joylangan videoni kutubxonaga yozish (mobilograf JWT bilan, versiya qulfi). Bo'lmasa reja baribir «Joylandi»:
  // direktor paneli ochilganda kutubxonaga o'zi qo'shadi (NAContentPlan syncLib).
  const addToLibrary = async (item: any, date: string, at: string) => {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const cur = (await readKeys([LIB]))[LIB];
        const { data } = libUpsert(structuredClone(cur?.data ?? { list: [] }), item, date, at);
        const wr = await fetch(`${url}/rest/v1/rpc/state_put`, {
          method: "POST", headers: { apikey: publicKey, Authorization: auth, "Content-Type": "application/json" },
          body: JSON.stringify({ p_key: LIB, p_data: data, p_version: cur?.version ?? 0 }),
        });
        if (wr.ok) return true;
        const err = await wr.json().catch(() => ({}));
        if (err?.code === "40001" || /conflict/i.test(String(err?.message || ""))) continue;
        console.error("library state_put", wr.status, JSON.stringify(err).slice(0, 300));
        return false;
      } catch (e) { console.error("library", e); return false; }
    }
    return false;
  };

  // O'qish → tekshirish → yozish; versiya to'qnashuvida qayta o'qib, 3 martagacha urinamiz
  let plan = S[PLAN];
  for (let attempt = 0; attempt < 3; attempt++) {
    if (attempt) { try { plan = (await readKeys([PLAN]))[PLAN]; } catch (e) { console.error(e); return json({ error: "Ma’lumotlarni o‘qib bo‘lmadi." }, 502); } }
    const data = structuredClone(plan?.data ?? {});
    const item = arr(data.items).find((x) => x && x.id === id && x.who === P.id && x.status !== "Qoralama");
    if (!item) return json({ error: "Senariy topilmadi." }, 404);
    if (!move.from.includes(item.status)) return json({ error: `Bu amal “${item.status}” holatida mumkin emas.` }, 409);
    if (action === "posted" && String(item.publishDate || "") > today) return json({ error: `Joylash sanasi hali kelmadi (${item.publishDate}).` }, 409);
    const at = new Date().toISOString();
    item.status = move.to;
    if (action === "submit") { item.drive = drive; item.submittedAt = at; }
    if (action === "posted") { item.postedAt = at; item.postedBy = P.name; item.videoId = item.videoId || vidId(); }
    item.log = [...arr(item.log), { at, by: P.name, text: move.text }].slice(-40);
    const wr = await fetch(`${url}/rest/v1/rpc/state_put`, {
      method: "POST", headers: { apikey: publicKey, Authorization: auth, "Content-Type": "application/json" },
      body: JSON.stringify({ p_key: PLAN, p_data: data, p_version: plan?.version ?? 0 }),
    });
    if (wr.ok) {
      if (action === "posted") await addToLibrary(item, today, at);
      return json({ ok: true, item: visibleItems(data, P.id, today).find((x) => x.id === id) ?? null });
    }
    const err = await wr.json().catch(() => ({}));
    if (err?.code === "40001" || /conflict/i.test(String(err?.message || ""))) continue;
    console.error("state_put", wr.status, JSON.stringify(err).slice(0, 300));
    return json({ error: "Saqlab bo‘lmadi. Qayta urinib ko‘ring." }, 502);
  }
  return json({ error: "Reja hozir boshqa joyda o‘zgartirilmoqda. Bir ozdan keyin qayta urinib ko‘ring." }, 409);
});
