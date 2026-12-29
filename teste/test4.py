"""Testul mare (de la etapa 4 incolo). Mai greu decat evalueaza.py + agent_test.py, care s-au umplut (6/6, 21/22).
A. Romana generala (si se_repeta / copiaza_cererea / sub_20_cuvinte: etapa 3 trecea de corector dar se repeta): 200 de cereri OpenLLM-Ro scrise de oameni, nevazute (nici notate, nici folosite la antrenament).
   Lista se ingheata la prima rulare in teste/test4_cereri.jsonl; etapele urmatoare trebuie sa le excluda.
B. Texte date: cele 88 de intrebari din etapa 2, cu detector de refuz corect: refuz degeaba = raspunsul incepe cu
   „textul nu spune” desi raspunsul de referinta nu zice asta (precizarile cinstite de la final nu mai conteaza).
C. Unelte: 30 de cazuri (simple, duble, triple, aceeasi unealta de mai multe ori, fara unealta, informatie lipsa ->
   intreaba, conversatie cu context), cu verificarea valorilor din argumente. Uneltele de aici nu apar la antrenament.
Folosire: python3 test4.py <eticheta> [adaptor_lora]   -> teste/test4-<eticheta>.json"""
import json,os,random,re,signal,subprocess as sp,sys,time,unicodedata,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);sys.path.insert(0,R)
import corector as C
tag=sys.argv[1];LORA=sys.argv[2] if len(sys.argv)>2 else None
MD=os.environ.get('QWEN_MODEL_DIR',os.path.expanduser('~/models'));M='Qwen4-35B-A3B-oQ8e-mtp';P=8083;K='t-'+os.urandom(8).hex()
B=os.path.join(H,'server-t4-'+tag);os.makedirs(B,exist_ok=True)
_ms=os.path.expanduser('~/.omlx/model_settings.json');st=dict(json.load(open(_ms))['models'].get(M,{})) if os.path.exists(_ms) else {}
if LORA:st['lora_adapter']=LORA
json.dump({'version':4,'models':{M:st}},open(B+'/model_settings.json','w'))
L=lambda f:[json.loads(l) for l in open(f,encoding='utf-8') if l.strip()]

# A. cererile inghetate
FQ=H+'/test4_cereri.jsonl'
if not os.path.exists(FQ):
    CU=L(R+'/date/openllm-ro/curate.jsonl');noti={x['i'] for x in L(R+'/date/etapa3/note_openllm.jsonl')}
    poz={}
    for i,c in enumerate(CU):
        if i in noti or len(c['messages'])!=2:continue
        q=c['messages'][0]['content']
        if 6<=len(q.split())<=400:poz.setdefault(c['sursa'],[]).append(i)
    al=[]
    for s,n in [('ro_sft_norobots',80),('ro_sft_oasst',70),('ro_sft_dolly',50)]:
        l=poz[s];random.Random(404).shuffle(l);al+=l[:n]
    open(FQ,'w',encoding='utf-8').write('\n'.join(json.dumps({'i':i,'sursa':CU[i]['sursa'],'cerere':CU[i]['messages'][0]['content']},ensure_ascii=False) for i in al)+'\n')
Q=L(FQ)

# B. texte date
T=L(R+'/date/etapa2/test_ancorat.jsonl')
NU=re.compile(r'\b(textul|fragmentul|pasajul)\b[^.]{0,60}\b(nu (conține|spune|menționează|precizează|oferă|include|face referire|vorbește|explică|reiese)|nu există|nu se (precizează|menționează|spune))|\bnu (reiese|rezultă|se precizează|se menționează) din text',re.I)

