# Pasaje curate din Wikipedia pentru intrebari ancorate (etapa 2); sare peste cele folosite in etapa 1.
import gzip,glob,json,random,re,sys,os,unicodedata
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.dirname(H))
import corector as C
N=int(sys.argv[1]);out=[];vazute=0
fol={json.loads(l)['text'][:200] for l in open(H+'/etapa1/wikipedia.jsonl')}
fs=sorted(glob.glob(H+'/wikipedia-ro/data/*.txt.gz'));random.Random(11).shuffle(fs)
for f in fs:
    for line in gzip.open(f,'rt',encoding='utf-8'):
        t=unicodedata.normalize('NFC',line.strip()).replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț')
        t=re.sub(r'==+[^=]+==+','\n',t);t=re.sub(r'[ \t]+',' ',t).strip()
        if not(900<len(t)<30000) or t[:200] in fol:continue
        vazute+=1;t=t[:2400];t=t[:t.rfind('.')+1] if '.' in t[700:] else t
        if len(t)<700 or t.count('ă')+t.count('ș')+t.count('ț')+t.count('î')+t.count('â')<len(t)/60:continue
        r=C.verifica(t)
        if r['cuvinte']>100 and len(r['necunoscute'])<=1 and len(r['englezesti'])<=1 and not r['alt_alfabet']:out.append({'text':t})
        if len(out)>=N*3:break
    if len(out)>=N*3:break
random.Random(13).shuffle(out)
with open(H+'/etapa2/pasaje.jsonl','w',encoding='utf-8') as o:
    for x in out[:N]:o.write(json.dumps(x,ensure_ascii=False)+'\n')
print('vazute',vazute,'curate',len(out),'pastrate',min(N,len(out)))
