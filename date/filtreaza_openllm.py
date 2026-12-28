# Trece seturile OpenLLM-Ro (oasst, norobots, dolly) prin acelasi filtru ca datele generate; scrie openllm-ro/curate.jsonl
import json,os,sys,unicodedata,collections
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.dirname(H))
import corector as C
s=open(H+'/genereaza2.py').read();exec(s[s.index('SUF='):s.index('def curat')])   # imprumut, ABREV, greseli: aceleasi reguli
def norm(t):return unicodedata.normalize('NFC',t).replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț').strip()
def ok(t,minc):
    r=C.verifica(t);return r['cuvinte']>=minc and not greseli(r)
def conv(d,x):
    if d=='ro_sft_dolly':
        u=(x['context'].strip()+'\n\n' if x.get('context','').strip() else '')+x['instruction'];return [{'role':'user','content':u},{'role':'assistant','content':x['response']}]
    m=[{'role':{'prompter':'user'}.get(a['role'],a['role']),'content':a['content']} for a in x['messages']]
    return m
out=[];st=collections.Counter()
for d in ['ro_sft_oasst','ro_sft_norobots','ro_sft_dolly']:
    for x in json.load(open(H+f'/openllm-ro/{d}.json')):
        m=[{'role':a['role'],'content':norm(a['content'])} for a in conv(d,x)]
        st[d+' total']+=1
        if not m or m[-1]['role']!='assistant' or any(a['role'] not in('system','user','assistant') for a in m):continue
        if all(ok(a['content'],3 if a['role']!='assistant' else 15) for a in m):
            out.append({'sursa':d,'messages':m});st[d+' curate']+=1
with open(H+'/openllm-ro/curate.jsonl','w',encoding='utf-8') as o:
    for x in out:o.write(json.dumps(x,ensure_ascii=False)+'\n')
print(dict(st),'total',len(out))
