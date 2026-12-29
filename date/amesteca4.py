# Amesteca datele etapei 4. Fata de etapa 3: FARA raspunsurile OpenLLM-Ro si FARA fineweb ca text brut
# (de acolo veneau raspunsurile scurte, copiate si buclele). Raspunsurile generale le scrie Qwen, corectate.
import json,os,random
H=os.path.dirname(os.path.abspath(__file__));E=H+'/etapa4/'
L=lambda f:[json.loads(l) for l in open(f,encoding='utf-8') if l.strip()]
gen=L(E+'general.jsonl');u3=L(H+'/etapa3/unelte.jsonl');u4=L(E+'unelte.jsonl')
tl=[x['tools'] for x in u3];r=random.Random(62)
gen=[{'messages':x['messages']} for x in gen]
for x in gen[:200]:x['tools']=r.choice(tl)          # unelte disponibile, dar cererea nu are nevoie de ele
conv=L(H+'/etapa2/conversatii.jsonl')
txt=lambda c:c['messages'][0]['content'].split('\n\n')[0] if c['tip']!='liber' else None
pas=sorted({txt(c) for c in conv if c['tip']!='liber'});random.Random(21).shuffle(pas);dep=set(pas[:30])   # pasajele de test raman deoparte
conv=[c for c in conv if txt(c) not in dep]
anc=[c for c in conv if c['tip']=='ancorat'];lip=[c for c in conv if c['tip']=='lipsa']
random.Random(53).shuffle(anc);random.Random(54).shuffle(lip)
rep=[{'messages':c['messages']} for c in anc[:900]+lip[:300]]
un=[{'tools':x['tools'],'messages':x['messages']} for x in u3+u4]
toate=gen+un+rep;random.Random(63).shuffle(toate)
open(E+'antrenament.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in toate)+'\n')
print(f'general {len(gen)} (200 cu unelte nefolosite), unelte {len(u3)}+{len(u4)}, din etapa 2: {len(rep)}; total {len(toate)}')
