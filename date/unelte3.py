"""ETAPA 3, pasul 3: exemple de apeluri de unelte, inclusiv doua cerute deodata (la etapa 2 a picat cererea dubla).
Codul alege uneltele si valorile; Qwen scrie doar cererea omului, cu exact acele valori; apelul corect il construieste codul.
Uneltele sunt ALTELE decat cele din testul de agent (vreme, rezervare, cauta_in_knowledge), ca testul sa ramana cinstit.
Iesire: etapa3/unelte.jsonl {"tip","tools","messages":[user, assistant cu tool_calls]}"""
import json,os,random,re,sys,unicodedata
from concurrent.futures import ThreadPoolExecutor,as_completed
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.path.insert(0,os.path.dirname(H))
import server3 as S,corector as C
s=open(H+'/genereaza2.py').read();exec(s[s.index('SUF='):s.index('def curat')])
ZILE=['luni','marți','miercuri','joi','vineri','sâmbătă','duminică','mâine','poimâine']
ORE=['07:00','07:30','08:15','09:00','10:30','12:00','13:45','15:00','16:30','17:15','18:00','19:30','20:45','21:00']
ORASE=['Cluj-Napoca','Oradea','Zalău','Carei','Sighetu Marmației','Bistrița','Timișoara','Arad','Iași','Brașov','Sibiu','Suceava','Negrești-Oaș','Tășnad']
TITLURI=['ședință cu părinții','repetiție cu trupa','antrenament cu grupa mică','programare la dentist','livrare de la furnizor','întâlnire cu contabila','probă de sunet','ziua Mariei']
PRODUSE=['făină','ulei de floarea-soarelui','corzi de chitară','mingi de fotbal','baterii AA','cafea boabe','șervețele','becuri LED']
ARTISTI=['Phoenix','Holograf','Iris','Maria Tănase','Compact','Vama','Grigore Leșe','Alexandru Andrieș']
MONEDE=['euro','dolari','forinți','lire sterline','franci elvețieni']
CAUTARI=['programul de iarnă al bibliotecii județene','rețetă de cozonac cu nucă','regulamentul turneelor de fotbal pentru copii','cum se curăță un microfon','orarul trenurilor spre Cluj','prețul unui proiector pentru sală']
def T(n,d,props,req=None):
    return {'type':'function','function':{'name':n,'description':d,'parameters':{'type':'object','properties':{k:{'type':v} for k,v in props.items()},'required':req or list(props)}}}
U={
 'adauga_in_calendar':(T('adauga_in_calendar','Adaugă un eveniment în calendar.',{'titlu':'string','zi':'string','ora':'string'}),
    lambda r:{'titlu':r.choice(TITLURI),'zi':r.choice(ZILE),'ora':r.choice(ORE)},lambda a:f'să adauge în calendar „{a["titlu"]}”, {a["zi"]}, la ora {a["ora"]}'),
 'seteaza_alarma':(T('seteaza_alarma','Setează o alarmă pe telefon.',{'ora':'string'}),
    lambda r:{'ora':r.choice(ORE)},lambda a:f'să pună o alarmă la {a["ora"]}'),
 'calculeaza_traseu':(T('calculeaza_traseu','Calculează traseul cu mașina între două localități.',{'de_la':'string','pana_la':'string'}),
    lambda r:dict(zip(['de_la','pana_la'],r.sample(ORASE,2))),lambda a:f'să calculeze drumul cu mașina de la {a["de_la"]} până la {a["pana_la"]}'),
 'comanda_produs':(T('comanda_produs','Comandă un produs de la furnizor.',{'produs':'string','cantitate':'integer'}),
    lambda r:{'produs':r.choice(PRODUSE),'cantitate':r.choice([2,3,4,5,6,10,12,20,25,50])},lambda a:f'să comande {a["cantitate"]} bucăți de {a["produs"]} (cantitatea scrisă cu cifre)'),
 'reda_muzica':(T('reda_muzica','Pornește muzică de la un artist.',{'artist':'string'}),
    lambda r:{'artist':r.choice(ARTISTI)},lambda a:f'să pună muzică de la {a["artist"]}'),
 'curs_valutar':(T('curs_valutar','Spune cursul valutar de azi pentru o monedă, față de leu.',{'moneda':'string'}),
    lambda r:{'moneda':r.choice(MONEDE)},lambda a:f'să spună cursul de azi la {a["moneda"]}'),
 'cauta_pe_internet':(T('cauta_pe_internet','Caută pe internet.',{'cautare':'string'}),
    lambda r:{'cautare':r.choice(CAUTARI)},lambda a:f'să caute pe internet {a["cautare"]}'),
}
def norm(x):return unicodedata.normalize('NFC',str(x)).lower()
def are(q,v):
    q=norm(q);v=norm(v)
    if v in q:return True
    if re.fullmatch(r'\d\d:\d\d',v) and (v.lstrip('0') in q or v.replace(':','.') in q):return True
    return False
def job(k):
    r=random.Random(1000+k);tip=['dubla']*7+['aceeasi_de_doua_ori']*2+['simpla']*4;tip=tip[k%len(tip)]
    if tip=='dubla':nume=r.sample(list(U),2)
    elif tip=='aceeasi_de_doua_ori':nume=[r.choice(['seteaza_alarma','curs_valutar','calculeaza_traseu','reda_muzica'])]*2
    else:nume=[r.choice(list(U))]
    args=[];
    for n in nume:
        a=U[n][1](r)
        while a in args:a=U[n][1](r)
        args.append(a)
    cer='; și '.join(U[n][2](a) for n,a in zip(nume,args))
    p=(f'Scrie o singură cerere firească, în limba română, pe care un om o trimite asistentului de pe telefonul lui. Omul îi cere {cer}. '
       'Folosește exact aceste nume, ore și valori. Scrie-o cum ar vorbi un om, nu ca o listă. Doar cererea, fără ghilimele și fără explicații.')
    try:c=S.ask([{'role':'user','content':p}],0.8,200)
    except Exception:return None
    q=(c['message'].get('content') or '').strip().strip('„”"')
    if c.get('finish_reason')!='stop' or not 15<len(q)<500 or '\n' in q:return None
    if not all(are(q,v) for a in args for v in a.values()):return None
    rz=C.verifica(q)
    if rz['sedila'] or greseli(rz):return None
    alte=[x for x in U if x not in nume];tools=[U[n][0] for n in dict.fromkeys(nume)]+[U[x][0] for x in r.sample(alte,r.randint(1,3))];r.shuffle(tools)
    calls=[{'type':'function','function':{'name':n,'arguments':a}} for n,a in zip(nume,args)]
    return {'tip':tip,'tools':tools,'messages':[{'role':'user','content':q},{'role':'assistant','content':'','tool_calls':calls}]}
N=int(sys.argv[1]) if len(sys.argv)>1 else 700
OUT=H+'/etapa3/unelte.jsonl'
if os.path.exists(OUT) and sum(1 for _ in open(OUT))>=N:print('GATA unelte (deja facute)');raise SystemExit
opreste=S.porneste('unelte3')
try:
    out=[];vazute=set()
    with ThreadPoolExecutor(16) as e:
        for f in as_completed([e.submit(job,k) for k in range(int(N*1.8))]):
            x=f.result()
            if x and x['messages'][0]['content'] not in vazute:vazute.add(x['messages'][0]['content']);out.append(x)
finally:opreste()
open(OUT,'w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in out[:N])+'\n')
from collections import Counter
print('GATA unelte',len(out[:N]),dict(Counter(x['tip'] for x in out[:N])),flush=True)
