# Amesteca datele etapei 1: conversatii curate + fragmente Wikipedia; pastreaza 60 de conversatii deoparte pentru test.
import json,random,sys,os
H=os.path.dirname(os.path.abspath(__file__));E=H+'/etapa1/'
conv=[json.loads(l) for l in open(E+'conversatii.jsonl',encoding='utf-8')];wiki=[json.loads(l) for l in open(E+'wikipedia.jsonl',encoding='utf-8')]
import re
FAPTE=re.compile(r'excursi|vacanț|vizit|călători|obiectiv|festival|tradiți|obicei|istori|muzeu|cetat|castel|monument|traseu|oraș|stațiun|recomand.*(loc|restaurant|carte|film)|cine a fost|în ce an',re.I)
n0=len(conv);conv=[c for c in conv if not FAPTE.search(c['messages'][0]['content'])]
print('scoase cereri cu fapte de verificat (locuri, istorie, festivaluri):',n0-len(conv))
random.Random(11).shuffle(conv);test,conv=conv[:60],conv[60:]
toate=conv+wiki[:max(len(conv),300)];random.Random(12).shuffle(toate)
open(E+'antrenament.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in toate)+'\n')
open(E+'test_deoparte.jsonl','w',encoding='utf-8').write('\n'.join(json.dumps(x,ensure_ascii=False) for x in test)+'\n')
print('conversatii',len(conv),'wikipedia',len(toate)-len(conv),'total',len(toate),'deoparte pentru test',len(test))