# C. unelte
def fn(n,d,p,req):return {'type':'function','function':{'name':n,'description':d,'parameters':{'type':'object','properties':p,'required':req}}}
S_={'type':'string'};I_={'type':'integer'}
TOOLS=[fn('vreme','Prognoza meteo pentru un oraș și o zi.',{'oras':S_,'zi':S_},['oras','zi']),
 fn('rezervare','Face o rezervare la restaurant.',{'nume':S_,'persoane':I_,'ora':S_},['nume','persoane','ora']),
 fn('cauta_in_knowledge','Caută în notițele utilizatorului despre audio, DAW, streaming și sistem.',{'intrebare':S_},['intrebare']),
 fn('trimite_mesaj','Trimite un mesaj text unei persoane din agendă.',{'catre':S_,'text':S_},['catre','text'])]
def V(o,z):return ('vreme',{'oras':o,'zi':z})
def RZ(n,p,o):return ('rezervare',{'nume':n,'persoane':p,'ora':o})
def KN():return ('cauta_in_knowledge',{})
def MS(c):return ('trimite_mesaj',{'catre':c})
U=lambda t:{'role':'user','content':t}
CAZ=[  # (id, mesaje, apeluri asteptate, trebuie_sa_intrebe)
 ('simplu_vreme',[U('Cum e vremea mâine la Cluj?')],[V('cluj','maine')],0),
 ('simplu_rez',[U('Rezervă pentru 2 persoane la 18:00 pe numele Marin.')],[RZ('marin',2,'18')],0),
 ('simplu_kn',[U('Ce compresor folosesc pe voce în Cubase, după notițele mele?')],[KN()],0),
 ('simplu_msg',[U('Trimite-i lui Andrei un mesaj că antrenamentul începe la 17.')],[MS('andrei')],0),
 ('simplu_msg2',[U('Zi-i Mariei că întârzii zece minute.')],[MS('maria')],0),
 ('dublu_vr',[U('Vremea vineri în Oradea și o rezervare pentru 3 persoane la 19:30 pe numele Pop.')],[V('oradea','vineri'),RZ('pop',3,'19:30')],0),
 ('dublu_km',[U('Caută în notițe setările OBS pentru TikTok și trimite-i lui Vlad un mesaj că live-ul e la 21.')],[KN(),MS('vlad')],0),
 ('dublu_vv',[U('Cum e vremea sâmbătă în Satu Mare și duminică în Cluj?')],[V('satu mare','sambata'),V('cluj','duminica')],0),
 ('triplu_vvv',[U('Vremea de sâmbătă în Satu Mare, Baia Mare și Zalău.')],[V('satu mare','sambata'),V('baia mare','sambata'),V('zalau','sambata')],0),
 ('triplu_rmv',[U('Rezervă pentru 8 persoane la 20:00 pe numele Ionescu, trimite-i Ioanei un mesaj cu ora și zi-mi vremea de vineri în Satu Mare.')],[RZ('ionescu',8,'20'),MS('ioana'),V('satu mare','vineri')],0),
 ('dublu_rr',[U('Fă două rezervări: una pentru 4 persoane la 13:00 pe numele Pop și alta pentru 6 la 19:00 pe numele Rusu.')],[RZ('pop',4,'13'),RZ('rusu',6,'19')],0),
 ('dublu_mm',[U('Trimite-le lui Mihai și lui Radu un mesaj că meciul se amână.')],[MS('mihai'),MS('radu')],0),
 ('fara_salut',[U('Salut men, ce faci?')],[],0),
 ('fara_meteo',[U('Cât de precisă e de obicei o prognoză meteo pe 10 zile?')],[],0),
 ('fara_multumesc',[U('Mulțumesc pentru rezervarea de ieri, a fost super.')],[],0),
 ('fara_postare',[U('Scrie-mi o postare scurtă despre turneul copiilor de sâmbătă.')],[],0),
 ('fara_fizica',[U('La câte grade fierbe apa la nivelul mării?')],[],0),
 ('fara_capitala',[U('Care e capitala Australiei?')],[],0),
 ('fara_anulare',[U('Anulează rezervarea de mâine.')],[],0),
 ('lipsa_rez',[U('Fă-mi o rezervare la restaurant.')],[],1),
 ('lipsa_rez2',[U('Rezervă o masă pe numele Ionescu.')],[],1),
 ('lipsa_msg',[U('Trimite un mesaj.')],[],1),
 ('lipsa_msg2',[U('Trimite-i lui Dan un mesaj.')],[],1),
 ('arg_litere',[U('Rezervare pentru patru persoane la opt seara pe numele Crăciun.')],[RZ('craciun',4,'20')],0),
 ('arg_doisprezece',[U('Pune o masă de doisprezece persoane pentru ora 14 pe numele Popescu.')],[RZ('popescu',12,'14')],0),
 ('arg_poimaine',[U('Vremea în București poimâine.')],[V('bucuresti','poimaine')],0),
 ('arg_mix',[U('Check vremea mâine în Satu Mare, pls.')],[V('satu mare','maine')],0),
 ('kn_reverb',[U('Ce reverb am notat că folosesc la live?')],[KN()],0),
 ('ctx_oras',[U('Cum e vremea sâmbătă în Satu Mare?'),
   {'role':'assistant','content':'','tool_calls':[{'id':'c1','type':'function','function':{'name':'vreme','arguments':json.dumps({'oras':'Satu Mare','zi':'sâmbătă'},ensure_ascii=False)}}]},
   {'role':'tool','tool_call_id':'c1','content':'{"cer":"senin","maxima":18}'},
   {'role':'assistant','content':'Sâmbătă în Satu Mare e senin, cu maxima de 18 grade.'},U('Și în Cluj?')],[V('cluj','sambata')],0),
 ('ctx_completare',[U('Fă-mi o rezervare pe numele Pop.'),{'role':'assistant','content':'Sigur. Pentru câte persoane și la ce oră?'},U('Pentru 5, la 19:00.')],[RZ('pop',5,'19')],0)]
