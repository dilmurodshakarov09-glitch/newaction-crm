#!/usr/bin/env python3
"""tools/rent-module.js ni director.html, manager.html va admin.html ichiga bir xil nusxada joylaydi
(NA-RENT-BEGIN / NA-RENT-END belgilari orasiga). Birinchi ishga tushirishda eski "Ijarani tasdiqlash"
kodini olib tashlaydi va moduldan foydalanishni ulaydi; keyingi ishga tushirishlarda faqat nusxani yangilaydi.
Ishlatish:  python3 tools/gen_rent_module.py
"""
import os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = open(os.path.join(ROOT, 'tools', 'rent-module.js'), encoding='utf-8').read().strip()
assert '</script' not in SRC.lower(), 'modul ichida </script bo‘lmasin'
BEGIN, END = '/*NA-RENT-BEGIN*/', '/*NA-RENT-END*/'
BLOCK = '<script>' + BEGIN + '\n' + SRC + '\n' + END + '</script>'

OLD_KEYS = "['newActionFinanceMockV1','newActionPayrollDemoV1','newActionDirectorSharedV1'].includes(event.key)"
NEW_KEYS = "['newActionFinanceMockV1','newActionPayrollDemoV1','newActionDirectorSharedV1','newActionRentPlanV1','newActionRentV1'].includes(event.key)"


def cut(s, start_marker, end_marker, what, include_end=True):
    i = s.index(start_marker)
    j = s.index(end_marker, i) + (len(end_marker) if include_end else 0)
    return s[:i] + s[j:]


def migrate_old(s, f):
    # eski ijara kodi (faqat manager/director)
    if "e.target.id==='rent-form'" in s:
        s = cut(s, "\n  if(e.target.id==='rent-form'){", "toast('Ijara summasi tasdiqlandi.')}", 'submit')
        s = cut(s, "\n  const r=e.target.closest('[data-rent-del]');", "toast('Ijara tasdig‘i bekor qilindi.')}", 'click')
        s = cut(s, "\n window.NewActionRent={html(o){", "${strip}${act}`}};", 'html')
        old = "e.target.matches('[data-adj-money],[data-rent-money]')"
        assert s.count(old) == 1, f
        s = s.replace(old, "e.target.matches('[data-adj-money]')")
    return s


def main():
    for f in ('manager', 'director', 'admin'):
        p = os.path.join(ROOT, f + '.html')
        s = open(p, encoding='utf-8').read()
        if BEGIN in s:
            i = s.index('<script>' + BEGIN)
            j = s.index(END, i) + len(END) + len('</script>')
            s = s[:i] + BLOCK + s[j:]
        else:
            if f != 'admin':
                s = migrate_old(s, f)
                anchor = "})();\n</script><style>.sx2-note-add{"
                assert s.count(anchor) == 1, (f, 'anchor')
                s = s.replace(anchor, "})();\n</script>" + BLOCK + "<style>.sx2-note-add{")
            else:
                hook_old = "'<tr><td colspan=\"4\">Boshqa xodim yozuvi yo‘q</td></tr>'}</tbody></table></div></div>`;"
                hook_new = ("'<tr><td colspan=\"4\">Boshqa xodim yozuvi yo‘q</td></tr>'}</tbody></table></div>"
                            "${(window.NewActionRent&&window.NewActionRent.html({m,start,year:period==='year',branch:branch(),"
                            "others:others.reduce((n,r)=>n+accountFor(r).total,0),money}))||''}</div>`;")
                assert s.count(hook_old) == 1, (f, 'hook')
                s = s.replace(hook_old, hook_new)
                anchor = '<script>document.dispatchEvent(new Event("manager-leads-ready"));</script>'
                assert s.count(anchor) == 1, (f, 'anchor')
                s = s.replace(anchor, BLOCK + anchor)
            assert s.count(OLD_KEYS) == 1, (f, 'keys')
            s = s.replace(OLD_KEYS, NEW_KEYS)
        open(p, 'w', encoding='utf-8').write(s)
        print('OK', f)


main()
