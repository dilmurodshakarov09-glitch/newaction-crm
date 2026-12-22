// ai-content-plan: AI'ga beriladigan CRM konteksti faqat marketing manbalari (Instagram, Telegram, Telefon) lidlaridan.
// Ishga tushirish (repo ildizidan): deno run -A tests/ai/content_context_test.ts
// Qoida (Dilmurod, 2026-12-20): videolardan keladigan lidlar faqat shu 3 manbadan; qolganlari sarafan marketing.
const { buildContext } = await import("../../supabase/functions/ai-content-plan/index.ts");
let fails = 0;
const ok = (name: string, c: boolean, extra: unknown = "") => { console.log((c ? "PASS " : "FAIL ") + name, c ? "" : JSON.stringify(extra).slice(0, 600)); if (!c) fails++; };
const today = "2026-12-20";
const L = (id: number, source: string, status = "Lidda", videoId?: string) => ({ id, source, status, course: "Ingliz tili", branch: "26-mikrorayon", created: "2026-12-10", ...(videoId ? { videoId } : {}) });
const S = {
  newActionDirectorLeadsDemoV1: { leads: [L(1, "Instagram", "Faol", "v1"), L(2, "Tavsiya", "Faol", "v1"), L(3, "Telefon"), L(4, "Walked by"), L(5, "telegram ", "Sinov darsida", "v1")], deleted: [L(6, "Old student", "Lidda", "v1")] },
  newActionVideoLibV1: { list: [{ id: "v1", title: "Test video", date: "2026-12-01" }] },
  newActionDirectorSharedV1: { groups: [], enrollments: [] },
};
const ctx = buildContext(S, today);
const d = ctx.demand_last_30_days["Ingliz tili"];
ok("demand: only Instagram/Telegram/Telefon leads (3 of 6)", d?.leads === 3, d);
ok("demand: trial/active from the same 3 leads", d?.trial === 2 && d?.active === 1, d);
const v = ctx.videos_last_90_days.find((x: any) => x.title === "Test video");
ok("video stats: Tavsiya and Old student leads with this video are not counted", v?.leads === 2 && v?.active === 1 && v?.trial === 2, v);
console.log(fails ? `${fails} FAIL` : "ALL PASS");
Deno.exit(fails ? 1 : 0);
