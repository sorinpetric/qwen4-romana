"""ETAPA 2: date ancorate. Qwen primeste un pasaj din Wikipedia, scrie cereri despre el si raspunde
doar din text (inclusiv „textul nu spune” cand nu are raspunsul). Plus conversatii libere, fara limita de lungime.
Bazat pe etapa 1: Qwen4 isi genereaza singur date de antrenament in romana, filtrate cu corectorul pe dexonline.
1) din cuvinte-cheie (domenii x tipuri de cerere) Qwen scrie cereri firesti de utilizator;
2) la fiecare cerere scrie 3 raspunsuri (temperaturi diferite);
3) se pastreaza doar raspunsurile fara cuvinte inventate, englezesti, sedile sau alt alfabet.
Nimic din ce scrie Claude nu intra in date: doar cuvintele-cheie de pornire."""
import json,os,random,re,signal,subprocess as sp,sys,time,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);sys.path.insert(0,R)
import corector as C
OUT=os.environ.get('OUT') or os.path.join(H,'etapa2','conversatii.jsonl');TINTA=int(sys.argv[1]) if len(sys.argv)>1 else 2000
MD=os.environ.get('QWEN_MODEL_DIR',os.path.expanduser('~/models'));M='Qwen4-35B-A3B-oQ8e-mtp';P=8083;K='t-'+os.urandom(8).hex()
B=os.path.join(H,'server-gen2');os.makedirs(B,exist_ok=True)
_ms=os.path.expanduser('~/.omlx/model_settings.json');st=dict(json.load(open(_ms))['models'].get(M,{})) if os.path.exists(_ms) else {};json.dump({'version':4,'models':{M:st}},open(B+'/model_settings.json','w'))
DOMENII=['producție muzicală','mixaj și mastering','înregistrare vocală','programe de înregistrare (DAW)','concert live','transmisiuni live pe rețele sociale','programe de streaming și camere video','lumini de scenă','compoziție și versuri','promovarea unui artist','restaurant cu meniul zilei','bucătărie românească','evenimente la restaurant','academie de fotbal pentru copii','antrenamente de fotbal','turnee pentru copii','comunicarea cu părinții','postări pe rețele sociale','calculator Mac și programe','inteligență artificială locală','familie și timp liber','sănătate și odihnă','afaceri locale','istorie și cultură românească','călătorii prin România','natură și anotimpuri','tehnologie de zi cu zi','educație și învățare']
TIPURI=['o întrebare scurtă','o explicație pas cu pas','un sfat practic','o postare pentru Facebook','un mesaj către un prieten','un anunț','o descriere','o comparație între două variante','o listă de idei','un rezumat','o problemă de rezolvat','o povestire scurtă','o scrisoare formală','o întrebare de opinie']
def rq(b,t=600):
    return json.load(u.urlopen(u.Request(f'http://127.0.0.1:{P}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=t))
def ask(m,temp,mx):
    c=rq({'model':M,'messages':m,'max_tokens':mx,'temperature':temp,'chat_template_kwargs':{'enable_thinking':False}})['choices'][0]
    if c.get('finish_reason')!='stop':return ''          # raspuns taiat la limita: nu intra in date
    return (c['message'].get('content') or '').strip()
RESP=os.path.join(H,'etapa2','respinse.jsonl')
SUF=('urilor','urile','ului','uri','ul','ele','ei','ii','ă','a')
def imprumut(w):
    w=w.lower().strip("-'")
    if C.ENG(w):return True
    for s in SUF:
        b=w[:-len(s)].rstrip('-') if w.endswith(s) else None
        if b and len(b)>2 and C.ENG(b):return True
    return False
ABREV=set('nr dvs dv dl dna dra aprox ian feb mar apr mai iun iul aug sep sept oct noi nov dec px buc min sec ex etc vs pag cap art alin lit str jud ora km kg cm mm ml gr kcal'.split())
def greseli(r):
    g=[]
    for w in r['necunoscute']:
        lw=w.lower()
        if lw in ABREV:continue
        if '-' in lw and all(C.ENG(x) or x in C.F or x in ABREV for x in lw.split('-') if x):continue   # open-source, low-pass, de-esser
        if any(c.isupper() for c in w[1:]) or (w[0].isupper() and not imprumut(w)) : continue   # marci, acronime, nume proprii
        if imprumut(w):continue                                                            # termen tehnic cu articol: masteringul
        g.append(w)
    eng=[w for w in r['englezesti'] if w.lower() in C.EW or w.endswith("'s")]               # cuvinte de legatura englezesti = greseala
    g+=eng
    tehn=[w for w in r['englezesti'] if w not in eng]
    rare=[w for w in r['rare'] if not(w[0].isupper() or imprumut(w))]
    if len(rare)>1:g+=rare
    if len(tehn)>max(4,r['cuvinte']//50):g.append('PREA_MULTA_ENGLEZA')
    if r['sedila'] or r['alt_alfabet']:g.append('SEDILA_SAU_ALT_ALFABET')
    return g
def curat(t,minc=30):
    r=C.verifica(t);g=greseli(r)
    if g:
        with open(RESP,'a',encoding='utf-8') as f:f.write(json.dumps({'greseli':g,'cuvinte':r['cuvinte']},ensure_ascii=False)+'\n')
    return r['cuvinte']>=minc and not g
def cereri(seed):
    d,t=seed
    x=ask([{'role':'user','content':f'Scrie 4 cereri diferite, firești, pe care un om din România le-ar putea trimite unui asistent AI, în limba română, pe tema „{d}”, de tipul „{t}”. Fiecare cerere pe un rând nou, fără numerotare și fără ghilimele.'}],0.7,500)
    out=[]
    for l in x.split('\n'):
        l=re.sub(r'^\s*[-*\d.)]+\s*','',l).strip().strip('„”"')
        if 25<len(l)<400 and curat(l,5):out.append(l)
    return out
SIS_L='Răspunde natural, în limba română.'
SIS_A='Răspunde natural, în limba română, folosind doar informațiile din textul primit. Dacă textul nu conține răspunsul, spune clar asta.'
NU=re.compile(r'\b(textul|fragmentul|pasajul)\b[^.]{0,60}\b(nu (conține|spune|menționează|precizează|oferă|include|face referire|vorbește)|nu există)',re.I)
def raspuns(job):
    tip,q,txt=job
    u_=q if tip=='liber' else f'Text:\n{txt}\n\n{q}'
    for temp in(0.3,0.6):
        a=ask([{'role':'system','content':SIS_L if tip=='liber' else SIS_A},{'role':'user','content':u_}],temp,1500)
        if not a or a.endswith(('...','…')) or len(a)>6000 or not curat(a,15):continue
        refuz=bool(NU.search(a))
        if tip=='ancorat' and refuz:continue          # la intrebarile din text vrem raspuns, nu refuz
        if tip=='lipsa' and not refuz:continue         # la intrebarea fara raspuns in text vrem „textul nu spune”
        return {'tip':tip,'q':q,'messages':[{'role':'user','content':u_},{'role':'assistant','content':a}]}
    return None
def cereri_text(txt):
    x=ask([{'role':'user','content':f'Citește textul de mai jos. Scrie 4 cereri diferite, firești, în limba română, pe care un om le-ar putea adresa unui asistent despre acest text: o întrebare precisă, o cerere de explicație sau rezumat, o cerere de a compara sau de a lega idei din text, iar a patra o întrebare legată de subiect la care textul NU răspunde. Fiecare cerere pe un rând nou, fără numerotare, fără ghilimele și fără a spune care e a patra.\n\nText:\n{txt}'}],0.6,500)
    L=[re.sub(r'^\s*[-*\d.)]+\s*','',l).strip().strip('„”"') for l in x.split('\n')]
    L=[l for l in L if 15<len(l)<400]
    if len(L)!=4:return []
    ok=[curat(l,3) for l in L]
    return [('ancorat',q,txt) for q,b in zip(L[:3],ok) if b]+([('lipsa',L[3],txt)] if ok[3] else [])
def cereri_job(seed):
    if seed[0]=='text':return cereri_text(seed[1])
    return [('liber',q,None) for q in cereri(seed)]
import socket
PAR=int(os.environ.get('PAR','16'))
_sf=os.path.join(B,'settings.json')
if os.path.exists(_sf):
    _s=json.load(open(_sf));_s.setdefault('scheduler',{})['max_concurrent_requests']=PAR+4;json.dump(_s,open(_sf,'w'),indent=1)
if socket.socket().connect_ex(('127.0.0.1',P))==0:raise SystemExit('portul 8083 e deja ocupat')
def _stop(*a):
    try:os.killpg(p.pid,signal.SIGINT);p.wait(30)
    except Exception:pass
    os._exit(0)
signal.signal(signal.SIGTERM,_stop)
p=sp.Popen(['/Applications/oMLX.app/Contents/MacOS/omlx-cli','serve','--model-dir',MD,'--port',str(P),'--base-path',B,'--api-key',K,'--headless','--no-hf-cache','--no-cache'],stdout=open(B+'/server.log','w'),stderr=sp.STDOUT,start_new_session=True,cwd='/')
try:
    t=time.time()
    while True:
        time.sleep(1)
        if p.poll() is not None or time.time()-t>120:raise SystemExit('serverul nu a pornit')
        try:u.urlopen(f'http://127.0.0.1:{P}/health',timeout=3);break
        except OSError:pass
    from concurrent.futures import as_completed
    P2=[json.loads(l)['text'] for l in open(os.path.join(H,'etapa2','pasaje.jsonl'))]
    seeds=([] if os.environ.get('MOD')=='liber' else [('text',x) for x in P2])+[(d,t) for d in DOMENII for t in TIPURI]*(3 if os.environ.get('MOD')=='liber' else 1);random.Random(int(time.time())).shuffle(seeds)
    fac=sum(1 for _ in open(OUT)) if os.path.exists(OUT) else 0;inc=0;t0=time.time()
    vazute={json.loads(l)['q'] for l in open(OUT)} if os.path.exists(OUT) else set()
    eq=ThreadPoolExecutor(4)                       # cererile au fir separat, ca raspunsurile sa nu astepte dupa toate cererile
    with ThreadPoolExecutor(PAR) as e:
        fq=[eq.submit(cereri_job,s) for s in seeds]          # cererile si raspunsurile curg continuu, fara pauze intre ture
        fr=[]
        for f in as_completed(fq):
            for j in f.result():
                if j[1] not in vazute:vazute.add(j[1]);fr.append(e.submit(raspuns,j))
            if len(fr)>=PAR:break
        pend=set(fr);rest=iter(fq)
        while pend and fac<TINTA and not os.path.exists(os.path.join(H,'STOP')):
            gata=[f for f in pend if f.done()]
            if not gata:time.sleep(0.5);continue
            for f in gata:
                pend.discard(f);inc+=1;r=f.result()
                if r:
                    with open(OUT,'a',encoding='utf-8') as o:o.write(json.dumps(r,ensure_ascii=False)+'\n')
                    fac+=1
                if inc%40==0:print(time.strftime('%H:%M'),f'pastrate {fac}/{TINTA}, din {inc} cereri ({100*fac/max(inc,1):.0f}%), {time.time()-t0:.0f}s',flush=True)
            while len(pend)<PAR*3:
                nf=next((x for x in fq if x.done() and not getattr(x,'_folosit',False)),None)
                if nf is None:break
                nf._folosit=True
                for j in nf.result():
                    if j[1] not in vazute:vazute.add(j[1]);pend.add(e.submit(raspuns,j))
        for f in fq+list(pend):f.cancel()
        eq.shutdown(wait=False,cancel_futures=True)
finally:
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(30)
        except sp.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(10)
print('GATA',fac)
