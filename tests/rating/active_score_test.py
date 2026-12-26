"""O'qituvchi reytingi «Faol o'quvchilar» jadvali 3 panelda bir xil. python3 tests/rating/active_score_test.py"""
import os,re,subprocess,json,sys
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
W=[(0,0,0),(1,5,5),(6,8,6),(9,10,7),(11,12,8),(13,14,9),(15,16,10),(17,18,11),(19,20,12),(21,22,13),(23,25,14),(26,30,15),(31,35,16),(36,40,17),(41,45,18),(46,50,19),(51,120,20)]
want=[p for a,b,p in W for _ in range(a,b+1)];bad=0
for f in('director','manager','admin'):
    s=open(f'{R}/{f}.html',encoding='utf8').read();m=re.findall(r'const ACT_TB=.*?\n function activeScore\(count\)\{.*?\n',s,re.S);assert len(m)==1
    got=json.loads(subprocess.check_output(['node','-e',m[0]+';console.log(JSON.stringify([...Array(121).keys()].map(activeScore)))']))
    t='; '.join(f'{a}–{b} → {p}' for a,b,p in W[1:-1])+'; 51+ → 20 ball.';ok=got==want and s.count(t)==1;bad+=not ok;print('OK  ' if ok else 'XATO',f)
sys.exit(bad>0)
