// ai-content-plan: suratga olish (topshirish) sanalari qoidasi testi.
// Ishga tushirish (repo ildizidan): deno run -A tests/mobilograf/slot_test.ts
// Qoida: mobilograf haftada 3 kun suratga oladi — joylash haftasidan oldingi Seshanba, Payshanba, Shanba
// (bayram va o'tgan kunlar chiqariladi). Reja kech yozilsa (bu kunlar o'tib ketgan) — eski qoida: joylashdan 2 kun oldin, kamida ertaga.
const { slotDates, nextWeekStart, addDays } = await import("../../supabase/functions/ai-content-plan/index.ts");
let fails = 0;
const ok = (name: string, c: boolean, extra: unknown = "") => { console.log((c ? "PASS " : "FAIL ") + name, c ? "" : JSON.stringify(extra).slice(0, 600)); if (!c) fails++; };
const dow = (s: string) => new Date(s + "T00:00:00Z").getUTCDay();
function plan(today: string, holidays: string[] = [], posts = 3, reels = 15) {
  const ws = nextWeekStart(today), H = new Set(holidays), out: any[] = [];
  for (let n = 1; n <= posts; n++) out.push({ kind: "post", n, ...slotDates("post", n, posts, ws, H, today) });
  for (let n = 1; n <= reels; n++) out.push({ kind: "reels", n, ...slotDates("reels", n, reels, ws, H, today) });
  return { ws, out };
}
const count = (a: any[]) => a.reduce((m: Record<string, number>, x) => ((m[x.dueDate] = (m[x.dueDate] || 0) + 1), m), {});

// 1) Dushanba yozilgan reja: suratga olish Se/Pa/Sh (22, 24, 26-dekabr), joylash 28-dekabr – 3-yanvar
{ const { ws, out } = plan("2026-12-21"); const c = count(out);
  ok("monday plan: week starts next monday", ws === "2026-12-28", ws);
  ok("monday plan: all due dates on Tue/Thu/Sat before the week", out.every((x) => ["2026-12-22", "2026-12-24", "2026-12-26"].includes(x.dueDate)), c);
  ok("monday plan: all three days used, balanced (each 4..8)", Object.keys(c).length === 3 && Object.values(c).every((v) => v >= 4 && v <= 8), c);
  ok("monday plan: due at least 2 days before publish", out.every((x) => x.dueDate <= addDays(x.publishDate, -2)), out);
  ok("monday plan: earlier publish never shot later", out.every((a) => out.every((b) => !(a.publishDate < b.publishDate && a.dueDate > b.dueDate))), out);
  ok("monday plan: weekdays are 2,4,6", out.every((x) => [2, 4, 6].includes(dow(x.dueDate))), out.map((x) => x.dueDate)); }
// 2) Payshanba bayram — faqat Se va Sh
{ const { out } = plan("2026-12-21", ["2026-12-24"]); const c = count(out);
  ok("holiday thursday skipped", !c["2026-12-24"] && Object.keys(c).length === 2 && Object.keys(c).every((d) => ["2026-12-22", "2026-12-26"].includes(d)), c); }
// 2b) Chorshanba yozilgan reja: Seshanba o'tgan — Pa va Sh
{ const { out } = plan("2026-12-23"); const c = count(out);
  ok("wednesday plan: thursday and saturday", Object.keys(c).length === 2 && Object.keys(c).every((d) => ["2026-12-24", "2026-12-26"].includes(d)), c); }
// 3) Juma kuni yozilgan reja: Se va Pa o'tgan — hammasi Shanba
{ const { out } = plan("2026-12-25"); const c = count(out);
  ok("friday plan: only saturday left", Object.keys(c).length === 1 && c["2026-12-26"] === 18, c); }
// 4) Yakshanba yozilgan reja (hafta ertaga boshlanadi): eski qoida, kamida ertaga
{ const { ws, out } = plan("2026-12-27");
  ok("sunday plan: week starts tomorrow", ws === "2026-12-28", ws);
  ok("sunday plan: fallback — due >= tomorrow and <= publish−2 when possible", out.every((x) => x.dueDate >= "2026-12-28" && (x.dueDate <= addDays(x.publishDate, -2) || x.dueDate === "2026-12-28")), out); }
console.log(fails ? `FAILED ${fails}` : "ALL PASS");
Deno.exit(fails ? 1 : 0);
