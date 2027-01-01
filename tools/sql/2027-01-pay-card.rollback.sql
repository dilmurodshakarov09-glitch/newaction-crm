-- 2027-01-pay-card.sql ni qaytarish: funksiyalar olib tashlanadi (o'quvchida karta bloki chiqmay qoladi), karta va tarix jadvallari saqlanadi.
drop function if exists public.pay_card_my();
drop function if exists public.pay_card_set(text,text,text);
drop function if exists public.pay_cards_get();
notify pgrst, 'reload schema';
