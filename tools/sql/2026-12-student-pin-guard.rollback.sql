-- 2026-12-student-pin-guard.sql ni qaytarish (CRM'dagi parollar joyida qoladi). Edge set-student-pin eski versiyasini ham qayta deploy qiling.
drop trigger if exists st_pin_guard on app_private.app_state_store;
drop function if exists app_private.st_pin_guard();
drop function if exists public.student_pin_set(text,text,text);
drop table if exists app_private.student_pins;
