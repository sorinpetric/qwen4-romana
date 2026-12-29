# Amesteca datele etapei 3: texte umane (OpenLLM-Ro cu nota 5, completat cu 4, fineweb2), exemple de unelte,
# plus o parte din datele etapei 2, ca sa nu uite ce a invatat. Pasajele de test ale etapei 2 raman deoparte.
import json,os,random
H=os.path.dirname(os.path.abspath(__file__));E=H+'/etapa3/'
L=lambda f:[json.loads(l) for l in open(f,encoding='utf-8') if l.strip()]
C=L(H+'/openllm-ro/curate.jsonl');note={x['i']:x['nota'] for x in L(E+'note_openllm.jsonl')}
cinci=[i for i,n in note.items() if n==5];patru=[i for i,n in note.items() if n==4];random.Random(51).shuffle(cinci);random.Random(56).shuffle(patru)
n5=len(cinci);cinci=(cinci+patru)[:2000]   # Qwen da rar 5: completam cu notele de 4
ol=[{'messages':C[i]['messages']} for i in cinci]
fw=L(E+'fineweb.jsonl');un=L(E+'unelte.jsonl')
tl=[x['tools'] for x in un];r=random.Random(52)
for x in ol[:200]:x['tools']=r.choice(tl)          # unelte disponibile, dar cererea nu are nevoie de ele: raspunde normal
conv=L(H+'/etapa2/conversatii.jsonl')
txt=lambda c:c['messages'][0]['content'].split('\n\n')[0] if c['tip']!='liber' else None
pas=sorted({txt(c) for c in conv if c['tip']!='liber'});random.Random(21).shuffle(pas);dep=set(pas[:30])
conv=[c for c in conv if txt(c) not in dep]
anc=[c for c in conv if c['tip']=='ancorat'];lip=[c for c in conv if c['tip']=='lipsa']
random.Random(53).shuffle(anc);random.Random(54).shuffle(lip)
rep=[{'messages':c['messages']} for c in anc[:900]+lip[:300]]
toate=ol+fw+[{'tools':x['tools'],'messages':x['messages']} for x in un]+rep;random.Random(55).shuffle(toate)
open(E+'antrenament.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in toate)+'\n')
print(f'openllm: {len(ol)} ({min(n5,len(ol))} cu nota 5, restul cu 4) (din {len(note)} notate; 200 cu unelte nefolosite), fineweb {len(fw)}, unelte {len(un)}, din etapa 2: {len(rep)}; total {len(toate)}')
