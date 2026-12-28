"""Compara Qwen4 cu si fara reparatie pe aceleasi cereri noi (scrise de Qwen, nevazute la antrenament) + testul de agent.
Folosire: python3 evalueaza.py <eticheta> [adaptor]   -> teste/eval-<eticheta>.json"""
import json,os,signal,subprocess as sp,sys,time,urllib.request as u
from concurrent.futures import ThreadPoolExecutor
H=os.path.dirname(os.path.abspath(__file__));R=os.path.dirname(H);sys.path.insert(0,R)
import corector as C
tag=sys.argv[1];LORA=sys.argv[2] if len(sys.argv)>2 else None
MD=os.environ.get('QWEN_MODEL_DIR',os.path.expanduser('~/models'));M='Qwen4-35B-A3B-oQ8e-mtp';P=8083;K='t-'+os.urandom(8).hex()
B=os.path.join(H,'server-eval-'+tag);os.makedirs(B,exist_ok=True)
_ms=os.path.expanduser('~/.omlx/model_settings.json');st=dict(json.load(open(_ms))['models'].get(M,{})) if os.path.exists(_ms) else {}
if LORA:st['lora_adapter']=LORA
json.dump({'version':4,'models':{M:st}},open(B+'/model_settings.json','w'))
Q=[json.loads(l)['messages'][0]['content'] for l in open(R+'/date/etapa1/test_deoparte.jsonl',encoding='utf-8')]
def rq(b,t=600):return json.load(u.urlopen(u.Request(f'http://127.0.0.1:{P}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=t))
def ask(q,temp=0.3):
    c=rq({'model':M,'messages':[{'role':'user','content':q}],'max_tokens':1200,'temperature':temp,'chat_template_kwargs':{'enable_thinking':False}})['choices'][0]
    return c['message'].get('content') or ''
p=sp.Popen(['/Applications/oMLX.app/Contents/MacOS/omlx-cli','serve','--model-dir',MD,'--port',str(P),'--base-path',B,'--api-key',K,'--headless','--no-hf-cache','--no-cache'],stdout=open(B+'/server.log','w'),stderr=sp.STDOUT,start_new_session=True,cwd='/')
try:
    t=time.time()
    while True:
        time.sleep(1)
        if p.poll() is not None or time.time()-t>120:raise SystemExit('serverul nu a pornit')
        try:u.urlopen(f'http://127.0.0.1:{P}/health',timeout=3);break
        except OSError:pass
    ask('Salut')
    with ThreadPoolExecutor(8) as e:A=list(e.map(ask,Q))+list(e.map(lambda q:ask(q,0.6),Q))
    n=i=g=rr=0
    for a in A:
        r=C.verifica(a);n+=r['cuvinte'];i+=len(r['necunoscute']);g+=len(r['englezesti']);rr+=len(r['rare'])
    rez=dict(texte=len(A),cuvinte=n,inventate=i,englezesti=g,rare=rr,inventate_la_mie=round(1000*i/n,2),englezesti_la_mie=round(1000*g/n,2))
    TA=R+'/date/etapa2/test_ancorat.jsonl';rez2=None;A2=[]
    if os.path.exists(TA):
        import re
        NU=re.compile(r'\b(textul|fragmentul|pasajul)\b[^.]{0,60}\b(nu (conține|spune|menționează|precizează|oferă|include|face referire|vorbește)|nu există)',re.I)
        T=[json.loads(l) for l in open(TA,encoding='utf-8')]
        with ThreadPoolExecutor(8) as e:A2=list(e.map(lambda c:ask(c['messages'][0]['content']),T))
        n2=i2=0
        for a in A2:r=C.verifica(a);n2+=r['cuvinte'];i2+=len(r['necunoscute'])
        lip=[bool(NU.search(a)) for a,c in zip(A2,T) if c['tip']=='lipsa'];anc=[bool(NU.search(a)) for a,c in zip(A2,T) if c['tip']=='ancorat']
        rez2=dict(texte=len(A2),inventate_la_mie=round(1000*i2/max(n2,1),2),spune_ca_nu_stie_cand_nu_e_in_text=f'{sum(lip)}/{len(lip)}',refuza_degeaba=f'{sum(anc)}/{len(anc)}')
        print(json.dumps(rez2,ensure_ascii=False))
    json.dump(dict(rez=rez,rez_ancorat=rez2,raspunsuri_ancorate=A2,raspunsuri=A,cereri=Q),open(os.path.join(H,f'eval-{tag}.json'),'w'),ensure_ascii=False,indent=1);print(json.dumps(rez,ensure_ascii=False))
finally:
    if p.poll() is None:
        os.killpg(p.pid,signal.SIGINT)
        try:p.wait(30)
        except sp.TimeoutExpired:os.killpg(p.pid,signal.SIGTERM);p.wait(10)
