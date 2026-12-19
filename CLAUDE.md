# NEW ACTION Learning Centre CRM (prototip)

Egasi o'zbek tilida yozadi: **barcha javoblar o'zbek tilida bo'lsin.**
Maqsad: o'quv markazi uchun CRM. Hozir prototip (localStorage). Keyingi bosqich: backend (Supabase loyiha `new-action`, id `qbpvspxipqzdlhviurmm`).

## Fayllar (panels/)
director-panel, branch-manager-panel, admin-panel (bitta umumiy CRM kodi), student-panel, teacher-panel, supporter-panel, marketing-manager-panel, slovar.html (Rus), sozluk.html (Turk), wordlist.html (Ingliz). Publish nomlari: director/manager/admin/student/teacher/supporter/marketing.html.
Har fayl bitta katta HTML (inline <script>). O'zgartirgach: <script> bloklarini `node --check` qiling, Playwright bilan sinang.

## Ma'lumotlar (localStorage kalitlari)
- `newActionDirectorSharedV1` (DirectorStore: groups/people/enrollments), `newActionStaffRegistryV1` (xodimlar, PIN)
- `newActionKidsV1` (Kids/Rus/Turk ballari), `newActionStudentAppV1` (Ingliz urinishlar), `newActionStudentLedgerV1` (balans), `newActionLedgerEditsV1`
- Bayramlar: `newActionDirectorSettingsDemoV1.holidays` (+ `newActionHolidaysV1`)
- student.html: darslar banki (`newActionContentV1`) va Speaking audio (`newActionSpeakAudioV1`) localStorage'da emas, IndexedDB `newActionStudentDB`da (`window.NAStore`). Asosiy skriptlar `type="text/na-defer"` — `NAStore.ready`dan keyin ishga tushadi. Sinxron versiyalar: `newActionStuSyncVerV2`, yuborilmagan kalitlar: `newActionStuSyncDirtyV1`.
- student.html testlari: `tests/student/run.sh` (soxta Supabase, Playwright).
- AI edge funksiyalari (ai-staff-assistant, ai-marketing-script, ai-content-plan, ai-writing-check, ai-evaluate): Supabase secret `GEMINI_API_KEY` bo'lsa Google Gemini (`supabase/functions/_shared/gemini.ts`; model `GEMINI_MODEL`, standart `gemini-3.5-flash-lite` → `gemini-2.5-flash-lite`), `AI_PROVIDER=anthropic` — eski Claude/OpenAI yo'li. O'quvchi funksiyalari (ai-writing-check matn, ai-evaluate) faqat `STUDENT_AI_PROVIDER=gemini` bo'lsa Gemini'ga o'tadi (Gemini API shartlarida 18 yoshgacha cheklov). Gemini'ga telefon/PIN yuborilmaydi, AI yordamchida barcha xodim/o'quvchi/lid ismlari (o'zbekcha qo'shimchalari bilan) [X1]/[O1]/[ism] kodlari bilan almashtiriladi. Deploy: `index.ts` bilan birga `../_shared/gemini.ts`. Testlar: `DENO=… node tests/ai/run.mjs`, `deno run -A tests/ai/pz_test.ts`.
- director.html darslar banki: standart darslar `content-seed.js`da (faqat "O‘quv kontenti" ochilganda yuklanadi, hammasi bitta o‘qish/yozish bilan qo‘llanadi). Yangi standart dars qo‘shilsa — `content-seed.js` va `student.html`. Direktor NASync darslar bankini (`newActionContentV1`) panel ochilganda tortmaydi, bo‘lim ochilganda `NASync.want()` bilan oladi; `newActionSpeakAudioV1` direktorga yuklanmaydi. Bank bulutdan olinmasa standart darslar qo‘llanmaydi (xato + "Qayta urinish"). Standart darslardagi tuzatishlar serverdagi bankka direktor shu bo‘limni ochganda yoziladi (o‘quvchilar student.html'dagi o‘z nusxasini ishlatadi).

- Supporter qabul grafigi (har 30 daqiqalik slot): kalit `newActionSupBookingsV1` = `{items:[{id,sup,date,time,kind:'student'|'note',name,group,module,note,by:'student'|'supporter',pid?,at}]}` (sup = xodimlar reestridagi id). Grafik UI **bitta umumiy fayl `supbook.js`** (`window.SupBook`: `mount`, `localProvider`, `openStudent`, `slotsFromSched`), u `supporter.html` (tab «Qabul», bosh sahifada «Qabul» kartasi) va `student.html` (Ingliz tili bosh sahifasi, «Supporterga yozilish») da `<script src="/supbook.js">` bilan ulanadi (vercel.json'da no-cache). Supporter ma'lumotni LS orqali yozadi (NASync sinxronlaydi, `by:'supporter'`), o'quvchi esa faqat serverdagi RPC'lar orqali: `student_sup_board()`, `student_sup_book(...)`, `student_sup_cancel(p_id)` (SQL: `tools/sql/2026-12-supporter-booking.sql`, qaytarish: `...rollback.sql`). Ish vaqti slotlari `app_private.sup_slots` (server) va `SupBook.slotsFromSched` (brauzer) — **qoidasi bir xil bo'lishi shart** (davomat jadvali `newActionAttendanceV2.schedules`, bayramlar, :00/:30 ga tekislash). Qoidalar: bugundan 7 kun, o'tgan vaqt band qilinmaydi, o'quvchi bir vaqtda ko'pi bilan 4 ta slot, o'quvchi boshqalarning bandini faqat «Band» deb ko'radi (ism/izoh yo'q), o'quvchi faqat o'zinikini (boshlanishigacha), supporter hammasini bekor qiladi. Testlar: `tests/supbook/run.sh`, `tests/student/supbook.test.js` (tests/student/run.sh ichida).
- supporter.html bosh sahifasidagi «Dars jadvali» — admin jadvalining (sch2) faqat ko'rish uchun nusxasi (`spsData/spsInner`, klasslar `sps-*`; xonalar qatorda, 09:00–23:00, Toq/Juft/Boshqa, o'z filiali, dars uzunligi admindagidek 90 daq). Admin jadvali o'zgarsa, shu nusxani ham yangilang.

## Yo'nalishlar
- Ingliz tili: 5 daraja (Beginner..Upper-Intermediate), modul 1..12, har modul **a/b (Part 1)** va **c/d (Part 2)**; skilllar Grammar/Exercises/Speaking/Listening/Reading/Writing; o'tish 42/60. Ustoz skilllarni 3 tadan ochadi: `g.skills[m]` (a/b), `g.skills[m+'cd']` (c/d); `g.part`. Urinish sec: 'Grammar 1'/'Grammar 2'.
- Kids: Go Getter / Family and Friends, ustoz qo'lda ball qo'yadi.
- Rus tili: A1(22 modul)/A2(16)/B1(15)/B2(6), 6 rus skill, ustoz har darsda reyting ball (0–30), o'quvchi skillni o'zi sinaydi (reytingga kirmaydi). Словарь A1 yuklangan.
- Turk tili: A1–B2, har biri 18 modul (1A,1B,1C…6C), 6 turk skill. Sözlük bo'sh.

## Namuna akkauntlar
Direktor Dilmurod 90 123 45 67 / 4826; menejer Gulnur 90 555 44 33 / 2026; admin Umida 90 664 33 77 / 1357; supporter Manzura 91 273 84 84 / 1470; marketing Aziza 90 210 11 22 / 1234;
o'qituvchilar: Nodira 90 100 20 30/1010, Zarina (Kids) 90 100 20 38/1090, Svetlana (Rus) 90 100 20 39/1100, Elif (Turk) 90 100 20 40/1110;
o'quvchilar (PIN 1234): Hoshim 90 123 45 67 (Ingliz), Madina 90 777 88 99 (Kids), Jasur 90 555 12 12 (Rus), Bekzod 90 555 13 12 (Turk).

## Qoidalar
- Reading/Listening savollari matn tartibiga mos bo'lsin (1-savol boshidan, oxirgisi oxiridan).
- Kiritiladigan ro'yxatlarda (xarajat, lid, izoh, chiqish/kirish, o'chirilgan lid, kuzatuv va h.k.) yangi yozuv tepada, eskisi pastda. Admin/menejer/direktor HTML'da `NA_NEWEST(massiv, kalit1, kalit2…)` va `NA_TS(qiymat)` yordamchisi bor (`<head>` oxirida); yangi ro'yxat qo'shsangiz shuni ishlating. Istisno: qarzdorlar (va'da sanasi bo'yicha), chat (xronologik), bayramlar.
- Bayram kunlari davomat bloklanadi, narx/muddat hisobiga kirmaydi.
- Xodimlar reytingi hisobi: asl manba — admin/manager/director HTMLdagi reyting moduli (Davomat `newActionAttendanceV2`, jarimalar `newActionDirectorRatingDemoV1`, supporter dars kuzatuvi `newActionSupporterV1`). `supporter.html` dagi `window.NaRating` shu hisobning faqat o‘qiydigan nusxasi: director reytingi o‘zgarsa `python3 tools/gen_supporter_rating.py` bilan qayta ko‘chiring va `tests/rating/run.sh` (parity testi, soxta vaqt/ma’lumot) o‘tishini tekshiring. `teacher.html` dagi `NaRating` hali eski nusxa: o‘qituvchi roli serverda lid/to‘lov/reyting-jarima kalitlarini o‘qiy olmaydi (`state_acl_json`), shuning uchun u alohida yechim (serverdagi tayyor reyting nusxasi) talab qiladi.
- Supporter oyligi (supporter.html `SupLib.payroll`): FIX/reja kunlari direktor/menejer belgilagan `newActionPayrollDemoV1.staff[ism]` dan olinadi; haqiqiy rejimda (`NA_DEMO_OFF`) standart summa yo‘q (belgilanmagan bo‘lsa 0 + izoh), ishlangan kun faqat haqiqiy davomat yozuvlaridan; namuna rejimda eski standart (1 500 000) qoladi. Xuddi shu qoida direktor/menejer/admin HTMLdagi `window.SupLib.payroll` (Supporter profili oynasi) da ham bor — `SupLib` to‘rtala HTMLda alohida nusxa, o‘zgartirsangiz hammasini bir xil o‘zgartiring.
- Admin reytingi (Xodimlar reytingi) haqiqiy ma'lumotdan onlayn: Davomat 30 (`newActionAttendanceV2`, kechikkan mahal −1, kelmagan kun −2), Sinovga kelish 30 (shu oyda admin kiritgan lidlar, `creator`), Birinchi to'lov 20 (sinovga qo'yilganlardan Kurs to'lovi qilganlar), Ma'lumotlar tartibi 20 (faqat menejer/direktor jarima kiritadi, `adminPenalties`).

## Keyingi qadam
Supabase'ga o'tish: jadvallar (people, groups, enrollments, payments, attendance, grades, staff), Auth + rollar (RLS), localStorage o'rniga API, namuna ma'lumotlarni ko'chirish.
