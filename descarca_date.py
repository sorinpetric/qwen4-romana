# Descarca fisierele alese dintr-un set de date Hugging Face si verifica fiecare fisier (SHA-256).
import json,os,sys,hashlib,subprocess as sp,urllib.request as u
R,dest,flt=sys.argv[1],sys.argv[2],sys.argv[3]
g=lambda x:json.load(u.urlopen('https://huggingface.co/api/datasets/'+x,timeout=60))
rev=g(R)['sha'];F=[f for f in g(f'{R}/tree/{rev}?recursive=true') if f['type']=='file' and f['path'].startswith(flt)]
print(R,rev,len(F),'fisiere',round(sum(f['size'] for f in F)/1e9,2),'GB',flush=True)
for f in F:
    p=os.path.join(dest,f['path']);os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p):
        sp.run(['curl','-sSfL','--retry','5','-C','-','-o',p+'.part',f'https://huggingface.co/datasets/{R}/resolve/{rev}/{f["path"]}'],check=True)
        os.rename(p+'.part',p)
    h=hashlib.sha256()
    with open(p,'rb') as r:
        while b:=r.read(1<<24):h.update(b)
    okk=h.hexdigest()==(f.get('lfs') or {}).get('oid',h.hexdigest())
    print('OK' if okk else 'GRESIT',f['path'],round(f['size']/1e6),'MB',flush=True)
    if not okk: os.remove(p)
print('GATA',R,flush=True)
