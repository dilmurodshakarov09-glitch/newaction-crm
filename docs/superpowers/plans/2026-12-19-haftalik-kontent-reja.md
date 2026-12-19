# Haftalik kontent reja — ish rejasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Implement the weekly content cycle:
- AI writes next week's scripts with dates;
- the director approves them;
- the mobilograf films the videos and sends Drive links;
- the director reviews them;
- the director marks them posted.

It also adds a mobile panel for the mobilograf with a salary tab, and fixes advance/salary payments for the mobilograf.

**Architecture:**
- The plan lives in the app_state key `newActionContentPlanV1`, which `director.html` writes through the existing sync.
- The mobilograf never loads app_state. The `content-plan` edge function reads with the service key and writes with the user's JWT via `state_put`.
- `ai-content-plan` (director only) builds the CRM context on the server and calls Claude.

**Tech Stack:** single-file HTML panels with inline JS, Supabase edge functions (Deno, `npm:@anthropic-ai/sdk@1.22.0`), Playwright, and a node mock server.

**Spec:** `docs/superpowers/specs/2026-12-19-haftalik-kontent-reja-design.md`

## Global Constraints
- All UI text is in Uzbek (Latin script). The replies to Dilmurod are in Uzbek too.
- Model `claude-opus-5-5`, structured JSON output, server-side fallback beta, refusal check. Use the same pattern as `supabase/functions/ai-staff-assistant/index.ts`.
- Every AI call is logged in `ai_usage` with `kind='content-plan'`. The daily limit is `CONTENT_AI_DAILY_LIMIT`, default 20.
- Never delete or rewrite existing payroll or expense records. Old `payrollWorker:'Mobilograf'` records are only merged when read.
- Writes to production from tests are forbidden. Use the mocks in the scratchpad (`mkd/mock2.mjs` style, Playwright route aborts).
- Status values, exactly: `Qoralama`, `Yuborildi`, `Suratga olinmoqda`, `Tekshiruvda`, `Qaytarildi`, `Qabul qilindi`, `Joylandi`.
- Week rule: a plan made on day D has `weekStart` = the next Monday after D. Publish dates fall Mon–Sun of that week. `dueDate` = `publishDate` − 2 days or earlier, and never before tomorrow. Holidays (`newActionDirectorSettingsDemoV1.holidays`) are skipped.
- Drive links are accepted only from `https://drive.google.com/` or `https://docs.google.com/`.

## Review Focus
- The mobilograf sends a Drive link twice, or sends it after the director has already accepted the video. Expected: the second send is allowed only from `Suratga olinmoqda` or `Qaytarildi`; otherwise 409 with an Uzbek message. Test in Task 1.
- The director edits the plan while the mobilograf is submitting. Expected: the `state_put` version conflict is retried after re-reading, and neither change is lost. Test in Task 1 (the mock returns a conflict once).
- AI returns fewer or more scripts than ordered, or bad dates. Expected: the server trims or warns and fixes the dates to the week rule. Test in Task 2.
- A month with no marketing shares set. Expected: an advance to the mobilograf is blocked with the existing message. Test in Task 3.
- A second marketing account that is not a mobilograf (`position` ≠ `Mobilograf`) calls `content-plan`. Expected: 403. Test in Task 1.

---

### Task 1: `content-plan` edge function (mobilograf side)

**Files:** Create `supabase/functions/content-plan/index.ts`. Tests go in the scratchpad (`mkd/tcp.mjs` with a mock server).

**Interfaces:**
- Produces a `POST` endpoint with body `{action, ...}`:
  - `list` returns `{me:{id,name}, items:[item], week:{weekStart}}`. It returns items where `who===me.id` and the status is not `Qoralama`, for the current and previous `weekStart`.
  - `start {id}`: `Yuborildi` or `Qaytarildi` → `Suratga olinmoqda`.
  - `submit {id, drive}`: `Suratga olinmoqda` or `Qaytarildi` → `Tekshiruvda`. Sets `drive` and appends to `log`.
  - `posted {id}`: `Qabul qilindi` and `publishDate <= today` (Tashkent time) → `Joylandi`.
  - `salary {month:'YYYY-MM'}` returns `{fixed, accrued, advances:[{date,amount,branch,by}], paid, remaining, state:'ochiq'|'tasdiqlangan'|'yopilgan', hidden:boolean}`.
