// ai-content-plan: kim ishlata oladi (Dilmurod, 2026-12-21): direktor va faqat 21-mikrorayon filial menejeri.
// Ishga tushirish (repo ildizidan): deno run -A tests/ai/content_plan_access_test.ts
const { canPlan, MK_MANAGER_BRANCHES } = await import("../../supabase/functions/ai-content-plan/index.ts");
let fails = 0;
const ok = (name: string, c: boolean) => { console.log((c ? "PASS " : "FAIL ") + name); if (!c) fails++; };
ok("ro'yxat faqat 21-mikrorayon", JSON.stringify(MK_MANAGER_BRANCHES) === '["21-mikrorayon"]');
ok("direktor (super_admin) — ha", canPlan("super_admin", true, ""));
ok("nofaol direktor — yo'q", !canPlan("super_admin", false, ""));
ok("21-Mikrorayon menejeri (bazadagi yozilishi) — ha", canPlan("manager", true, "21-Mikrorayon"));
ok("21-mikrorayon menejeri, bo'shliq bilan — ha", canPlan("manager", true, " 21-mikrorayon "));
ok("26-mikrorayon menejeri — yo'q", !canPlan("manager", true, "26-Mikrorayon"));
ok("filialsiz menejer — yo'q", !canPlan("manager", true, ""));
ok("nofaol 21-mikrorayon menejeri — yo'q", !canPlan("manager", false, "21-Mikrorayon"));
ok("21-mikrorayon administratori — yo'q", !canPlan("admin", true, "21-Mikrorayon"));
ok("branch_admin — yo'q", !canPlan("branch_admin", true, "21-Mikrorayon"));
ok("marketing (mobilograf) — yo'q", !canPlan("marketing", true, ""));
ok("o'qituvchi — yo'q", !canPlan("teacher", true, "21-Mikrorayon"));
console.log(fails ? `${fails} FAIL` : "ALL PASS");
Deno.exit(fails ? 1 : 0);
