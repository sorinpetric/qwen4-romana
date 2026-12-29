"""ETAPA 3, pasul 1: Qwen noteaza de la 1 la 5 cat de firesc suna romana din conversatiile OpenLLM-Ro curate
(multe sunt traduceri automate). Pastram doar notele de 5. Se poate opri si relua: sare peste ce e deja notat.
Iesire: etapa3/note_openllm.jsonl  {"i": indexul din curate.jsonl, "nota": 1-5}"""
import json,os,random,re,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H)
import server3 as S
N=int(sys.argv[1]) if len(sys.argv)>1 else 8000
C=[json.loads(l) for l in open(H+'/openllm-ro/curate.jsonl',encoding='utf-8')]
# esantion echilibrat: oasst si norobots sunt conversatii scrise de oameni; dolly are multe intrebari pe un text
idx={}
for i,c in enumerate(C):idx.setdefault(c['sursa'],[]).append(i)
cota={'ro_sft_norobots':0.375,'ro_sft_oasst':0.3125,'ro_sft_dolly':0.3125};alese=[]
for s,L in idx.items():random.Random(31).shuffle(L);alese+=L[:int(N*cota[s])]
OUT=H+'/etapa3/note_openllm.jsonl'
fac={json.loads(l)['i'] for l in open(OUT)} if os.path.exists(OUT) else set()
alese=[i for i in alese if i not in fac]
CER=('Mai jos e un răspuns scris în limba română. Notează de la 1 la 5 cât de firească și corectă e limba română din el.\n'
'5 = scris natural, ca de un vorbitor nativ atent; 3 = se înțelege, dar are formulări stângace sau urme de traducere din engleză; '
'1 = traducere automată greoaie sau greșeli multe. Nu judeca subiectul, doar limba. Răspunde doar cu o cifră.\n\nRăspunsul:\n')
def nota(i):
    a=C[i]['messages'][-1]['content'][:3000]
    try:x=S.ask([{'role':'user','content':CER+a}],0.0,4)['message'].get('content') or ''
    except Exception:return None
    m=re.search(r'[1-5]',x);return {'i':i,'nota':int(m.group(0))} if m else None
print(f'de notat {len(alese)} (deja notate {len(fac)})',flush=True)
opreste=S.porneste('note3')
try:
    with ThreadPoolExecutor(16) as e,open(OUT,'a') as o:
        k=0
        for f in as_completed([e.submit(nota,i) for i in alese]):
            r=f.result();k+=1
            if r:o.write(json.dumps(r)+'\n');o.flush()
            if k%500==0:print(f'notate {k}/{len(alese)}',flush=True)
finally:opreste()
from collections import Counter
print('GATA note',dict(Counter(json.loads(l)['nota'] for l in open(OUT))),flush=True)