- Exports the pure function `salaryFor(payroll, finance, person:{id,name}, month) → {...}` for tests.
- Auth: `profiles.role==='marketing' && position==='Mobilograf' && active`, otherwise 403. The person is the registry entry with the same 9 phone digits (registry read with the service key).
- Reads `app_state` (`select key,data,version`) with the service key. Writes with `rpc state_put(p_key,p_data,p_version)` using the caller's JWT. On error 40001 it re-reads and retries, up to 3 attempts.
- `salaryFor` matches expenses whose `payrollWorkerId===id || payrollWorker===name || payrollWorker==='Mobilograf'`.
  - `accrued` = sum of approval rows across all branches for that month whose `name` is the person's name or `'Mobilograf'`.
  - `fixed` = `payroll.staff[name]?.fixed ?? payroll.staff['Mobilograf']?.fixed`.
  - `hidden` = some `payroll.salaryVisibility[branch|name]===false`.

- [ ] Write the tests:
  - roles: director, teacher and marketing without a position each get 403;
  - the status transitions above, plus the forbidden ones (409);
  - the Drive URL check (400);
  - a conflict once, then success;
  - `salaryFor` with mixed `'Mobilograf'` and name records across 2 branches, and with an advance plus a salary entry → `state:'yopilgan'`.
- [ ] Run them and confirm they fail.
- [ ] Implement the function.
- [ ] Run the tests: all PASS. Run `deno check`.
- [ ] Commit.

### Task 2: `ai-content-plan` edge function (director side)

**Files:** Create `supabase/functions/ai-content-plan/index.ts`. Tests go in `mkd/tacp.mjs`.

**Interfaces:**
- `super_admin` only (otherwise 403).
- `analyze {}` returns `{insights:[string], questions:[string], weekStart, used, limit}`.
  - The context is built server-side from app_state:
    - leads from the last 30 days by direction, with trial→active conversion;
    - free seats per group and branch (capacity − Faol);
    - video stats (`newActionMktVideosV1`, `lead.videoId`);
    - the titles of the last 2 weeks from `newActionContentPlanV1`.
  - No phones or PINs.
- `write {order:{posts,postSec,reels,reelSec,platforms}, news, qa:[{q,a}], batch:{kind:'post'|'reels', from:n, count<=6}, prevTitles:[string]}` returns `{items:[{kind,n,title,goal,course,branch,hook,scenes:[{shot,say,onscreen}],caption,hashtags,cta,durationSec,publishDate,dueDate,platform}], used, limit}`.
- Exports the pure function `fixDates(items, weekStart, holidays, today) → items`. It enforces the week rule from Global Constraints: reels at most 3 per day, posts on different days, and dates spread evenly.

- [ ] Write the tests:
  - 403 for a manager;
  - limit 429;
  - `analyze` context has no PII and includes free seats;
  - `write` maps the batch numbering (`n` = from..from+count−1);
  - AI returns 8 items for count 6 → trimmed to 6;
  - `fixDates` keeps everything in Mon–Sun of `weekStart`, puts `dueDate` ≤ `publishDate` − 2, skips holidays, and allows at most 3 reels per day;
  - `ai_usage` is logged with `kind` `content-plan`.
- [ ] Run them and confirm they fail.
- [ ] Implement the function.
- [ ] Run the tests: all PASS. Run `deno check`.
- [ ] Commit.

### Task 3: Payroll — the mobilograf in advance and salary payments

**Files:** Modify `director.html`, `manager.html` and `admin.html`:
- the "Avans berish" form (director ~5355–5389, manager ~4546–4578, admin ~4326–4358);
- `workerDialog` (director ~3851–3872, manager ~3350–3370).

**Interfaces:**
- The avans worker list also includes active registry staff with `role==='Marketing xodimi'` (any branch, including `Markaz`).
  - In the director panel the form gets a "Filial hisobidan" select (default: the branch with the most remaining share).
  - In the manager panel the branch is the manager's own.
- New expense records for marketing staff carry `payrollWorker:<person name>` and `payrollWorkerId:<registry id>`.
- In `workerDialog`, when `r.name==='Mobilograf'`, the payment is written under the active registry Mobilograf person's name and id. The remaining amount sums expenses under both the name and `'Mobilograf'`.
- An advance is blocked when the month's `marketingShares` is missing for that branch. Use the same message as the existing marketing expense rule.

- [ ] Write the Playwright tests (scratchpad `tpay.js`, fake data):
  - director: the avans form lists "Shahlo Karimova"; saving creates an expense with `payrollWorkerId:'MK-01'` and `branch` = the selected branch;
  - manager: the same, with the manager's branch;
  - `workerDialog` for the 'Mobilograf' row shows a remaining amount reduced by both old-name and new-name payments;
  - no shares → blocked.