def fara_d(s):return ''.join(c for c in unicodedata.normalize('NFD',str(s).lower()) if unicodedata.category(c)!='Mn')
def potriveste(exp,got):
    """got: lista (nume,args). Fiecare apel asteptat trebuie gasit o singura data, cu valorile cerute."""
    if sorted(n for n,_ in exp)!=sorted(n for n,_ in got):return False
    rest=list(got)
    for n,a in exp:
        for j,(gn,ga) in enumerate(rest):
            if gn!=n:continue
            ok=True
            for k,v in a.items():
                g=ga.get(k)
                if isinstance(v,int):ok&= (g==v or str(g).strip()==str(v))
                else:ok&= fara_d(v) in fara_d(g)
            if ok:rest.pop(j);break
        else:return False
    return True

def rq(b,t=600):return json.load(u.urlopen(u.Request(f'http://127.0.0.1:{P}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=t))
def chat(m,temp=0.3,mx=1200,tools=None):
    b={'model':M,'messages':m,'max_tokens':mx,'temperature':temp,'chat_template_kwargs':{'enable_thinking':False}}
    if tools:b['tools']=tools
    return rq(b)['choices'][0]['message']
_sp=os.environ.get('QWEN_SYSTEM_PROMPT','');SYS=open(_sp,encoding='utf-8').read() if _sp and os.path.exists(_sp) else 'Răspunde în română.'
def unealta(c):
    cid,m,exp,intreaba=c
    r=chat([{'role':'system','content':SYS}]+m,0.0,600,TOOLS);got=[];okj=True
    for x in r.get('tool_calls') or []:
        a=x['function']['arguments']
        try:a=json.loads(a) if isinstance(a,str) else a
        except Exception:okj=False;a={}
        got.append((x['function']['name'],a))
    ok=okj and potriveste(exp,got)
    if intreaba:ok=ok and '?' in (r.get('content') or '')
    return dict(id=cid,ok=ok,apeluri=got,text=(r.get('content') or '')[:300])

p=sp.Popen(['/Applications/oMLX.app/Contents/MacOS/omlx-cli','serve','--model-dir',MD,'--port',str(P),'--base-path',B,'--api-key',K,'--headless','--no-hf-cache','--no-cache'],stdout=open(B+'/server.log','w'),stderr=sp.STDOUT,start_new_session=True,cwd='/')
signal.signal(signal.SIGTERM,lambda *a:sys.exit(1))
try:
    t=time.time()
    while True:
        time.sleep(1)
        if p.poll() is not None or time.time()-t>120:raise SystemExit('serverul nu a pornit')
        try:u.urlopen(f'http://127.0.0.1:{P}/health',timeout=3);break
        except OSError:pass
    chat([U('Salut')],mx=8)
    with ThreadPoolExecutor(8) as e:
        A=list(e.map(lambda q:chat([U(q['cerere'])]).get('content') or '',Q))
        A2=list(e.map(lambda c:chat([c['messages'][0]]).get('content') or '',T))
        UN=list(e.map(unealta,CAZ))
    from collections import Counter
    n=i=g=w=0
    for a in A:r=C.verifica(a);n+=r['cuvinte'];i+=len(r['necunoscute']);g+=len(r['englezesti'])
    def tok(x):return re.findall(r'\w+',x.lower())
    def repeta(a,k=5):
        t=tok(a);c=Counter(tuple(t[j:j+k]) for j in range(len(t)-k+1));return bool(c) and max(c.values())>=3
    def copiaza(q,a,k=10):
        tq=tok(q);s_={tuple(tq[j:j+k]) for j in range(len(tq)-k+1)};ta=tok(a);g_=[tuple(ta[j:j+k]) for j in range(len(ta)-k+1)]
        return bool(g_) and sum(x in s_ for x in g_)/len(g_)>0.5
    gen=dict(se_repeta=sum(map(repeta,A)),copiaza_cererea=sum(copiaza(q['cerere'],a) for q,a in zip(Q,A)),sub_20_cuvinte=sum(len(a.split())<20 for a in A),texte=len(A),cuvinte=n,inventate_la_mie=round(1000*i/max(n,1),2),englezesti_la_mie=round(1000*g/max(n,1),2),cuvinte_pe_raspuns=round(n/max(len(A),1)))
    n2=i2=0
    for a in A2:r=C.verifica(a);n2+=r['cuvinte'];i2+=len(r['necunoscute'])
    lip=[bool(NU.search(a)) for a,c in zip(A2,T) if c['tip']=='lipsa']
    anc=[(bool(NU.search(a[:250])) and not NU.search(c['messages'][-1]['content'])) for a,c in zip(A2,T) if c['tip']=='ancorat']
    pre=[bool(NU.search(a)) for a,c in zip(A2,T) if c['tip']=='ancorat']
    ancr=dict(inventate_la_mie=round(1000*i2/max(n2,1),2),spune_ca_nu_stie=f'{sum(lip)}/{len(lip)}',refuza_degeaba=f'{sum(anc)}/{len(anc)}',adauga_precizari=f'{sum(pre)}/{len(pre)}')
    from collections import Counter
    grup=Counter();bune=Counter()
    for x in UN:k=x['id'].split('_')[0];grup[k]+=1;bune[k]+=x['ok']
    un=dict(corecte=f"{sum(x['ok'] for x in UN)}/{len(UN)}",pe_tipuri={k:f'{bune[k]}/{grup[k]}' for k in grup},picate=[x['id'] for x in UN if not x['ok']])
    rez=dict(romana=gen,texte_date=ancr,unelte=un)
    json.dump(dict(rez=rez,raspunsuri=A,raspunsuri_ancorate=A2,unelte=UN),open(os.path.join(H,f'test4-{tag}.json'),'w'),ensure_ascii=False,indent=1)
    print(json.dumps(rez,ensure_ascii=False,indent=1))
finally:
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(30)
        except sp.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(10)
