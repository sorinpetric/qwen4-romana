"""ETAPA 4, pasul 2: exemplele de unelte pe care etapa 3 le gresea la test4.
- lipsa: cererea nu are toate valorile obligatorii -> asistentul intreaba ce lipseste, NU inventeaza (etapa 3 punea 2 persoane, 19:00).
- completare: dupa intrebare, omul da restul -> apelul complet, cu valorile din toata conversatia.
- fara_unealta: omul cere o actiune pentru care nu exista unealta (anulare, e-mail, taxi) -> spune simplu ca nu poate, fara apel.
Aceleasi unelte ca la etapa 3 (altele decat cele din test). Cererile si raspunsurile le scrie Qwen; apelurile le construieste codul.
Iesire: etapa4/unelte.jsonl"""
import json,os,random,re,sys
from concurrent.futures import ThreadPoolExecutor,as_completed
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,H);sys.path.insert(0,os.path.dirname(H))
s=open(H+'/unelte3.py').read();exec(s[:s.index('N=int(')])   # U, are(), greseli, C, S
CAMPURI={'adauga_in_calendar':{'titlu':'titlul evenimentului','zi':'ziua','ora':'ora'},
 'calculeaza_traseu':{'de_la':'localitatea de plecare','pana_la':'destinația'},
 'comanda_produs':{'produs':'produsul','cantitate':'cantitatea'}}
DESC={'adauga_in_calendar':lambda a:'să adauge un eveniment în calendar'+(f' („{a["titlu"]}”)' if 'titlu' in a else '')+(f', {a["zi"]}' if 'zi' in a else '')+(f', la ora {a["ora"]}' if 'ora' in a else ''),
 'calculeaza_traseu':lambda a:'să calculeze un traseu cu mașina'+(f' de la {a["de_la"]}' if 'de_la' in a else '')+(f' până la {a["pana_la"]}' if 'pana_la' in a else ''),
 'comanda_produs':lambda a:'să comande de la furnizor'+(f' {a["cantitate"]} bucăți' if 'cantitate' in a else '')+(f' de {a["produs"]}' if 'produs' in a else ' ceva')}
FARA=['să anuleze rezervarea de diseară','să trimită un e-mail contabilei','să cheme un taxi','să plătească factura la curent','să posteze pe Facebook anunțul turneului',
 'să sune la furnizorul de carne','să rezerve bilete de avion spre Londra','să șteargă evenimentul de mâine din calendar','să trimită factura pe WhatsApp','să comande pizza acasă']
def curat(t):
    t=(t or '').strip().strip('„”"')
    return t if t and '\n' not in t and not greseli(C.verifica(t)) and not C.verifica(t)['sedila'] else None
def q_(p,mx=200,temp=0.8):
    c=S.ask([{'role':'user','content':p}],temp,mx)
    return curat(c['message'].get('content')) if c.get('finish_reason')=='stop' else None
def unelte(r,nume):
    alte=[x for x in U if x not in nume];t=[U[n][0] for n in nume]+[U[x][0] for x in r.sample(alte,r.randint(1,3))];r.shuffle(t);return t
def job(k):
    r=random.Random(4000+k);tip=['lipsa']*3+['completare']*2+['fara_unealta']*2;tip=tip[k%len(tip)]
    try:
        if tip=='fara_unealta':
            act=r.choice(FARA);tools=unelte(r,[]) if False else [U[x][0] for x in r.sample(list(U),r.randint(2,4))]
            q=q_(f'Scrie o singură cerere firească, în limba română, prin care un om îi cere asistentului de pe telefon {act}. Doar cererea, fără ghilimele.')
            if not q:return None
            nm=', '.join(t['function']['name'] for t in tools)
            a=q_(f'Ești asistentul de pe telefon. Omul ți-a cerut: „{q}”. Uneltele tale sunt doar: {nm}; niciuna nu poate face asta. '
                 'Răspunde-i scurt și firesc, în 1–2 propoziții, că nu poți face asta direct, și, dacă se potrivește, ce poate face el. Doar răspunsul.',160,0.5)
            if not a or len(a)>400:return None
            return {'tip':tip,'tools':tools,'messages':[{'role':'user','content':q},{'role':'assistant','content':a}]}
        n=r.choice(list(CAMPURI));a=U[n][1](r);ch=list(CAMPURI[n])
        lips=r.sample(ch,r.randint(1,len(ch)-1)) if len(ch)>2 else [r.choice(ch)]
        dat={x:a[x] for x in ch if x not in lips}
        q=q_(f'Scrie o singură cerere scurtă și firească, în limba română, prin care un om îi cere asistentului de pe telefon {DESC[n](dat)}. '
             'Folosește exact aceste valori și nu adăuga altele (nu inventa oră, zi, cantitate sau loc). Doar cererea, fără ghilimele.')
        if not q or not all(are(q,v) for v in dat.values()):return None
        for x in lips:
            if are(q,a[x]):return None
        val=' '.join(str(v) for v in dat.values())
        if any(d not in val for d in re.findall(r'\d+',q)):return None                      # cifre inventate (ora, cantitate)
        mari=[w for w in re.findall(r'(?<=[a-zăâîșț,] )[A-ZĂÂÎȘȚ][\w-]+',q) if w not in val]
        if mari:return None                                                                # localitati sau nume inventate
        intr=q_(f'Ești asistentul de pe telefon. Omul ți-a cerut: „{q}”. Ca să faci asta îți lipsește: {" și ".join(CAMPURI[n][x] for x in lips)}. '
                'Pune-i o singură întrebare scurtă și firească prin care ceri doar ce lipsește. Doar întrebarea.',100,0.5)
        if not intr or not intr.endswith('?'):return None
        tools=unelte(r,[n])
        m=[{'role':'user','content':q},{'role':'assistant','content':intr}]
        if tip=='lipsa':return {'tip':tip,'tools':tools,'messages':m}
        rasp=q_(f'Un asistent l-a întrebat pe un om: „{intr}”. Scrie răspunsul scurt al omului, care dă exact aceste valori: '
                f'{", ".join(f"{CAMPURI[n][x]}: {a[x]}" for x in lips)}. Doar răspunsul, fără ghilimele.',80,0.8)
        if not rasp or not all(are(rasp,a[x]) for x in lips):return None
        return {'tip':tip,'tools':tools,'messages':m+[{'role':'user','content':rasp},{'role':'assistant','content':'','tool_calls':[{'type':'function','function':{'name':n,'arguments':a}}]}]}
    except Exception:return None
N=int(sys.argv[1]) if len(sys.argv)>1 else 350
os.makedirs(H+'/etapa4',exist_ok=True);OUT=H+'/etapa4/unelte.jsonl'
if os.path.exists(OUT) and sum(1 for _ in open(OUT))>=N:print('GATA unelte (deja facute)');raise SystemExit
opreste=S.porneste('unelte4')
try:
    out=[];vaz=set()
    with ThreadPoolExecutor(16) as e:
        for f in as_completed([e.submit(job,k) for k in range(int(N*2.5))]):
            x=f.result()
            if x and x['messages'][0]['content'] not in vaz:vaz.add(x['messages'][0]['content']);out.append(x)
finally:opreste()
random.Random(7).shuffle(out)
open(OUT,'w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in out[:N])+'\n')
from collections import Counter
print('GATA unelte',len(out[:N]),dict(Counter(x['tip'] for x in out[:N])),flush=True)
