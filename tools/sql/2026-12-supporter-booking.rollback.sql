-- Orqaga qaytarish: supporter qabul grafigi funksiyalari olib tashlanadi.
-- Bronlar (`newActionSupBookingsV1` kaliti) o'chirilmaydi: kerak bo'lmasa direktor/DBA qo'lda o'chiradi.
drop function if exists public.student_sup_cancel(text);
drop function if exists public.student_sup_book(text,text,jsonb,text,text,text,text);
drop function if exists public.student_sup_board();
drop function if exists app_private.student_branches(text);
drop function if exists app_private.sup_slots(text,date);
