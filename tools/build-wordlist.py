#!/usr/bin/env python3
"""wordlist.html, slovar.html, sozluk.html ni bitta shablondan (tools/wordlist.template.html) yig'adi.
Dizayn/mantiqni shablonda o'zgartiring, so'ng: python3 tools/build-wordlist.py"""
import os
D=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(D)
T=open(os.path.join(D,'wordlist.template.html'),encoding='utf-8').read()
RU=open(os.path.join(D,'slovar-data.html'),encoding='utf-8').read()
CFG={
'wordlist':dict(title='NEW ACTION · Vocabulary',data='<script src="wl-data.js"></script>',cfg="""{sk:'newActionWordlistV1',lvl:['A1','A1+','A2','B1'],lvn:['Beginner','Elementary','Pre-Intermediate','Intermediate'],k:'VOCABULARY PLATFORM',hd:'ENGLISH',nm:'English',ab:'EN',modName:m=>m===0?'Classroom':'Module '+m,vre:/^en/i,vpref:/en-GB/i,vname:/female|google|samantha|daniel|kate/i,vfb:'en-GB',tts:'en'}"""),
'slovar':dict(title='NEW ACTION · Словарь',data=RU,cfg="""(()=>{const a=n=>{const o=[];for(let i=1;i<=n;i++)for(let j=1;j<=4;j++)o.push(i+'.'+j);return o},MC=[[...a(5),'6.1','6.2'],a(4),[...a(3),'4.1','4.2','4.3'],['1.1','1.2','1.3','1.4','2.1','2.2']];return{sk:'newActionSlovarV1',lvl:['A1','A2','B1','B2'],lvn:['Beginner','Elementary','Intermediate','Upper-Intermediate'],k:'RUSSIAN VOCABULARY',hd:'РУССКИЙ',nm:'Russian',ab:'RU',mods:l=>MC[l],modName:m=>'Module '+m,flag:'<span class="fl ru"></span>',vre:/^ru/i,vpref:/ru-RU/i,vname:/female|google|milena|yuri|irina/i,vfb:'ru-RU',tts:'ru'}})()"""),
'sozluk':dict(title='NEW ACTION · Sözlük',data='<script>window.WL=[];</script>',cfg="""(()=>{const o=[];for(let i=1;i<=6;i++)['A','B','C'].forEach(x=>o.push(i+x));return{sk:'newActionSozlukV1',lvl:['A1','A2','B1','B2'],lvn:['Beginner','Elementary','Intermediate','Upper-Intermediate'],k:'TURKISH VOCABULARY',hd:'TÜRKÇE',nm:'Turkish',ab:'TR',mods:l=>o,modName:m=>'Module '+m,flag:'<span class="fl tr"></span>',vre:/^tr/i,vpref:/tr-TR/i,vname:/female|google|yelda|filiz|tolga/i,vfb:'tr-TR',tts:'tr'}})()"""),
}
for name,c in CFG.items():
    s=T.replace('<title>NEW ACTION · Vocabulary</title><!--WLCFG-->','<title>'+c['title']+'</title><script>window.WLCFG='+c['cfg']+';</script>',1)
    a=s.index('<!--WLDATA-->');b=s.index('<!--/WLDATA-->')+len('<!--/WLDATA-->')
    s=s[:a]+c['data']+s[b:]
    open(os.path.join(R,name+'.html'),'w',encoding='utf-8').write(s)
    print('yozildi',name+'.html',len(s))
