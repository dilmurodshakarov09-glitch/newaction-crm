"""Haqiqiy bazadagi hajmga teng SOXTA ma'lumot (2026-12-26 o'lchovi: 91 guruh, 460 o'quvchi, 468 yozilish, 4 028 hodisa ≈ 1,6 mln belgi).
Ismlar va raqamlar to'qima. SCALE=2 — ikki baravar ko'p hodisa."""
import datetime as D, os, random, uuid
R = random.Random(7)
SCALE = float(os.environ.get('SCALE', 1))
U = lambda: str(uuid.UUID(int=R.getrandbits(128), version=4))
T = D.date.today()
A, B = '21-mikrorayon', '26-mikrorayon'
LV = ['Beginner', 'Elementary', 'Pre-Intermediate', 'Intermediate']
FN = 'Aziza Bobur Dilnoza Eldor Farida Gulnora Hasan Iroda Jamila Kamron Laylo Malika Nodir Oybek Parvina Rustam Sevara Temur Umida Zafar'.split()
LN = 'Karimova Yusupov Rahimova Allambergenov Saparova Tursunov Ismoilova Qodirov Matyakubova Jumaniyozov'.split()
iso = lambda d, i: f'{d}T{(6 + i % 10):02d}:{i % 60:02d}:{i * 7 % 60:02d}.{i * 13 % 1000:03d}Z'
START = T - D.timedelta(days=14)


