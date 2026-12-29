"""ETAPA 3, pasul 2: alege texte romanesti scrise de oameni din fineweb2 (filtrat de comunitatea OpenLLM-Ro).
Pastreaza doar textele care trec de acelasi corector ca datele generate, cu diacritice, de lungime medie,
fara Wikipedia (o avem deja), fara pariuri, reclame sau continut pentru adulti. Iesire: etapa3/fineweb.jsonl {"text":...}
Rulare: venv/bin/python -I date/fineweb3.py [cate]"""
import glob,json,os,random,re,sys,unicodedata
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.dirname(H))
import corector as C
s=open(H+'/genereaza2.py').read();exec(s[s.index('SUF='):s.index('def curat')])
import pyarrow.parquet as pq
N=int(sys.argv[1]) if len(sys.argv)>1 else 1500
NU=re.compile(r'pariu|cazino|casino|bonus|erotic|sex|escort|pastil|credit rapid|împrumut rapid|horoscop|reduceri|cumpără acum|livrare gratuit',re.I)
def bun(r):
    t=unicodedata.normalize('NFC',r['text']).strip()
    if 'wikipedia.org' in (r['url'] or '') or NU.search((r['topic'] or '')+' '+(r['subtopic'] or '')+' '+t[:3000]):return None
    try:
        if int(r['int_score'])<2:return None
    except Exception:return None
    w=len(t.split())
    if not 150<=w<=1100:return None
    lit=sum(ch.isalpha() for ch in t);dia=sum(ch in 'ăâîșțĂÂÎȘȚ' for ch in t)
    if lit==0 or dia/lit<0.025:return None                     # texte fara diacritice
    if t.count('\n')>w/6 or re.search(r'https?://|www\.|@|\|',t):return None   # liste, meniuri, tabele, linkuri
    rz=C.verifica(t)
    if rz['sedila'] or greseli(rz):return None
    return t
fis=sorted(glob.glob(H+'/fineweb2-ro-llm/data/*.parquet'));grupuri=[(f,g) for f in fis for g in range(pq.ParquetFile(f).num_row_groups)]
random.Random(41).shuffle(grupuri);out=[];vazute=0
for f,g in grupuri:
    rows=pq.ParquetFile(f).read_row_group(g,columns=['text','url','int_score','topic','subtopic']).to_pylist();random.Random(g).shuffle(rows)
    for r in rows[:400]:
        vazute+=1;t=bun(r)
        if t:out.append({'text':t})
    print(f'vazute {vazute}, pastrate {len(out)}',flush=True)
    if len(out)>=N:break
out=out[:N]
open(H+'/etapa3/fineweb.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in out)+'\n')
print('GATA fineweb',len(out),flush=True)
