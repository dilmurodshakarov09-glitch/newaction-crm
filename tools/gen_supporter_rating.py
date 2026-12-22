#!/usr/bin/env python3
"""supporter.html ichidagi window.NaRating — teacher.html dagi modulning aynan nusxasi (2026-12-22).
Ikkalasi ham hisoblamaydi: direktor/menejer/admin yozgan tayyor nusxani (newActionStaffRatingPubV1) ko'rsatadi,
chunki o'qituvchi va supporter rollari lid, to'lov va jarima ma'lumotlarini o'qiy olmaydi.
teacher.html dagi modul o'zgarsa: python3 tools/gen_supporter_rating.py, so'ng tests/rating/run.sh."""
import os
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
MARK = 'window.NaRating=(function(){'


def block(t):
    i = t.index(MARK)
    a = t.rindex('<script>', 0, i)
    return a, t.index('</script>', i) + len('</script>')


def main():
    t = open(os.path.join(ROOT, 'teacher.html'), encoding='utf-8').read()
    a, b = block(t)
    mod = t[a:b]
    p = os.path.join(ROOT, 'supporter.html')
    s = open(p, encoding='utf-8').read()
    c, d = block(s)
    if s[c:d] != mod:
        s = s[:c] + mod + s[d:]
        open(p, 'w', encoding='utf-8').write(s)
    print('supporter.html NaRating =', len(mod), 'belgi (teacher.html nusxasi)')


if __name__ == '__main__':
    main()
