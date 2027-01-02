#!/usr/bin/env python3
"""Direktor «Marketing» bo'limini filial menejeri paneliga (manager.html) ko'chiradi.

Dilmurod (2026-12-21): «Marketing bo'limini faqat 21-mikrorayon filial menejeri paneliga ham chiqarib ber. Director dagi barcha
vakolatlarni ber». Shuning uchun manager.html da direktordagi kodning aynan nusxasi turadi (Marketing ko'rinishi, «Videolar va
AI skript», video kutubxona, AI skript yordamchisi, «🗓 Haftalik kontent reja») va u faqat kirgan xodim «Filial menejeri» +
filiali 21-mikrorayon bo'lsa ishga tushadi (boshqa menejerda kod umuman bajarilmaydi, menyuda «Marketing» yo'q).

Asl manba — director.html. Direktor marketing kodi o'zgarsa:
    python3 tools/gen_marketing_manager.py            # manager.html ni yangilaydi
    python3 tools/gen_marketing_manager.py --check    # nusxa eskirgan bo'lsa 1 bilan chiqadi (testlar ishlatadi)
HTMLdagi nusxani qo'lda o'zgartirmang. Server tomoni: ai-content-plan edge `MK_MANAGER_BRANCHES` (shu ro'yxat bilan bir xil).
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(REPO, 'director.html')
DST = os.path.join(REPO, 'manager.html')
BEGIN, END = '<!--NA-MK-MGR-BEGIN-->', '<!--NA-MK-MGR-END-->'
BRANCHES = ['21-mikrorayon']

SCRIPTS = [  # (nom, direktor skriptini topish sharti) — tartib direktordagidek
    ('marketing', lambda a, b: "view.id='view-marketing'" in b and "link.textContent='Marketing'" in b),
    ('videos', lambda a, b: b.startswith("/* Direktor: Marketing bo'limida \"Videolar va AI skript\"")),
    ('library', lambda a, b: b.startswith('/* Direktor: Video kutubxona (marketing bilan bir xil kod) */')),
    ('ai-script', lambda a, b: b.startswith('/* Marketing: AI skript yordamchisi')),
    ('content-plan', lambda a, b: 'id="na-content-plan"' in a),
]
STYLES = [  # (nom, style blokini topish sharti, blokning qaysi qismi)
    ('marketing-view', lambda a, b: b.startswith('.marketing-view{'), None),
    ('marketing-dashboard', lambda a, b: 'id="groups-css"' in a, '#view-marketing,.mk-dialog{'),
    ('videos-btn', lambda a, b: b.startswith('.nav-open-mk{'), None),
    ('library', lambda a, b: b.startswith('.nav-grid{'), None),
    ('ai-script', lambda a, b: b.startswith('.nav-dialog footer .button-primary'), None),
    ('library-dialog', lambda a, b: b.startswith('.nav-lib-dialog{'), None),
    ('content-plan', lambda a, b: 'id="na-content-plan-css"' in a, None),
]

LOADER = r"""<script>/* Marketing bo'limi: direktordagi kod nusxasi (tools/gen_marketing_manager.py). Faqat %(branches)s filial menejeri uchun
   ishga tushadi (Dilmurod, 2026-12-21); boshqa menejerda bu skriptlar bajarilmaydi va menyuda «Marketing» yo'q. */
(function(){var BR=%(json)s,SESS='newActionAuthSessionV1',done=false;
 function nb(s){return String(s==null?'':s).trim().toLowerCase()}
 function sess(){try{return JSON.parse(localStorage.getItem(SESS)||sessionStorage.getItem(SESS)||'null')}catch(e){return null}}
 function ok(){try{var A=window.NewActionStaff;if(!A||!A.panel||A.panel()!=='manager'||!A.find)return false;
  var s=sess(),m=s&&s.staffId?A.find(s.staffId):null;if(!m||m.role!=='Filial menejeri'||(m.status&&m.status!=='Faol')||BR.indexOf(nb(m.branch))<0)return false;
  var c=null;try{c=JSON.parse(localStorage.getItem('newActionCloudUserV1')||'null')}catch(e){}if(c&&c.role&&c.role!=='manager')return false;return true}catch(e){return false}}
 function run(){if(done||!ok())return;done=true;
  [].forEach.call(document.querySelectorAll('script[type="text/na-mk"]'),function(t){var n=document.createElement('script');if(t.getAttribute('data-id'))n.id=t.getAttribute('data-id');n.textContent=t.textContent;document.body.appendChild(n)});
  var a=document.querySelector('nav a[data-view="marketing"]'),st=document.querySelector('nav [data-manager-view="settings"]');
  if(a){a.setAttribute('data-manager-view','marketing');if(st&&st.parentNode===a.parentNode)a.parentNode.insertBefore(a,st);if(location.hash==='#marketing')setTimeout(function(){a.click()},0)}
  document.dispatchEvent(new CustomEvent('na-mk-manager'))}
 window.NAMkManager={allowed:ok,started:function(){return done}};
 run();if(!done){var t=setInterval(function(){run();if(done)clearInterval(t)},1500);document.addEventListener('newaction:staff-changed',run)}
})();</script>"""


def blocks(html, tag):
    return [(m.group(1), m.group(2)) for m in re.finditer(r'<%s([^>]*)>(.*?)</%s>' % (tag, tag), html, re.S)]


def pick(items, rules):
    out = []
    for rule in rules:
        name, test = rule[0], rule[1]
        found = [(a, b) for a, b in items if test(a, b)]
        if len(found) != 1:
            raise SystemExit(f'director.html: «{name}» bloki {len(found)} marta topildi (1 ta bo‘lishi kerak)')
        out.append((rule, found[0]))
    return out


def build():
    src = open(SRC, encoding='utf-8').read()
    css = []
    for (name, _, start), (a, b) in pick(blocks(src, 'style'), STYLES):
        if start:
            i = b.find(start)
            if i < 0:
                raise SystemExit(f'director.html: «{name}» CSS boshi topilmadi')
            b = b[i:]
        if b.count('{') != b.count('}'):
            raise SystemExit(f'director.html: «{name}» CSS qavslari mos emas')
        css.append(f'/* {name} */\n{b.strip()}')
    parts = [BEGIN, '<style id="na-mk-mgr-css">' + '\n'.join(css) + '</style>']
    for (name, _), (a, b) in pick(blocks(src, 'script'), SCRIPTS):
        m = re.search(r'\bid="([^"]+)"', a)
        did = f' data-id="{m.group(1)}"' if m else ''
        parts.append(f'<script type="text/na-mk" data-mk="{name}"{did}>{b}</script>')
    import json
    parts.append(LOADER % {'branches': ', '.join(BRANCHES), 'json': json.dumps(BRANCHES)})
    parts.append(END)
    return '\n'.join(parts)


def apply(dst, block):
    if BEGIN in dst:
        i, j = dst.index(BEGIN), dst.index(END) + len(END)
        return dst[:i] + block + dst[j:]
    k = dst.rindex('</body>')
    return dst[:k] + block + '\n' + dst[k:]


if __name__ == '__main__':
    dst = open(DST, encoding='utf-8').read()
    new = apply(dst, build())
    if '--check' in sys.argv:
        if new != dst:
            print('manager.html: Marketing nusxasi eskirgan — python3 tools/gen_marketing_manager.py')
            sys.exit(1)
        print('manager.html: Marketing nusxasi director.html bilan bir xil')
        sys.exit(0)
    if new != dst:
        open(DST, 'w', encoding='utf-8').write(new)
        print('manager.html yangilandi')
    else:
        print('manager.html o‘zgarmadi')
