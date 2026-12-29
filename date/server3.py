"""Server oMLX separat (portul 8083) pentru scripturile etapei 3: setarile din oMLX, fara cache, fara adaptor.
Se opreste curat la SIGTERM (paza din noapte3.sh)."""
import json,os,signal,socket,subprocess as sp,time,urllib.request as u,sys
H=os.path.dirname(os.path.abspath(__file__))
MD=os.environ.get('QWEN_MODEL_DIR',os.path.expanduser('~/models'));M='Qwen4-35B-A3B-oQ8e-mtp';P=8083;K='t-'+os.urandom(8).hex()
def porneste(nume,par=16):
    B=os.path.join(H,'server-'+nume);os.makedirs(B,exist_ok=True)
    _ms=os.path.expanduser('~/.omlx/model_settings.json');st=dict(json.load(open(_ms))['models'].get(M,{})) if os.path.exists(_ms) else {}
    json.dump({'version':4,'models':{M:st}},open(B+'/model_settings.json','w'))
    sf=os.path.join(B,'settings.json')
    if os.path.exists(sf):
        s=json.load(open(sf));s.setdefault('scheduler',{})['max_concurrent_requests']=par+4;json.dump(s,open(sf,'w'),indent=1)
    if socket.socket().connect_ex(('127.0.0.1',P))==0:raise SystemExit('portul 8083 e deja ocupat')
    p=sp.Popen(['/Applications/oMLX.app/Contents/MacOS/omlx-cli','serve','--model-dir',MD,'--port',str(P),'--base-path',B,'--api-key',K,'--headless','--no-hf-cache','--no-cache'],stdout=open(B+'/server.log','w'),stderr=sp.STDOUT,start_new_session=True,cwd='/')
    def opreste(*a):
        if p.poll() is None:
            try:os.killpg(p.pid,signal.SIGINT);p.wait(30)
            except Exception:
                try:os.killpg(p.pid,signal.SIGKILL)
                except Exception:pass
    def la_semnal(*a):opreste();os._exit(0)
    signal.signal(signal.SIGTERM,la_semnal);signal.signal(signal.SIGINT,la_semnal)
    t=time.time()
    while True:
        time.sleep(1)
        if p.poll() is not None or time.time()-t>180:opreste();raise SystemExit('serverul nu a pornit')
        try:u.urlopen(f'http://127.0.0.1:{P}/health',timeout=3);break
        except OSError:pass
    return opreste
def ask(m,temp=0.3,mx=600,tools=None,t=600):
    b={'model':M,'messages':m,'max_tokens':mx,'temperature':temp,'chat_template_kwargs':{'enable_thinking':False}}
    if tools:b['tools']=tools
    r=json.load(u.urlopen(u.Request(f'http://127.0.0.1:{P}/v1/chat/completions',json.dumps(b).encode(),{'Content-Type':'application/json','Authorization':'Bearer '+K}),timeout=t))
    return r['choices'][0]
