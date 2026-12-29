"""ETAPA 4, pasul 1: raspunsuri lungi si firesti la cereri scrise de oameni (OpenLLM-Ro norobots + oasst, fara dolly).
De ce: etapa 3 a invatat din raspunsurile OpenLLM (scurte, traduse, dolly copiaza textul) si din fineweb ca text brut
(fara sfarsit de raspuns) sa raspunda scurt, sa copieze cererea si sa se repete (40 din 200 la test4).
Aici pastram doar CEREREA omului; raspunsul il scrie Qwen de baza, apoi corectorul ii da lista de cuvinte gresite
si Qwen le corecteaza (cel mult 2 runde). Se arunca raspunsurile care se repeta, copiaza cererea sau sunt prea scurte.
Cererile din test4 sunt excluse. Iesire: etapa4/general.jsonl {"messages":[user,assistant]}; se poate relua."""
import json,os,random,re,sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);sys.path.insert(0,H);sys.path.insert(0,R)
import server3 as S,corector as C
s=open(H+'/genereaza2.py').read();exec(s[s.index('SUF='):s.index('def curat')])
N=int(sys.argv[1]) if len(sys.argv)>1 else 2400
os.makedirs(H+'/etapa4',exist_ok=True);OUT=H+'/etapa4/general.jsonl'
CU=[json.loads(l) for l in open(H+'/openllm-ro/curate.jsonl',encoding='utf-8')]
test={json.loads(l)['i'] for l in open(R+'/teste/test4_cereri.jsonl')}
pool=[i for i,c in enumerate(CU) if c['sursa'] in ('ro_sft_norobots','ro_sft_oasst') and len(c['messages'])==2 and i not in test and len(c['messages'][0]['content'].split())>=4]
random.Random(61).shuffle(pool)
fac=[json.loads(l) for l in open(OUT,encoding='utf-8')] if os.path.exists(OUT) else []
inc=set();LOG=H+'/etapa4/general_incercate.txt'
if os.path.exists(LOG):inc={int(x) for x in open(LOG).read().split()}
pool=[i for i in pool if i not in inc]
def tok(x):return re.findall(r'\w+',x.lower())
def repeta(a,k=5):
    t=tok(a);c=Counter(tuple(t[j:j+k]) for j in range(len(t)-k+1));return bool(c) and max(c.values())>=3
def copiaza(q,a,k=10):
    tq=tok(q);s_={tuple(tq[j:j+k]) for j in range(len(tq)-k+1)};ta=tok(a);g_=[tuple(ta[j:j+k]) for j in range(len(ta)-k+1)]
    return bool(g_) and sum(x in s_ for x in g_)/len(g_)>0.5
def grave(g):return [x for x in g if x in ('PREA_MULTA_ENGLEZA','SEDILA_SAU_ALT_ALFABET')]
def job(i):
    q=CU[i]['messages'][0]['content']
    try:
        c=S.ask([{'role':'user','content':q}],0.6,1800)
        if c.get('finish_reason')!='stop':return i,None
        a=(c['message'].get('content') or '').strip()
        for _ in range(3):
            g=greseli(C.verifica(a))
            if not g:break
            if grave(g):return i,None
            cer=(f"Textul de mai jos are cuvinte greșite sau scăpate în engleză: {', '.join(sorted(set(g)))}. Rescrie textul identic, "
                 "corectând doar aceste cuvinte cu forma românească corectă (termenii tehnici uzuali pot rămâne). Dacă nu știi forma corectă, "
                 f"reformulează propoziția. Răspunde doar cu textul.\n\n{a}")
            c2=S.ask([{'role':'user','content':cer}],0.2,2400)
            b=(c2['message'].get('content') or '').strip()
            if c2.get('finish_reason')!='stop' or not 0.8<len(b)/max(len(a),1)<1.2:return i,None
            a=b
        else:return i,None
    except Exception:return i,None
    if greseli(C.verifica(a)) or repeta(a) or copiaza(q,a) or len(a.split())<15:return i,None
    return i,{'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}
print(f'facute {len(fac)}, de facut {max(0,N-len(fac))}',flush=True)
if len(fac)<N:
    opreste=S.porneste('gen4')
    try:
        with ThreadPoolExecutor(16) as e,open(OUT,'a',encoding='utf-8') as o,open(LOG,'a') as lg:
            k=len(fac);t=0;it=iter(pool);fut=set()
            for _ in range(32):
                x=next(it,None)
                if x is not None:fut.add(e.submit(job,x))
            while fut and k<N:
                f=next(as_completed(fut));fut.discard(f);i,r=f.result();t+=1;lg.write(f'{i}\n');lg.flush()
                if r:o.write(json.dumps(r,ensure_ascii=False)+'\n');o.flush();k+=1
                if t%100==0:print(f'incercate {t}, pastrate {k}/{N}',flush=True)
                x=next(it,None)
                if x is not None and k<N:fut.add(e.submit(job,x))
            for f in fut:f.cancel()
    finally:opreste()
n=sum(1 for _ in open(OUT))
print(f'GATA general {n}' if n>=N else f'general incomplet {n}/{N} (s-au terminat cererile)',flush=True)
