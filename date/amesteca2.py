# Amesteca datele etapei 2: raspunsuri ancorate, ~500 de refuzuri cinstite, conversatii libere, Wikipedia.
# Tine deoparte pentru test toate exemplele a 30 de pasaje (nevazute la antrenament).
import json,random,re,os
H=os.path.dirname(os.path.abspath(__file__));E=H+'/etapa2/'
FAPTE=re.compile(r'excursi|vacanț|vizit|călători|obiectiv|festival|tradiți|obicei|istori|muzeu|cetat|castel|monument|traseu|oraș|stațiun|recomand.*(loc|restaurant|carte|film)|cine a fost|în ce an',re.I)
conv=[json.loads(l) for l in open(E+'conversatii.jsonl',encoding='utf-8')]
txt=lambda c:c['messages'][0]['content'].split('\n\n')[0] if c['tip']!='liber' else None
pas=sorted({txt(c) for c in conv if c['tip']!='liber'});random.Random(21).shuffle(pas);dep=set(pas[:30])
test=[c for c in conv if txt(c) in dep];conv=[c for c in conv if txt(c) not in dep]
anc=[c for c in conv if c['tip']=='ancorat'];lip=[c for c in conv if c['tip']=='lipsa'];lib=[c for c in conv if c['tip']=='liber']
n0=len(lib);lib=[c for c in lib if not FAPTE.search(c['messages'][0]['content'])]
random.Random(22).shuffle(lip);lip=lip[:500]
wiki=[json.loads(l) for l in open(H+'/etapa1/wikipedia.jsonl',encoding='utf-8')]
toate=[{'messages':c['messages']} for c in anc+lip+lib]+wiki;random.Random(23).shuffle(toate)
open(E+'antrenament.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in toate)+'\n')
open(E+'test_ancorat.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in test)+'\n')
print(f'ancorate {len(anc)} refuzuri {len(lip)} libere {len(lib)} (scoase cu fapte {n0-len(lib)}) wikipedia {len(wiki)} total {len(toate)}; test ancorat {len(test)} din 30 de pasaje')
