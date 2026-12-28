# Alege fragmente curate din Wikipedia romaneasca: diacritice corecte, fara cuvinte necunoscute, 800-3500 caractere.
import gzip,glob,json,random,re,sys,os,unicodedata
H=os.path.dirname(os.path.abspath(__file__));sys.path.insert(0,os.path.dirname(H))
import corector as C
N=int(sys.argv[1]);out=[];vazute=0
fs=sorted(glob.glob(H+'/wikipedia-ro/data/*.txt.gz'));random.Random(3).shuffle(fs)
for f in fs:
    for line in gzip.open(f,'rt',encoding='utf-8'):
        t=unicodedata.normalize('NFC',line.strip()).replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț')
        t=re.sub(r'==+[^=]+==+','\n',t);t=re.sub(r'[ \t]+',' ',t).strip()
        if not(1200<len(t)<20000):continue
        vazute+=1;t=t[:3500];t=t[:t.rfind('.')+1] if '.' in t[800:] else t
        if t.count('ă')+t.count('ș')+t.count('ț')+t.count('î')+t.count('â')<len(t)/60:continue
        r=C.verifica(t)
        if r['cuvinte']>120 and len(r['necunoscute'])<=1 and len(r['englezesti'])<=1 and not r['alt_alfabet']:out.append({'text':t})
        if len(out)>=N*4:break
    if len(out)>=N*4:break
random.Random(5).shuffle(out);json.dump
with open(H+'/etapa1/wikipedia.jsonl','w',encoding='utf-8') as o:
    for x in out[:N]:o.write(json.dumps(x,ensure_ascii=False)+'\n')
print('vazute',vazute,'curate',len(out),'pastrate',min(N,len(out)))
