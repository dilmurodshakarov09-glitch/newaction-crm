# Haftalik kontent reja (AI senariylar → mobilograf → direktor tasdig'i → joylash) — dizayn

Sana: 2026-12-19. Holat: loyiha (direktor tasdig'ini kutmoqda).

## 1. Maqsad va nima uchun

Direktor har hafta mobilografga qo'lda topshiriq berib o'tirmasligi kerak. Videolar nabor kerak bo'lgan kurslarga ishlashi kerak.
- AI har dushanba CRM'ni tahlil qiladi: talab, bo'sh joylar, qaysi video o'quvchi olib kelgani.
- AI direktordan haftaning yangiliklarini so'raydi.
- Direktor aytgan son va turda (masalan 3 ta ~1 daqiqalik post video + 15 ta 20–30 soniyalik reels) senariylarni yozadi va sanalarni belgilaydi.
- Senariylar mobilografning alohida, telefonga mos panelida chiqadi. Mobilograf videoni Google Drive'ga joylaydi va havolasini yuboradi.
- Direktor tekshirib tasdiqlaydi. Video belgilangan sanada tarmoqqa joylanadi.
- Mobilograf o'sha panelda o'z oyligi va olgan avanslarini ham ko'radi.

## 2. Maqsadlar / maqsad emas / bo'lmasligi kerak

**Maqsadlar**
- Haftalik reja oqimi: buyurtma → tahlil + savollar → senariylar + sanalar → direktor tahriri va tasdig'i → mobilograf → Drive havolasi → direktor tekshiruvi (tasdiq yoki izoh bilan qaytarish) → joylash → "Joylandi".
- `mobilograf.html`: telefonga mos panel. Bo'limlari: "Bu hafta", senariy kartasi, "Oylik".
- Oylik: oylik (FIX), olingan avanslar, to'langan oylik, qoldiq. Ma'lumot direktor va menejer panellaridagi avans/oylik berish tugmalari bilan bir xil manbadan olinadi.
- Dushanba eslatmasi: shu hafta rejasi bo'lmasa, direktor panelida "Yangi hafta senariylarini yozdirish" chiqadi.

**Maqsad emas (hozir)**
- Instagram'ga avtomatik joylash. Meta ID tekshiruvi javobi kutilmoqda. Hozircha joylash qadami eslatma bilan qo'lda; Meta tasdiqlagach shu qadam avtomatikka almashadi, qolgani o'zgarmaydi.
- Brandface uchun alohida panel.
- AI'ning direktorsiz, o'zi reja tuzib yuborishi. Har haftaning rejasi direktor tasdig'idan o'tadi.

**Bo'lmasligi kerak**
- Mobilograf o'quvchilar, moliya, boshqa xodimlar oyligi yoki telefonlarni ko'rishi.
- AI yoki tizim birorta yozuvni direktorsiz mobilografga yuborishi.
- Mavjud avans/oylik hisoblarining buzilishi yoki ikki marta sanalishi.

## 3. Hozirgi holat (topilganlar)

- **Mobilograf bulutda allaqachon bor:** `profiles.role='marketing'`, `position='Mobilograf'`. Yaratish `create-staff` orqali, 'Marketing xodimi' → marketing. Registr: `MK-01`, `role:'Marketing xodimi'`, `position:'Mobilograf'`, `branch:'Markaz'`. **Yangi rol yoki migratsiya kerak emas.**
- **Xavfsizlik:** `state_acl_json()` marketing va supporter rollariga `newActionStaffRegistryV1`dan tashqari **hamma** kalitni o'qish-yozishga ruxsat beradi.
  - Shu sabab mobilograf paneli `app_state`ni to'g'ridan-to'g'ri o'qimaydi, hamma narsa server funksiyasi orqali o'tadi.
  - Marketing rolini toraytirish alohida ish (§10).
- **Oylik:**
  - Marketing xodimlari FIX'i `newActionPayrollDemoV1.staff['Mobilograf'].fixed` da turadi, ya'ni **lavozim nomi bilan**, odam ismi bilan emas. U filiallarga `marketingShares` bo'yicha taqsimlanadi.
  - Oy yakuni qatorlari `approvals[].rows[{name:'Mobilograf', role:'Marketing', accrued, advance…}]`.
  - To'lovlar `newActionFinanceMockV1.expenses`ga `{payrollWorker, payrollMonth, payrollKind:'advance'|'salary', branch, amount, …}` ko'rinishida yoziladi.
  - Ikki yo'l bor: "Avans berish" formasi (`director.html:5355–5389`, manager va admin'da nusxasi) va "Oylik moliya" `workerDialog` (`director.html:3851–3872`).
