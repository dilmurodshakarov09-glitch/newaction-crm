// student.html yozma javob tekshiruvi (okFill): mazmunan to'g'ri javob o'tadi, xato javob o'tmaydi. node tests/student/answer_check_test.js
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, '../../student.html'), 'utf8').split('\n');
const L = ['const nz=', 'const nzc=', 'const nzs=', 'const mkSet='].map(p => src.find(l => l.startsWith(p)));
const a = src.findIndex(l => l.startsWith('const okStrict=')), z = src.findIndex(l => l.startsWith('const okFill='));
const ok = new Function(L.join('\n') + '\n' + src.slice(a, z + 1).join('\n') + ';return okFill')();
let bad = 0, n = 0; const T = (want, q, k, v, free, x) => { n++; const r = ok(Object.assign({ q, a: [].concat(k) }, x), v, free); if (r !== want) { bad++; console.log('FAIL', want ? 'o‘tishi kerak' : 'o‘tmasligi kerak', '|', q, '|', v); } };
const live = 'Where do the Yanomami live? ______________', bow = "What does Toin's father teach him to use? ______________";
// Reading/Listening: to'liq gap, artikl, son
T(true, live, ['in the Brazilian rainforest', 'rainforest', 'Brazil'], 'They live in Brazilian rainforest', true);
T(true, bow, 'a bow and arrow', 'Teaches Toin to use a bow and arrow', true);
T(true, 'What subject do both brothers study?', ['IT', 'I.T.'], 'They study IT', true); T(true, 'Job ___', 'doctor', 'A doctor.', true);
T(true, 'When? ___', '3,500 years ago', '3.500 years ago', true); T(true, 'When? ___', '80 AD', '80Ad', true); T(true, 'Time ___', '7:30', '7.30', true);
T(false, live, 'in the Brazilian rainforest', 'They do not live in the Brazilian rainforest', true);
T(false, live, 'in the Brazilian rainforest', 'in the Brazilian rainforest and in Africa', true);
T(false, live, 'in the Brazilian rainforest', 'They live in Brasilian rainforest', true); T(false, live, 'rainforest', 'They live', true); T(false, live, 'rainforest', '  ', true);
T(false, 'Is the car red or blue?', 'red', 'red blue', true); T(false, 'Which robots can move? ___', ['A and C', 'A, C', 'both A and C'], 'C', true); T(false, 'Which robot knows? ___', ['C'], 'A, C', true);
T(false, 'What did the bus hit? ___', 'the bus stop', 'What did the bus hit?', true); T(false, 'Year ___', '1890', '1990', true); T(false, 'Year ___', '1890', '1890 1990', true);
// Exercises: harf, qisqartma, to'liq gap; artikl va so'z muhim
T(true, '(1)', 'Because of', 'because of'); T(true, '(2)', "didn't end", 'did not end'); T(true, '5. 54%', 'fifty-four percent', 'Fifty- four percent');
T(true, '2. Emma isn’t sure. → Emma ___ .', 'may have read this book', 'Emma may have read this book.');
T(false, '2. Emma isn’t sure. → Emma ___ .', 'may have read this book', 'Emma must have read this book.'); T(false, 'It is ___ car.', 'the', 'a'); T(false, '(1)', 'a doctor', 'doctor');
T(false, '(1)', 'wanted', 'wnted'); T(false, 'Yes, ___', 'it is', "it's"); T(false, '(7)', "am not trying", "amn't trying"); T(false, '(1)', 'its', "it's"); T(false, '(1)', 'we are', 'were');
// tinish belgisi va bosh harf mashqlari qat'iy
T(false, 'q', "Tina doesn't like swimming.", "tina doesn't like swimming.", false, { x: 1 }); T(false, 'q', 'Sam goes.', 'Sam goes', false, { x: 1 }); T(true, 'q', 'Sam goes.', 'Sam goes.', false, { x: 1 });
T(true, 'q', [], 'Peter is slim', false, { kw: ['^Peter is slim\\.?$'] });
console.log(`${n - bad}/${n} o'tdi`); process.exit(bad ? 1 : 0);
