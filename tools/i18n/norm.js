// umumiy bo'lish qoidasi (runtime bilan bir xil bo'lishi shart)
const L='A-Za-zА-Яа-яЁёЎўҚқҒғҲҳÀ-ɏ‘’ʻ\'';
const SPLIT=/(\s·\s|\s—\s|(?<=[.!?…:;])\s+|\s→\s|\n)/;
const EDGE=new RegExp(`^([^A-Za-zА-Яа-яЁёЎўҚқҒғҲҳ‘]*)([\\s\\S]*?)([^${L}]*)$`);
module.exports={SPLIT,EDGE};
