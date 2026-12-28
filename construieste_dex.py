# Citeste exportul oficial dexonline. Scrie forme.tsv: forma (fara accent, ș/ț corecte) <TAB> frecventa maxima a cuvantului de baza.
import gzip,re,sys,unicodedata
src,out=sys.argv[1],sys.argv[2]
S=r"'((?:[^'\\]|\\.)*)'"
N=r"(-?[0-9.eE+-]+|NULL)"
inf=re.compile(r"\(\d+,"+S+","+S+","+S+",(\d+),")                     # InflectedForm: id,form,formNoAccent,formUtf8General,lexemeId
lex=re.compile(r"\((\d+),"+S+","+S+","+S+","+S+","+N+","+S+r",\d+,\d+,"+N+",")  # Lexeme: id,form,formNoAccent,utf8,reverse,number,description,noAccent,consistentAccent,frequency
def norm(w):
    w=unicodedata.normalize('NFC',w.replace("\\'","'").replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț'))
    return w.strip().lower()
freq={};pairs=[]
with gzip.open(src,'rt',encoding='utf-8',errors='replace') as f:
    for line in f:
        if line.startswith('INSERT INTO `Lexeme` VALUES'):
            for m in lex.finditer(line):
                fr=m.group(8);freq[int(m.group(1))]=float(fr) if fr not in('NULL','') else 0.0
                pairs.append((norm(m.group(3)),int(m.group(1))))
        elif line.startswith('INSERT INTO `InflectedForm` VALUES'):
            for m in inf.finditer(line):pairs.append((norm(m.group(2)),int(m.group(4))))
best={}
for w,l in pairs:
    if not w or len(w)>=50:continue
    fr=freq.get(l,0.0)
    if fr>best.get(w,-1):best[w]=fr
with open(out,'w',encoding='utf-8') as o:
    for w in sorted(best):o.write(f"{w}\t{best[w]:.3f}\n")
print('cuvinte de baza',len(freq),'forme',len(best))