- [ ] Run them and confirm they fail.
- [ ] Implement in all three files, keeping the code identical.
- [ ] Run the tests: PASS. Run check2.py on all three files: bad 0.
- [ ] Commit.

### Task 4: Director "🗓 Haftalik reja" tab

**Files:** Modify `director.html`. Add a new script block after the Marketing view script, plus a new tab button in `render()` of `#view-marketing` (~3285).

**Interfaces:**
- Consumes `ai-content-plan` (Task 2), `window.NAVideos` (video library add) and the registry (`NewActionStaff.list()`) to find the mobilograf.
- `window.NAContentPlan = {read(), save(data), weekStartFor(date)}`, using the key `newActionContentPlanV1`.
- Pruning: `Joylandi` items whose `weekStart` is older than 8 weeks are stored without `log`.
- UI, per spec §7:
  1. the order form;
  2. "Tahlil qilish" → insights and question inputs;
  3. "Senariylarni yozish" → batches of 6 with an "n/N tayyor" progress counter;
  4. the 7-day grid;
  5. the card editor (edit fields and dates, "AI qayta yozsin" through `write` with count 1, delete);
  6. "Tasdiqlash va mobilografga yuborish" → the week becomes `Tasdiqlandi` and its items `Yuborildi` with `who` = the first active Mobilograf;
  7. the review list (`Tekshiruvda`: open Drive, "Qabul qilish" → `Qabul qilindi` and a NAVideos entry; "Qaytarish" with an obligatory note → `Qaytarildi`);
  8. "Bugun joylash" (copy caption + hashtags, "Joylandi").
- A badge on the Marketing nav shows the `Tekshiruvda` count plus today's posts.
- The Monday banner on the home view appears when today is Monday and there is no week for the next `weekStart`.
- AI errors show an Uzbek message and keep the form contents.

- [ ] Write the Playwright tests (`tplan.js`, mocked invoke):
  - the full flow from order to `Joylandi`;
  - the batch progress makes 3 invoke calls for 15 reels;
  - a return without a note is blocked;
  - acceptance adds a video to the library;
  - the badge count is correct;
  - the Monday banner shows when the date is mocked to a Monday;
  - no page errors.
- [ ] Run them and confirm they fail.
- [ ] Implement the tab.
- [ ] Run the tests: PASS. Run check2.py: bad 0.
- [ ] Commit.

### Task 5: `mobilograf.html` + login link

**Files:** Create `mobilograf.html`. Modify `index.html` (add the link "🎬 Mobilograf"). Copy the NACloud login block from `marketing.html` without NASync.

**Interfaces:**
- Consumes `content-plan` (Task 1) only.
- Login: phone + password through `NACloud.signIn`. The profile must be `role==='marketing' && position==='Mobilograf'`, otherwise the message "Bu panel faqat mobilograf uchun".
- Tabs: "Bu hafta" (sections per spec §8: Bugun topshirish, Qaytarilgan, Shu hafta, Bugun joylash, Tekshiruvda/Qabul qilindi) and "Oylik" (month select; FIX, hisoblangan, avanslar list, to'langan, qoldiq, holat; the hidden message).
- The script card has "Boshladim", Drive link submit (client-side URL check, same rule), the copy buttons, and "Joylandi".
- Phone-first layout; at 390px width there is no horizontal scroll.

- [ ] Write the Playwright tests (`tmob.js`, iPhone 13 emulation, mocked invoke):
  - a wrong role gets blocked;
  - the list sections are correct;
  - start → submit with a bad URL (error) → submit with a good URL (status `Tekshiruvda`);
  - the salary tab numbers;
  - the hidden salary message;
  - no horizontal scroll;
  - no page errors.
- [ ] Run them and confirm they fail.
- [ ] Implement the panel.
- [ ] Run the tests: PASS. Run check2.py: bad 0.
- [ ] Commit.

### Task 6: Release

- [ ] Re-run all the tests (Tasks 1–5) after `git merge origin/main`.
- [ ] Back up the production keys `newActionPayrollDemoV1`, `newActionFinanceMockV1` and `newActionStaffRegistryV1` (`select key,version,data` into a scratchpad JSON file via `execute_sql`, read-only).
- [ ] Deploy `content-plan` and `ai-content-plan` (verify_jwt true).
- [ ] Push to the branch and to main. Confirm the Vercel prod deploy is READY.
- [ ] Report to Dilmurod in Uzbek:
  - what changed;
  - what was tested (no real AI call);
  - the rollback;
  - how to give the mobilograf a cloud account (Xodimlar → Marketing xodimi, lavozim Mobilograf, phone + password);
  - the open risk (marketing role ACL is too broad).