- **Oylikdagi hozirgi xatolar:**
  1. "Avans berish" formasi Markaz xodimlarini ro'yxatga olmaydi (`branch===br()` filtri), mobilograf tanlanmaydi.
  2. "Oylik moliya"dan to'lov `payrollWorker:'Mobilograf'` (lavozim) nomi bilan yoziladi, avans formasidan esa odam ismi bilan yozilardi. Natijada bir odamning puli ikki nom ostida bo'linadi.
- **Qayta ishlatiladiganlar:**
  - `window.NA_ADV.{list,sum,openPrev}`;
  - supporter va teacher panellaridagi "Oylik" hisob namunasi;
  - `ai-marketing-script` va `ai-staff-assistant` edge funksiyalari: kunlik limit, `ai_usage`, server tomondagi kontekst;
  - video kutubxona `window.NAVideos` va "Qaysi video?" statistikasi.

## 4. Yondashuvlar

| | Yondashuv | Afzallik | Kamchilik |
|---|---|---|---|
| A | Hamma narsa `app_state` kaliti orqali, mobilograf paneli ham uni to'g'ridan-to'g'ri o'qiydi | Eng tez | Mobilograf brauzeri butun CRM ma'lumotini yuklaydi (marketing roli hammasini o'qiy oladi). "Bo'lmasligi kerak" bandini buzadi |
| **B (tanlandi)** | Reja `app_state` kalitida (`newActionContentPlanV1`). Direktor panel orqali yozadi. Mobilograf faqat `content-plan` edge funksiyasi orqali ishlaydi: o'z senariylari va o'z oyligi | Mobilograf o'ziga tegishlidan boshqasini olmaydi. Migratsiya yo'q. Mavjud sinxronlash va zaxira ishlaydi | Bitta qo'shimcha edge funksiya |
| C | Alohida jadvallar (`content_items`, RLS bilan) | Eng toza | Migratsiya, yangi sinxronlash yo'li. Hozirgi bosqich uchun ortiqcha |

B tanlandi: xavfsiz va mavjud tizimga mos.

## 5. Ma'lumot modeli

Kalit: `newActionContentPlanV1` (`app_state` orqali sinxronlanadi, direktor yozadi).

```
{ v:1,
  weeks: [{
    id, weekStart:'YYYY-MM-DD' (dushanba), createdAt, by,
    order: { posts:3, postSec:60, reels:15, reelSec:'20-30', platforms:['Instagram','Telegram'] },
    news: '<direktor yozgan yangiliklar>',
    insights: { …AI tahlili qisqa matni, demand[], fill[], topVideos[] },
    qa: [{q,a}],                     // AI savollari va direktor javoblari
    status: 'Qoralama'|'Tasdiqlandi', approvedAt
  }],
  items: [{
    id, weekId, kind:'post'|'reels', n,               // "Reels #4"
    title, goal, course, branch,
    hook, scenes:[{shot,say,onscreen}], caption, hashtags[], cta, durationSec,
    who:'<mobilograf registry id>',
    dueDate:'YYYY-MM-DD',          // videoni topshirish
    publishDate:'YYYY-MM-DD', platform:'Instagram'|'Telegram'|…,
    status:'Qoralama'|'Yuborildi'|'Suratga olinmoqda'|'Tekshiruvda'|'Qaytarildi'|'Qabul qilindi'|'Joylandi',
    drive:'<Google Drive havola>', returnNote:'', log:[{at,by,text}],
    videoId:'<NAVideos id, Qabul qilinganda yaratiladi>'
  }]
}
```

- Hajm chegarasi: 8 haftadan eski "Joylandi" yozuvlar `log`siz qisqartiriladi (localStorage xotirasi uchun).
- "Qabul qilindi" bo'lganda video kutubxonaga avtomatik yozuv qo'shiladi (`NAVideos`). Shunda "Qaysi video?" tanlovi va video statistikasi davom etadi.

## 6. AI qismi — `ai-content-plan` edge funksiyasi

- Faqat `super_admin` (direktor). Kunlik limit `CONTENT_AI_DAILY_LIMIT` (standart 20). Har chaqiruv `ai_usage`ga `kind='content-plan'` bilan, tokenlari bilan yoziladi. Kalit faqat serverda.
- **`action:'analyze'`**
  - Server CRM'dan kontekst yig'adi (`ai-staff-assistant`dagi kabi, PII'siz):
    - yo'nalish/kurs bo'yicha so'nggi 30 kun lidlari va sinov→faol konversiya;
    - guruhlardagi bo'sh joylar (capacity − faol), ochilayotgan guruhlar;
    - video statistikasi (qaysi video nechta lid va o'quvchi olib keldi);
    - o'tgan haftalarning mavzulari (takrorlamaslik uchun).
  - Qaytaradi: `insights` (3–6 qisqa xulosa) va direktorga 2–3 ta aniq savol.
- **`action:'write'`**
  - Kiradi: buyurtma (son, davomiylik, tarmoqlar), direktor yangiliklari, savol-javoblar, hafta boshi.
  - Qaytaradi: senariylar ro'yxati (§5 maydonlari) va har biriga `dueDate`/`publishDate`.
  - Senariylar bir chaqiruvda emas, **6 tadan bo'lak** qilib so'raladi. Panel bo'laklarni ketma-ket chaqiradi va jarayonni ko'rsatadi ("12/18 tayyor"). Sabab: 18 ta senariy bitta so'rovda edge funksiya vaqt chegarasidan (~150 s) oshib ketishi mumkin. Har bo'lakka oldingi sarlavhalar beriladi, mavzular takrorlanmaydi.
- **Sana qoidalari:**
  - AI taklif qiladi, server tekshiradi va kerak bo'lsa tuzatadi.
  - Joylash hafta bo'yi tekis taqsimlanadi (reels kuniga ko'pi bilan 2–3 ta, post videolar alohida kunlarda).
  - `dueDate` = `publishDate`dan kamida 2 kun oldin; bayram kunlari chetlanadi.
  - Direktor istalgan sanani qo'lda o'zgartira oladi.
- Senariylar o'zbek tilida. Model va boshqa sozlamalar `ai-marketing-script` bilan bir xil (structured JSON, fallback, refusal tekshiruvi).

## 7. Direktor tomoni (`director.html`, Marketing bo'limi)

- **Yangi tab: "🗓 Haftalik reja"** (mavjud tablar yonida).
  1. **Buyurtma:** post soni va davomiyligi, reels soni va davomiyligi, tarmoqlar, "Bu hafta yangiliklar" matni. "Tahlil qilish" bosiladi → AI xulosalari va savollari chiqadi → direktor javob yozadi → "Senariylarni yozish".
  2. **Jadval:** haftaning 7 kuni, har kunda shu kuni chiqadigan videolar. Har bir karta: tur, sarlavha, topshirish sanasi, holat.
  3. **Karta ochilganda:** to'liq senariy. Matn va sanalarni tahrirlash, "AI qayta yozsin" (bitta senariy, izoh bilan), o'chirish.
  4. **"Tasdiqlash va mobilografga yuborish":** hafta `Tasdiqlandi`, barcha senariylar `Yuborildi`.
  5. **Tekshiruv:** `Tekshiruvda` holatidagi videolar ro'yxati. Drive havolasi ochiladi → "Qabul qilish" yoki "Qaytarish (izoh bilan)".
  6. **Joylash kuni:** bugun chiqishi kerak bo'lgan qabul qilingan videolar. Matnni nusxalash va "Joylandi".
- **Belgi va eslatma:**
  - Marketing menyusida son belgisi: tekshiruvda + bugun joylash.
  - Dushanba kuni shu haftaga reja bo'lmasa, bosh sahifada eslatma chiqadi.
- **Mavjud "🎬 Videolar va AI skript" oynasi qoladi.** Haftalik reja undan foydalanadi, uni almashtirmaydi.

## 8. Mobilograf paneli (`mobilograf.html`)

- **Kirish:** telefon + parol (bulut). Profil `role='marketing'` va `position='Mobilograf'` bo'lishi shart, aks holda "Bu panel faqat mobilograf uchun". `index.html`ga "🎬 Mobilograf" havolasi qo'shiladi.
- **Ma'lumot faqat `content-plan` edge funksiyasidan** keladi. `app_state` va `NASync` yuklanmaydi.
  - `list`: shu mobilografga biriktirilgan, `Yuborildi`dan keyingi holatdagi senariylar (joriy va oldingi hafta).
  - `start`: holat → `Suratga olinmoqda`.
  - `submit {id, drive}`: havola tekshiriladi (`drive.google.com` yoki `docs.google.com`), holat → `Tekshiruvda`.
  - `posted {id}`: faqat `Qabul qilindi` holatida va joylash sanasi kelgan bo'lsa → `Joylandi`.
  - `salary {month}`: §9.
  - Server `newActionContentPlanV1`ni service key bilan o'qiydi va yozadi. Har yozuvda `version` tekshiriladi (optimistik qulf, `app_state_store` versiyasi bilan), to'qnashuvda qayta urinadi. Faqat ruxsat etilgan holat o'tishlari bajariladi.
- **Ko'rinish (telefon birinchi):**
  ```
  🎬 Salom, <ism>      [Bu hafta] [Oylik]
  Bu hafta: 18 video · ✅ 5 tayyor · ⏳ 13 qoldi
  🔴 Bugun topshirish (2)
  ↩️ Qaytarilgan (1) — direktor izohi bilan
  🟡 Shu hafta (11)
  📤 Bugun joylash (1)
  ```
- **Senariy kartasi:**
  - kadrlar (nima suratga olinadi, nima gapiriladi, ekrandagi yozuv), kurs, davomiylik;
  - topshirish va chiqish sanalari;
  - "Boshladim", "Drive havolasini yuborish";
  - joylash kunida caption va heshteglar "Nusxa olish" tugmasi bilan, keyin "Joylandi".

## 9. Oylik bo'limi va avans/oylik integratsiyasi

- **Mobilograf panelida "Oylik" tabi** (supporter "Oylik" namunasi). Oy tanlanadi, ko'rsatiladi:
  - oylik (FIX);
  - hisoblangan (tasdiqlangan oy bo'lsa, barcha filiallar ulushlari yig'indisi);
  - olingan avanslar ro'yxati (sana, summa, kim berdi, filial);
  - to'langan oylik;
  - qoldiq;
  - oy holati (ochiq / tasdiqlangan / yopilgan).
- **Server (`content-plan` → `salary`)** faqat shu odamning qatorlarini qaytaradi.
  - Manba: `newActionPayrollDemoV1` va `newActionFinanceMockV1.expenses`.
  - Moslash: `payrollWorker` = odam ismi **yoki** `'Mobilograf'` (eski yozuvlar uchun), barcha filiallar bo'yicha.
- **Direktor va menejer panellaridagi tuzatishlar** (`director.html`, `manager.html`, `admin.html`dagi umumiy kod):
  1. "Avans berish" formasida Markazdagi marketing xodimlari (`role:'Marketing xodimi'`, `branch:'Markaz'`) ham ro'yxatga chiqadi.
     - Direktorda: har doim.
     - Menejerda: o'z filiali hisobidan beradi, avans `branch=<menejer filiali>` bilan yoziladi.
     - `openPrev` tekshiruvi ham shu ism bilan ishlaydi.
  2. Marketing xodimlari uchun to'lov yozilganda `payrollWorker` sifatida **odam ismi** yoziladi (registrdan, lavozimi `Mobilograf` bo'lgan faol xodim). Oy yakuni qatorida `name:'Mobilograf'` qoladi (FIX shu kalitda), lekin `workerDialog` to'lovni odam ismi bilan yozadi va qoldiqni ikkala nom bo'yicha hisoblaydi.
  3. Mavjud yozuvlar **o'zgartirilmaydi va o'chirilmaydi**. Ikki nom o'qishda birlashtiriladi.
- **Ko'rinish ruxsati:** `salaryVisibility` (teacher panelidagi) mobilografga ham amal qiladi. Direktor oylikni yashirgan bo'lsa, panel "Direktor oylik ko'rinishini yopgan" deydi.

## 10. Xavfsizlik

- Mobilograf brauzeriga faqat o'z senariylari va o'z oyligi keladi.
- `content-plan` funksiyasi har so'rovda profilni tekshiradi (`role='marketing'`, `position='Mobilograf'`, `active`) va faqat `who = shu odamning registry id`'si bo'lgan senariylarga ruxsat beradi. Registry id telefon raqami bo'yicha topiladi.
- **Ochiq xavf (bu ishga kirmaydi):** marketing roli `app_state` orqali deyarli hamma kalitni o'qiy oladi. Mobilograf brauzer konsolidan to'g'ridan-to'g'ri so'rov yuborsa, ko'rishi mumkin.
  - To'liq yopish uchun `state_acl_json()`da marketing rolini kerakli kalitlar ro'yxatiga toraytirish kerak. Bu marketing.html ishiga ham ta'sir qiladi.
  - Alohida, direktor ruxsati bilan qilinadi. Tavsiya: shu ishdan keyin darhol.

## 11. Sinov va chiqarish

- **Edge funksiyalar:** Deno + soxta Supabase va soxta Anthropic server.
  - Rollar va ruxsatlar (direktor, mobilograf, boshqa marketing, o'qituvchi → 403).
  - Holat o'tishlari, Drive havola tekshiruvi.
  - Oylik hisobi (ism + 'Mobilograf' birlashuvi, filial ulushlari, avans/oylik).
  - Limit, `ai_usage`, bo'laklab yozish, sana qoidalari.
- **Panellar:** Playwright, soxta ma'lumot.
  - Direktor oqimi: buyurtma → tahlil → yozish → tahrir → tasdiq → tekshiruv → qabul/qaytarish → joylandi.
  - Mobilograf oqimi (telefon o'lchamida).
  - Avans formasida mobilograf bor; to'lov mobilograf oylik tabida ko'rinadi.
- **Chiqarish:**
  - prod ma'lumotlari zaxirasi (`newActionPayrollDemoV1`, `newActionFinanceMockV1`, `newActionDirectorSharedV1` nusxasi);
  - edge funksiyalarni deploy qilish → panellar → Vercel READY → direktorga hisobot.
  - Orqaga qaytarish: commit'ni bekor qilish. Yangi kalit va funksiyalar boshqa narsaga ta'sir qilmaydi.
- Haqiqiy AI chaqiruvi bu muhitdan sinalmaydi (supabase.co'ga yo'l yo'q). Birinchi haqiqiy sinovni direktor qiladi.

## 12. Bajaruvchiga qoldirilgan

- Tab va kartalarning aniq dizayni (mavjud Marketing uslubida).
- AI prompt matni va senariy maydonlarining aniq JSON sxemasi.
- Bir nechta mobilograf bo'lsa (hozir bitta): senariy kartasida "kimga" tanlovi, standart — birinchi faol mobilograf.

## 13. Bajaruvchi tekshiruvidan keyin qabul qilingan qarorlar

- **Marketing menejer (marketing.html) bu oqimda qatnashmaydi**: markazda marketing menejer yo'q, rejani direktor yuritadi. `marketing.html` rejaga tegmaydi.
- **Oylik qoldig'i (mening qarorim):**
  - Direktor va menejer dialoglari hozirgidek filial bo'yicha hisoblaydi. Filial A'dan berilgan avans A ulushi qoldig'ini kamaytiradi va A ulushidan oshmasligi kerak.
  - Direktor avans berganda filialni tanlaydi (standart: qoldig'i eng ko'p filial).
  - Mobilograf panelida jami = filial ulushlari yig'indisi, avans va to'lovlar barcha filiallar bo'yicha qo'shiladi. Shuning uchun ikkala tomondagi raqamlar bir xil bo'ladi.
- **Ulushlar belgilanmagan oyda** avans ham bloklanadi (mavjud marketing xarajati qoidasidagidek).
- **Yangi to'lov yozuvlari:** `payrollWorkerId` (registry id) ham saqlanadi. Ism keyin o'zgarsa ham pul yo'qolmaydi.
- **Eski `'Mobilograf'` yozuvlari:** hozirgi mobilografga birlashtiriladi (hozirgacha bitta mobilograf). Registrda ishga kirgan sana bo'lsa, undan oldingi yozuvlar qo'shilmaydi.
- **Reja keyingi hafta uchun (direktor qarori):**
  - Dushanba yozilgan reja `weekStart` = keyingi dushanba.
  - Joylash keyingi haftaning dushanbasidan yakshanbasigacha tekis taqsimlanadi.
  - `dueDate` joriy haftaning payshanbasidan shanbasigacha (joylashdan kamida 2 kun oldin).
  - Dushanba eslatmasi: keyingi hafta uchun reja bo'lmasa chiqadi.
- **Video soni butun markaz uchun** (javob kelmadi, taklif qilingan standart): AI ikkala filial talabi va bo'sh joylarini ko'rib, har senariyga filial yozadi.
