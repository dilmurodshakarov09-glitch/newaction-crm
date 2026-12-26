// NASync `eq` (ikki qiymat bir xilmi) avvalgi qoida — J(a)===J(b) — bilan doim bir xil javob berishi kerak. Ishga tushirish: node tests/sync/eq_test.js
// 6 panelda ham nusxa bir xil bo'lsin; tezligi: katta bo'limda J dan kamida 5 baravar tez.
const fs = require('fs'), path = require('path'), R = process.env.REPO || path.join(__dirname, '..', '..');
let bad = 0, seed = 11; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648, pick = a => a[Math.floor(rnd() * a.length)];
const prim = () => pick([null, undefined, true, false, 0, -0, 1, 1.5, '', 'a', 'b', '1', 'null', '\ud800', '\\ud800', 'o‘qi', NaN]);
const gen = d => { const x = rnd(); if (d <= 0 || x < .4) return prim(); if (x < .65) return Array.from({ length: Math.floor(rnd() * 4) }, () => gen(d - 1)); const o = {}; for (let i = Math.floor(rnd() * 5); i--;) o[pick(['id', 'a', 'b', 'c', '1', '2', 'toString'])] = gen(d - 1); return o };
const mix = x => Array.isArray(x) ? x.map(mix) : x && typeof x === 'object' ? Object.fromEntries(Object.entries(x).sort(() => rnd() - .5).map(([k, v]) => [k, mix(v)])) : x; // maydonlar tartibi aralash
const mut = x => { if (x && typeof x === 'object') { const k = Object.keys(x); if (k.length && rnd() < .7) { const y = Array.isArray(x) ? x.slice() : { ...x }, i = pick(k); y[i] = mut(y[i]); return y } } return rnd() < .5 ? x : prim() };
const src = [];
for (const f of ['director', 'manager', 'admin', 'teacher', 'supporter', 'marketing']) {
  const t = fs.readFileSync(path.join(R, f + '.html'), 'utf8'), i = t.indexOf(' var J=function C('), j = t.indexOf(' var isObj=function', i), s = t.slice(i, j); src.push(s);
  const { J, eq } = new Function(s + ';return{J:J,eq:eq}')(); let n = 0, same = 0;
  for (let q = 0; q < 60000; q++) { const a = gen(4), b = rnd() < .3 ? gen(4) : rnd() < .5 ? mix(a) : mix(mut(a)), w = J(a) === J(b), g = eq(a, b); if (w) same++; if (w !== g) { n++; if (n < 4) console.log('  FARQ', f, w, g, JSON.stringify(a), JSON.stringify(b)) } }
  console.log((n ? 'FAIL ' : 'OK   ') + f + ': 60000 juftlik (' + same + ' tasi teng), farq ' + n); if (n || same < 5000) bad++;
  if (f === 'director') { const big = Array.from({ length: 5000 }, (_, i) => ({ id: 'e' + i, type: 'attendance', at: '2026-12-01T10:00:00.000Z', group: 'A ' + i % 90, text: 'Keldi '.repeat(20), n: i })), b2 = JSON.parse(JSON.stringify(big));
    const tm = f => { f(big, b2); const t0 = process.hrtime.bigint(); for (let i = 0; i < 5; i++) f(big, b2); return Number(process.hrtime.bigint() - t0) / 5e6 }, o = tm((a, b) => J(a) === J(b)), m = tm(eq); console.log((o > m * 5 ? 'OK   ' : 'FAIL ') + `tezlik: matn bilan ${o.toFixed(1)} ms, hozir ${m.toFixed(1)} ms`); if (o <= m * 5) bad++ }
}
if (new Set(src).size !== 1) { console.log('FAIL nusxalar har xil'); bad++ } else console.log('OK   6 nusxa bir xil');
console.log('\nXATOLAR: ' + bad); process.exit(bad ? 1 : 0);
