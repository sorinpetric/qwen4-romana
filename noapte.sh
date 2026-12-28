#!/bin/sh
# Etapa 1, automat: asteapta generatorul, amesteca datele, antreneaza, apoi testeaza fara si cu reparatie.
# Orice pas se opreste daca folosesti oMLX sau porneste un program audio/video (lista in PROGRAME_PAZA).
cd "$(dirname "$0")"; L=etapa1.log
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}"; }
pazeste(){ while kill -0 $1 2>/dev/null; do sleep 20; liber || { echo "$(date +%H:%M) Mac-ul e folosit: opresc pasul" >> $L; kill -TERM $1; }; done; wait $1; }
echo "$(date +%H:%M) astept generatorul" >> $L
while pgrep -f "genereaza.py [0-9]" >/dev/null; do sleep 30; done
N=$(wc -l < date/etapa1/conversatii.jsonl); echo "$(date +%H:%M) conversatii curate: $N" >> $L
[ "$N" -lt 1000 ] && { echo "prea putine conversatii, ma opresc" >> $L; exit 1; }
python3 -I date/amesteca.py >> $L 2>&1
ROWS=$(wc -l < date/etapa1/antrenament.jsonl); STEPS=$((ROWS/4))
liber || { echo "Mac folosit, nu pornesc antrenamentul" >> $L; exit 1; }
echo "$(date +%H:%M) antrenament: $ROWS exemple, $STEPS pasi" >> $L
antrenament/ruleaza.sh antrenament/train_ro.py --data date/etapa1/antrenament.jsonl --out antrenament/etapa1 --steps $STEPS --accum 4 --max-len 1024 --save-every 50 > antrenament/etapa1.log 2>&1 &
pazeste $!
grep -E "GATA|OPRIT|Error|Traceback" antrenament/etapa1.log | tail -3 >> $L
[ -f antrenament/etapa1/final/adapters.safetensors ] || { echo "antrenamentul nu s-a terminat" >> $L; exit 1; }
cd teste
liber && { python3 -I evalueaza.py fara > eval-fara.log 2>&1 & pazeste $!; }
liber && { python3 -I evalueaza.py etapa1 "$PWD/../antrenament/etapa1/final" > eval-etapa1.log 2>&1 & pazeste $!; }
liber && { python3 -I agent_test.py etapa1 "$PWD/../antrenament/etapa1/final" > agent-etapa1.log 2>&1 & pazeste $!; }
cd ..; echo "$(date +%H:%M) GATA etapa 1" >> $L
tail -1 teste/eval-fara.log >> $L; tail -1 teste/eval-etapa1.log >> $L
