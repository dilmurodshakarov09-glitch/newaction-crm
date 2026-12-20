/* Guruh ↔ o'qituvchi bog'lanishi ID bo'yicha (window.NA_TLINK).
 * Guruhda `teacherId` = xodimlar reestridagi (newActionStaffRegistryV1.list) o'qituvchi `id`.
 * `teacher` (ism) faqat ko'rsatish uchun nusxa: reestrda ism o'zgarsa, sync() guruhlardagi ismni ID bo'yicha
 * avtomatik yangilaydi, shuning uchun o'qituvchi guruh/o'quvchilaridan ajralib qolmaydi.
 * Ulanadi: director.html, manager.html, admin.html (<script src="/teacher-link.js">).
 * Server tomoni: tools/sql/2026-12-teacher-id-link.sql (o'qituvchi ruxsati ism YOKI teacherId bo'yicha).
 * Test: python3 tests/teachers/teacher_id_test.py */
(function () {
  'use strict';
  if (window.NA_TLINK) return;
  var RK = 'newActionStaffRegistryV1';
  var BAD = ['Arxiv', 'Nofaol', 'Bo‘shatilgan', 'O‘chirilgan'];
  function reg() { try { return (JSON.parse(localStorage.getItem(RK) || '{}').list) || []; } catch (e) { return []; } }
  function isT(x) { return !!x && /o.qituvchi/i.test(x.role || ''); }
  function nm(s) { return String(s == null ? '' : s).trim(); }
  function active(x) { return BAD.indexOf(x.status) < 0; }
  // ism bo'yicha o'qituvchi: faol va shu filialdagisi afzal
  function byName(list, name, branch) {
    var n = nm(name); if (!n) return null;
    var c = (list || reg()).filter(function (x) { return isT(x) && nm(x.name) === n; });
    if (!c.length) return null;
    var a = c.filter(active), p = a.length ? a : c;
    return p.filter(function (x) { return branch && x.branch === branch; })[0] || p[0];
  }
  function byId(list, id) { if (!id) return null; return (list || reg()).filter(function (x) { return x.id === id; })[0] || null; }
  // guruh saqlanayotganda: tanlangan ismdan teacherId ni yozish
  function stamp(g, list) {
    if (!g || typeof g !== 'object') return g;
    var r = byName(list || reg(), g.teacher, g.branch);
    if (r) g.teacherId = r.id; else delete g.teacherId;
    return g;
  }
  // guruhlar ro'yxatini reestr bilan moslash; o'zgarishlar sonini qaytaradi
  function fix(groups, list) {
    var n = 0; list = list || reg(); if (!Array.isArray(groups) || !list.length) return 0;
    groups.forEach(function (g) {
      if (!g || typeof g !== 'object') return;
      var t = nm(g.teacher);
      if (g.teacherId) {
        var rec = byId(list, g.teacherId);
        if (rec && nm(rec.name) === t) return;                 // mos
        var other = t ? byName(list, t, g.branch) : null;
        if (other) { if (other.id !== g.teacherId) { g.teacherId = other.id; n++; } return; } // guruhga boshqa o'qituvchi tanlangan
        if (rec && nm(rec.name)) { g.teacher = rec.name; n++; } // reestrda ism o'zgargan → guruhdagi ism ham
        return;
      }
      var r = t ? byName(list, t, g.branch) : null;
      if (r) { g.teacherId = r.id; n++; }
    });
    return n;
  }
  // guruh shu o'qituvchinikimi (avval ID, bo'lmasa ism)
  function mine(g, t) {
    if (!g || !t) return false;
    if (g.teacherId) return g.teacherId === t.id;
    return nm(g.teacher) !== '' && nm(g.teacher) === nm(t.name);
  }
  /* ---- Umumiy qoida: bir filial o'qituvchisi boshqa filial ro'yxatlarida ko'rinmaydi ---- */
  function dirsOf(x) { return Array.isArray(x.directions) && x.directions.length ? x.directions : ['Ingliz tili']; }
  // filialning faol o'qituvchilari (yo'nalish berilsa — shu yo'nalishdagilar); branch bo'sh bo'lsa — hammasi
  function teachersFor(branch, direction, list) {
    var b = nm(branch), seen = {};
    return (list || reg()).filter(function (x) {
      if (!isT(x) || !active(x) || !nm(x.name)) return false;
      if (b && nm(x.branch) !== b) return false;
      if (direction && dirsOf(x).indexOf(direction) < 0) return false;
      if (seen[nm(x.name)]) return false; seen[nm(x.name)] = 1; return true;
    }).map(function (x) { return nm(x.name); });
  }
  // ism shu filial o'qituvchisimi (reestrda yo'q nom — ma'lumotdan kelgan bo'lsa qoldiriladi)
  function inBranch(name, branch) {
    var b = nm(branch); if (!b) return true;
    var c = reg().filter(function (x) { return isT(x) && nm(x.name) === nm(name); });
    if (!c.length) return true;
    return c.some(function (x) { return nm(x.branch) === b; });
  }
  function escH(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  // <select> ni filial (+yo'nalish) o'qituvchilari bilan qayta to'ldirish; joriy o'qituvchi boshqa filialdan bo'lsa ham saqlanadi (belgi bilan)
  function fillSelect(sel, o) {
    if (!sel) return; o = o || {};
    var cur = nm(o.current != null ? o.current : sel.value), names = teachersFor(o.branch, o.direction);
    var empty = names.length ? 'O‘qituvchini tanlang' : (o.direction ? 'Bu filialda shu yo‘nalish o‘qituvchisi yo‘q' : 'Bu filialda o‘qituvchi yo‘q');
    var html = '<option value="">' + empty + '</option>' + names.map(function (n) { return '<option value="' + escH(n) + '">' + escH(n) + '</option>'; }).join('');
    if (cur && names.indexOf(cur) < 0) {
      var r = byName(null, cur), why = r && nm(o.branch) && nm(r.branch) !== nm(o.branch) ? ' (boshqa filial: ' + r.branch + ')' : (r ? ' (boshqa yo‘nalish)' : '');
      html += '<option value="' + escH(cur) + '">' + escH(cur + why) + '</option>';
    }
    sel.innerHTML = html; sel.value = cur || '';
  }
  // forma ichidagi o'qituvchi tanlovini forma filiali va yo'nalishi bo'yicha to'ldirish
  function fillForm(form, current) {
    if (!form) return; var sel = form.querySelector('select[name=teacher]'); if (!sel) return;
    var E = form.elements, br = (E.branch && E.branch.value) || sel.getAttribute('data-branch') || '';
    fillSelect(sel, { branch: br, direction: E.direction && E.direction.value, current: current });
  }
  var busy = false;
  function sync() {
    if (busy) return 0;
    var S = window.DirectorStore; if (!S || !S.data || !Array.isArray(S.data.groups) || typeof S.save !== 'function') return 0;
    if (!(window.NA_DEMO_OFF && window.NA_DEMO_OFF())) return 0; // namuna rejimida tegmaymiz
    var list = reg(); if (!list.length) return 0;
    busy = true;
    try {
      var n = fix(S.data.groups, list);
      if (n) { try { S.save(); } catch (e) {} try { document.dispatchEvent(new CustomEvent('director:data-changed')); } catch (e) {} }
      return n;
    } finally { busy = false; }
  }
  window.NA_TLINK = { reg: reg, byName: byName, byId: byId, stamp: stamp, fix: fix, mine: mine, sync: sync,
    teachersFor: teachersFor, inBranch: inBranch, fillSelect: fillSelect, fillForm: fillForm };
  // guruh formasida filial yoki yo'nalish o'zgarsa — o'qituvchi ro'yxati qayta tuziladi
  document.addEventListener('change', function (e) {
    var t = e.target; if (!t || (t.name !== 'branch' && t.name !== 'direction')) return;
    var f = t.form; if (!f || !f.querySelector('select[name=teacher]') || !f.classList.contains('group-create-form')) return;
    fillForm(f);
  });
  function later() { setTimeout(sync, 0); }
  document.addEventListener('newaction:staff-changed', later);
  document.addEventListener('manager:staff-changed', later);
  window.addEventListener('storage', function (e) { if (e.key === RK || e.key === 'newActionDirectorSharedV1') later(); });
  window.addEventListener('load', function () { setTimeout(sync, 1500); setTimeout(sync, 6000); });
  setInterval(sync, 30000);
})();
