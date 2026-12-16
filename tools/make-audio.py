#!/usr/bin/env python3
"""So'zlar uchun audio (mp3) yaratadi: audio/w/<til>/<hash>.mp3 (bepul edge-tts).
Ishlatish:  pip install edge-tts && python3 tools/make-audio.py [en ru tr]
Mavjud fayllar o'tkazib yuboriladi (qayta ishga tushirish xavfsiz)."""
import asyncio,json,os,sys
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC={'en':('wl-data.js','en-GB-SoniaNeural'),'ru':('slovar.html','ru-RU-SvetlanaNeural'),'tr':('sozluk.html','tr-TR-EmelNeural')}
def fnv(t):
    b=t.encode('utf-8');h=0x811c9dc5
    for x in b:h^=x;h=(h*16777619)&0xFFFFFFFF
    return '%08x%s'%(h,format(len(b),'x'))
def words(fn):
    s=open(os.path.join(R,fn),encoding='utf-8').read();i=s.index('window.WL=')+10
    d,_=json.JSONDecoder().raw_decode(s[i:]);return sorted({r[3] for r in d if r[3] and str(r[3]).strip()})
async def main(langs):
    import edge_tts
    sem=asyncio.Semaphore(6)
    async def one(lang,voice,t,path):
        async with sem:
            for k in range(4):
                try:
                    await edge_tts.Communicate(t,voice,rate='-8%').save(path);return True
                except Exception as e:
                    await asyncio.sleep(1+k*2)
            print('XATO:',lang,t);return False
    for lang in langs:
        fn,voice=SRC[lang];ws=words(fn);out=os.path.join(R,'audio','w',lang);os.makedirs(out,exist_ok=True)
        todo=[(t,os.path.join(out,fnv(t)+'.mp3')) for t in ws];todo=[(t,p) for t,p in todo if not os.path.exists(p)]
        print(lang,len(ws),'so\'z,',len(todo),'ta yangi');
        res=await asyncio.gather(*[one(lang,voice,t,p) for t,p in todo])
        print(lang,'tayyor:',sum(res),'xato:',len(res)-sum(res))
if __name__=='__main__':
    asyncio.run(main(sys.argv[1:] or ['en','ru','tr']))