def build():
    staff = [{'id': 'dddddddd', 'name': 'Sinov Direktor', 'role': 'Direktor', 'position': 'Direktor', 'branch': 'Markaz'},
             {'id': 'ffffffff', 'name': 'Sinov Menejer', 'role': 'Filial menejeri', 'position': 'Filial menejeri', 'branch': B},
             {'id': '99999999', 'name': 'Sinov Admin', 'role': 'Administrator', 'position': 'Administrator', 'branch': A}]
    dirs = ['Ingliz tili'] * 53 + ['Turk tili'] * 15 + ['Rus tili'] * 13 + ['Kids'] * 10
    tch = []
    for i in range(24):
        tch.append({'id': f'{0xa0000000 + i:08x}', 'name': f'Ustoz {FN[i % 20]} {LN[i % 10]}', 'role': 'O‘qituvchi', 'position': 'O‘qituvchi', 'branch': A if i % 2 else B, 'directions': [['Ingliz tili', 'Ingliz tili', 'Turk tili', 'Rus tili', 'Kids', 'Ingliz tili'][i // 2 % 6]]})
    for i in range(6): staff.append({'id': f'{0xc0000000 + i:08x}', 'name': f'Yordamchi {FN[i]}', 'role': 'Supporter', 'position': 'Supporter', 'branch': A if i % 2 else B})
    staff += tch
    for i, s in enumerate(staff): s.update(phone=f'+99890{1000000 + i}', status='Faol', v=1, startDate='2026-09-01', birth='1998-05-04')
    groups = []
    for i in range(91):
        d = dirs[i]; br = A if i % 2 else B
        t = R.choice([x for x in tch if x['branch'] == br and x['directions'][0] == d] or [x for x in tch if x['branch'] == br])
        odd = i % 4 < 2
        g = {'name': f'{"A" if br == A else "B"} {100 + i}', 'days': ['mon', 'wed', 'fri'] if odd else ['tue', 'thu', 'sat'], 'time': f'{9 + i % 10:02d}:00', 'room': str(1 + i % 8), 'price': 480000, 'branch': br,
             'course': LV[i % 4] if d == 'Ingliz tili' else 'Go Getter 1' if d == 'Kids' else d + ' A1', 'status': 'Faol' if i < 88 else 'Arxiv', 'endDate': str(T + D.timedelta(days=150)), 'teacher': t['name'], 'teacherId': t['id'],
             'capacity': 12, 'duration': 90, 'direction': d, 'startDate': str(START), 'createdAt': iso(START, i), 'students': 0, 'exams': [], 'part': 1, 'module': 1 + i % 10,
             'skills': {str(m): ['Grammar', 'Exercises', 'Speaking', 'Listening', 'Reading', 'Writing'] for m in range(1, 1 + i % 5)}}
        if d != 'Ingliz tili': g.update(klevel=0, kmod=1, book='Go Getter' if d == 'Kids' else d)
        groups.append(g)
    people, enr, ev = [], [], []
    src = ['Instagram', 'Telegram', 'Telefon', 'Tavsiya', 'Walked by']
    def e(t, d, i, **k): ev.append({'id': U(), 'type': t, 'at': iso(d, i), 'date': str(d), 'actor': R.choice(staff)['name'], **k})
    for i in range(460):
        g = groups[i % 88]; p = {'id': U(), 'name': f'{FN[i % 20]} {LN[i // 20 % 10]}{i}', 'phone': f'+998 90 {100 + i // 100} {i // 100:02d} {i % 100:02d}', 'phone2': '', 'pin': f'{1000 + i}', 'note': '', 'directions': [g['direction']]}
        if i % 3 == 0: p['source'] = src[i % 5]
        if i in (3, 9): p['photo'] = 'data:image/jpeg;base64,' + ''.join(R.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/') for _ in range(18000))
        people.append(p)
        st = 'Muzlatilgan' if i % 10 == 7 else 'Arxiv' if i % 12 == 5 else 'Sinov' if i % 115 == 1 else 'Faol'
        en = {'id': U(), 'group': g['name'], 'joined': str(START), 'status': st, 'personId': p['id'], 'balance': 0, 'marks': {}, 'points': 0, 'activatedAt': str(START)}
        if st == 'Muzlatilgan': en.update(previousStatus='Faol', freeze={'from': str(T - D.timedelta(days=5)), 'to': str(T + D.timedelta(days=20)), 'reason': 'Oilaviy sabab', 'at': iso(T - D.timedelta(days=5), i)})
        if st == 'Arxiv': en['left'] = str(T - D.timedelta(days=3))
        enr.append(en); c = {'group': g['name'], 'personId': p['id'], 'enrollmentId': en['id']}
        e('entry', START, i, text='Guruhga qo‘shildi: ' + g['name'], name=p['name'], teacher=g['teacher'], branch=g['branch'], **c)
        wd = {'mon': 0, 'tue': 1, 'wed': 2, 'thu': 3, 'fri': 4, 'sat': 5}
        for k in range(14):
            d = START + D.timedelta(days=k)
            if d.weekday() in [wd[x] for x in g['days']] and st in ('Faol', 'Arxiv') and d < T:
                m = R.choice(['present'] * 8 + ['absent', 'late']); en['marks'][str(d)] = m
                e('attendance', d, i, text={'present': 'Keldi', 'absent': 'Kelmadi', 'late': 'Kechikdi'}[m] + f' · {d}', lessonDate=str(d), **c)
        for k in range(2): e('person-edit', START + D.timedelta(days=k), i, text='O‘quvchi ma’lumotlari yangilandi: telefon, ism', personId=p['id'])
        if i % 5 == 0: e('note', START + D.timedelta(days=i % 13), i, text='Ota-onasi bilan gaplashildi', group=g['name'], personId=p['id'])
        if st == 'Muzlatilgan': e('freeze', T - D.timedelta(days=5), i, text='Muzlatildi: oilaviy sabab', **c)
        if st == 'Arxiv': e('exit', T - D.timedelta(days=3), i, text='Guruhdan chiqdi', reason='Vaqti to‘g‘ri kelmadi', name=p['name'], teacher=g['teacher'], branch=g['branch'], **c)
    for i, g in enumerate(groups):
        g['students'] = sum(x['group'] == g['name'] and x['status'] == 'Faol' for x in enr)
        e('group-create', START, i, text='Guruh ochildi', group=g['name'])
        for k in range(3): e('group-module', START + D.timedelta(days=k * 3), i, group=g['name'], text=f'Dars mavzusi: {k + 1} a/b', topic=f'{k + 1} a/b', lessonDate=str(START + D.timedelta(days=k * 3)))
    pays = []
    for i in range(74):
        en = enr[i * 5]; g = next(x for x in groups if x['name'] == en['group']); d = START + D.timedelta(days=i % 13)
        pays.append({'id': U(), 'date': str(d), 'at': iso(d, i), 'amount': 480000, 'method': ['Naqd', 'Karta', 'Click'][i % 3], 'purpose': 'Kurs', 'branch': g['branch'], 'group': g['name'], 'student': people[i * 5]['name'], 'personId': en['personId'], 'enrollmentId': en['id'], 'by': 'Sinov Admin', 'v2': 1, 'alloc': {'course': 480000, 'extra': [], 'credit': 0}, 'note': ''})
        en['balance'] = 0; e('payment', d, i, text='To‘lov: 480 000 so‘m', group=g['name'], branch=g['branch'], personId=en['personId'], enrollmentId=en['id'])
    n = int((4028 * SCALE) - len(ev))
    for i in range(max(0, n)):
        en = enr[i % 460]; e('person-edit', START + D.timedelta(days=i % 13), i, text='O‘quvchi ma’lumotlari yangilandi: telefon, ism', personId=en['personId'])
    ev.sort(key=lambda x: x['at'])
    exp = [{'id': U(), 'date': str(START + D.timedelta(days=i % 13)), 'category': ['Ijara', 'Kommunal', 'Marketing', 'Xo‘jalik'][i % 4], 'amount': 250000 + i * 1000, 'branch': A if i % 2 else B, 'note': 'Sinov xarajati ' * 6, 'by': 'Sinov Direktor'} for i in range(26)]
    leads = [{'id': 100 + i, 'name': f'Lid {FN[i % 20]} {i}', 'phone': f'+998 91 {i:03d} 00 {i % 100:02d}', 'phone2': '', 'source': src[i % 5], 'status': 'Lidda', 'stage': 0, 'group': ['new', 'test', 'later'][i % 3], 'teacher': '', 'created': str(START + D.timedelta(days=i % 13)), 'branch': A if i % 2 else B, 'course': 'Ingliz tili', 'createdAt': iso(START + D.timedelta(days=i % 13), i), 'date': str(START + D.timedelta(days=i % 13)), 'creator': 'Sinov Admin', 'history': [], 'comments': [{'text': 'Qo‘ng‘iroq qilindi', 'at': iso(START, i)}]} for i in range(90)]
    att = {'seed': 1, 'history': [], 'schedules': {}, 'records': {}}
    for s in staff[3:]:
        att['schedules'][s['id']] = {'days': [1, 2, 3, 4, 5, 6], 'shifts': [{'from': '09:00', 'to': '18:00'}], 'from': '09:00', 'to': '18:00'}
        for k in range(8):
            d = START + D.timedelta(days=k); att['records'][f'{s["id"]}|{d}'] = {'staffId': s['id'], 'date': str(d), 'shifts': [{'in': '08:55', 'out': '18:02', 'status': 'present', 'by': 'Sinov Admin', 'at': iso(d, k), 'note': '', 'late': 0}], 'status': 'present'}
    eng = [x for x in enr if next(g for g in groups if g['name'] == x['group'])['direction'] == 'Ingliz tili'][:66]
    stu = {'u': {x['personId']: {'attempts': [{'id': U(), 'group': x['group'], 'module': 1 + k // 6, 'sec': ['Grammar 1', 'Exercises 1', 'Speaking 1', 'Listening 1', 'Reading 1', 'Writing 1'][k % 6], 'score': 5 + k % 5, 'max': 10, 'at': iso(START + D.timedelta(days=k % 13), k), 'date': str(START + D.timedelta(days=k % 13)), 'month': str(T)[:7], 'first': k < 20, 'ans': ['javob %d' % q for q in range(18)]} for k in range(18)], 'streak': 3, 'last': str(T)} for x in eng}}
    works = {'v10': 1, 'seeded': {}, 'items': [{'id': U(), 'personId': eng[i % 66]['personId'], 'group': eng[i % 66]['group'], 'module': 1 + i % 3, 'sec': 'Writing 1', 'at': iso(START + D.timedelta(days=i % 13), i), 'text': 'My family is very important to me because we always help each other. ' * 30, 'status': 'done' if i % 2 else 'new', 'score': 7} for i in range(123)]}
    hist = [{'at': iso(START, i), 'text': 'Xodim ma’lumoti o‘zgartirildi: lavozim va telefon raqami yangilandi', 'by': 'Sinov Direktor', 'id': U()} for i in range(83)]
    notices = [{'id': U(), 'at': iso(START + D.timedelta(days=i % 13), i), 'title': 'Yangi to‘lov', 'text': 'O‘quvchi to‘lov qildi: 480 000 so‘m', 'branch': A if i % 2 else B, 'to': 'director'} for i in range(187)]
    kids = {'grades': [], 'daily': {x['personId']: {str(START + D.timedelta(days=k)): 20 + k for k in range(0, 12, 3)} for x in enr[270:370]}}
    ledg = {f'C|{x["personId"]}|{x["group"]}|{str(T)[:7]}': {'count': 7 + i % 5} for i, x in enumerate(enr)}
    rooms = [{'id': i, 'name': str(1 + i % 8), 'branch': A if i < 8 else B, 'capacity': 12} for i in range(15)]
    db = {'newActionDirectorSharedV1': {'groups': groups, 'people': people, 'enrollments': enr, 'events': ev, 'marketingShares': {}, 'migs': {}},
          'newActionStaffRegistryV1': {'list': staff, 'history': hist, 'birthDemo': 1}, 'newActionDemoOffV1': 1, 'newActionStudentAppV1': stu, 'newActionStudentWorksV1': works, 'newActionAttendanceV2': att,
          'newActionFinanceMockV1': {'payments': pays, 'expenses': exp, 'debts': [], 'payroll': []}, 'newActionDirectorLeadsDemoV1': {'locks': {}, 'leads': leads, 'deleted': []}, 'newActionNoticesV1': {'items': notices}, 'newActionLedgerEditsV1': ledg, 'newActionKidsV1': kids,
          'newActionStudentOutcomesV1': {'examRating': []}, 'newActionDirectorSettingsDemoV1': {'rooms': rooms, 'courses': [], 'holidays': [], 'branchCourses': {}, 'branchGeo': {}}}
    return db


if __name__ == '__main__':
    import json
    d = build(); s = lambda x: len(json.dumps(x, ensure_ascii=False, separators=(',', ':')))
    for k, v in d.items(): print(k, s(v))
    print('hodisalar', len(d['newActionDirectorSharedV1']['events']), s(d['newActionDirectorSharedV1']['events']))
