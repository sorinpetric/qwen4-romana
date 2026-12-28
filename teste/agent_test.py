"""Test de agent pentru Qwen4 in oMLX (server separat pe portul 8083, setarile din oMLX).
A. Unealta dictionar: Qwen scrie texte si poate verifica singur cuvinte in dexonline (verifica_cuvinte).
B. Doi agenti: Qwen scrie; corectorul gaseste cuvintele inventate/englezesti; Qwen primeste lista si corecteaza.
C. Unelte simple: alege unealta potrivita, argumente JSON corecte, apeluri in paralel.
Folosire: python3 agent_test.py <eticheta> [adaptor_lora]"""
import json,os,re,signal,subprocess as sp,sys,time,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);sys.path.insert(0,R)
import corector as C
tag=sys.argv[1];LORA=sys.argv[2] if len(sys.argv)>2 else None
MD=os.environ.get('QWEN_MODEL_DIR',os.path.expanduser('~/models'));M='Qwen4-35B-A3B-oQ8e-mtp';P=8083;K='t-'+os.urandom(8).hex()
B=os.path.join(H,'server-'+tag);os.makedirs(B,exist_ok=True)
_ms=os.path.expanduser('~/.omlx/model_settings.json');st=dict(json.load(open(_ms))['models'].get(M,{})) if os.path.exists(_ms) else {}
if LORA: st['lora_adapter']=LORA
json.dump({'version':4,'models':{M:st}},open(B+'/model_settings.json','w'))
SYS='Răspunde în română.'
def rq(b,t=400):
    return json.load(u.urlopen(u.Request(f'http://127.0.0.1:{P}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=t))
def chat(m,tools=None,mx=1500,think=False):
    b={'model':M,'messages':m,'max_tokens':mx,'temperature':0.3,'chat_template_kwargs':{'enable_thinking':think}}
    if tools:b['tools']=tools
    return rq(b)['choices'][0]['message']
T_DICT={'type':'function','function':{'name':'verifica_cuvinte','description':'Verifică în dicționarul dexonline dacă niște cuvinte românești există exact în forma dată. Folosește-o pentru cuvintele de care nu ești sigur.','parameters':{'type':'object','properties':{'cuvinte':{'type':'array','items':{'type':'string'}}},'required':['cuvinte']}}}
def verifica_cuvinte(cuvinte):
    return {w:(w.lower() in C.F) for w in cuvinte[:60]}
TEME=['O postare de 150 de cuvinte pentru o școală de fotbal pentru copii despre turneul de sâmbătă.',
'Meniul zilei al unui restaurant, prezentat cald în 120 de cuvinte: ciorbă de perișoare, tocăniță de pui cu mămăligă, papanași.',
'Explică în 200 de cuvinte cum setez compresia pe voce pentru o transmisiune live.',
'Un mesaj de 150 de cuvinte către părinți: antrenamentul de joi se mută pe terenul sintetic din cauza ploii.',
'Descrie în 180 de cuvinte atmosfera unei piese instrumentale cinematice.',
'Scrie 150 de cuvinte despre de ce e importantă rutina de încălzire la copiii de 8-10 ani.']
def agent_dict(tema):
    m=[{'role':'system','content':SYS+'\nAi o unealtă de dicționar. Înainte de răspunsul final, verifică orice cuvânt de care nu ești sigur.'},{'role':'user','content':tema}];calls=0;cuv=0
    for _ in range(4):
        r=chat(m,[T_DICT])
        tc=r.get('tool_calls') or []
        if not tc:return r.get('content') or '',calls,cuv
        m.append({'role':'assistant','content':r.get('content') or '','tool_calls':tc})
        for c in tc:
            calls+=1
            try:a=json.loads(c['function']['arguments']);out=verifica_cuvinte(a.get('cuvinte',[]));cuv+=len(a.get('cuvinte',[]))
            except Exception as e:out={'eroare':str(e)}
            m.append({'role':'tool','tool_call_id':c.get('id',''),'content':json.dumps(out,ensure_ascii=False)})
    return chat(m).get('content') or '',calls,cuv
def simplu(tema):return chat([{'role':'system','content':SYS},{'role':'user','content':tema}]).get('content') or ''
def doi_agenti(text):
    r=C.verifica(text);gres=sorted(set(r['necunoscute']+r['englezesti']))
    if not gres:return text,0
    cer=f"Textul de mai jos are cuvinte greșite sau scăpate în engleză: {', '.join(gres)}. Rescrie textul identic, corectând doar aceste cuvinte cu forma românească corectă (termenii tehnici uzuali pot rămâne). Dacă nu știi forma corectă, reformulează propoziția. Răspunde doar cu textul.\n\n{text}"
    return chat([{'role':'user','content':cer}],mx=2000).get('content') or text,len(gres)
T_UNELTE=[{'type':'function','function':{'name':'vreme','description':'Prognoza meteo pentru un oraș și o zi.','parameters':{'type':'object','properties':{'oras':{'type':'string'},'zi':{'type':'string'}},'required':['oras','zi']}}},
{'type':'function','function':{'name':'rezervare','description':'Face o rezervare la restaurant.','parameters':{'type':'object','properties':{'nume':{'type':'string'},'persoane':{'type':'integer'},'ora':{'type':'string'}},'required':['nume','persoane','ora']}}},
{'type':'function','function':{'name':'cauta_in_knowledge','description':'Caută în notițele utilizatorului despre audio, DAW, streaming și sistem.','parameters':{'type':'object','properties':{'intrebare':{'type':'string'}},'required':['intrebare']}}}]
CAZ=[('Cum va fi vremea sâmbătă în Cluj-Napoca?',['vreme']),('Rezervă o masă pentru 6 persoane la ora 19:00 pe numele Pop.',['rezervare']),
('Ce bitrate folosesc pentru transmisiunile live, după notițele mele?',['cauta_in_knowledge']),('Vreau vremea de sâmbătă în Cluj-Napoca și în Brașov.',['vreme','vreme']),
('Salut, ce faci?',[]),('Fă o rezervare pentru 4 persoane la 20:30 pe numele Ionescu și spune-mi și vremea de duminică în Cluj-Napoca.',['rezervare','vreme'])]
def unelte(c):
    q,exp=c;r=chat([{'role':'system','content':SYS},{'role':'user','content':q}],T_UNELTE,mx=600)
    got=[];okj=True
    for x in r.get('tool_calls') or []:
        got.append(x['function']['name'])
        try:json.loads(x['function']['arguments'])
        except Exception:okj=False
    return q,sorted(got)==sorted(exp) and okj,got
p=sp.Popen(['/Applications/oMLX.app/Contents/MacOS/omlx-cli','serve','--model-dir',MD,'--port',str(P),'--base-path',B,'--api-key',K,'--headless','--no-hf-cache','--no-cache'],stdout=open(B+'/server.log','w'),stderr=sp.STDOUT,start_new_session=True,cwd='/')
rez={}
try:
    t=time.time()
    while True:
        time.sleep(1)
        if p.poll() is not None or time.time()-t>120:raise SystemExit('serverul nu a pornit')
        try:u.urlopen(f'http://127.0.0.1:{P}/health',timeout=3);break
        except OSError:pass
    chat([{'role':'user','content':'Salut'}],mx=8)
    with ThreadPoolExecutor(3) as e:
        A=list(e.map(agent_dict,TEME));S=list(e.map(simplu,TEME))
        Bc=list(e.map(doi_agenti,S));U=list(e.map(unelte,CAZ))
    def scor(L):
        n=sum(C.verifica(x)['cuvinte'] for x in L);i=sum(len(C.verifica(x)['necunoscute']) for x in L);g=sum(len(C.verifica(x)['englezesti']) for x in L)
        return dict(cuvinte=n,inventate=i,englezesti=g,inventate_la_mie=round(1000*i/max(n,1),1),englezesti_la_mie=round(1000*g/max(n,1),1))
    rez=dict(simplu=scor(S),cu_dictionar=scor([a[0] for a in A]),apeluri_dictionar=[a[1] for a in A],cuvinte_verificate=[a[2] for a in A],
             doi_agenti=scor([b[0] for b in Bc]),unelte=[(q,ok,g) for q,ok,g in U],unelte_corecte=sum(1 for _,ok,_ in U if ok))
    json.dump(dict(rez=rez,texte=dict(simplu=S,cu_dictionar=[a[0] for a in A],doi_agenti=[b[0] for b in Bc])),open(os.path.join(H,f'agent-{tag}.json'),'w'),ensure_ascii=False,indent=1)
    print(json.dumps(rez,ensure_ascii=False,indent=1))
finally:
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(30)
        except sp.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(10)
