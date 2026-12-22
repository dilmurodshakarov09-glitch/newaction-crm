-- DIQQAT: jadvallar (yozilgan xabarlar) o'chirilmaydi, faqat funksiyalar. Xabarlarni o'chirish — alohida, egasi ruxsati bilan.
drop function if exists public.inbox_contacts(), public.inbox_send(uuid,uuid,text,text), public.inbox_reply(uuid,uuid,text), public.inbox_list(timestamptz), public.inbox_open(uuid), public.inbox_unread();
drop function if exists app_private.inbox_people(), app_private.inbox_stu(), app_private.inbox_clean(text), app_private.inbox_limit(uuid);
