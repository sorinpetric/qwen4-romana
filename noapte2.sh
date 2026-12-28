#!/bin/sh
# Etapa 2, automat: asteapta conversatiile libere, amesteca, antreneaza (rang 32, texte pana la 2048 de tokeni), testeaza.
# Orice pas se opreste daca folosesti oMLX sau porneste un program audio/video (lista in PROGRAME_PAZA).
cd "$(dirname "$0")"; L=etapa2.log
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}"; }
pazeste(){ while kill -0 $1 2>/dev/null; do sleep 20; liber || { echo "$(date +%H:%M) Mac-ul e folosit: opresc pasul" >> $L; kill -TERM $1; }; done; wait $1; }
echo "$(date +%H:%M) astept generatorul" >> $L
while pgrep -f "genereaza2.py [0-9]" >/dev/null; do sleep 30; done
N=$(wc -l < date/etapa2/conversatii.jsonl); echo "$(date +%H:%M) exemple: $N" >> $L
[ "$N" -lt 4000 ] && { echo "prea putine exemple, ma opresc" >> $L; exit 1; }
python3 -I date/amesteca2.py >> $L 2>&1
ROWS=$(wc -l < date/etapa2/antrenament.jsonl); STEPS=$((ROWS/4))
liber || { echo "Mac folosit, nu pornesc antrenamentul" >> $L; exit 1; }
echo "$(date +%H:%M) antrenament: $ROWS exemple, $STEPS pasi" >> $L
antrenament/ruleaza.sh antrenament/train_ro.py --data date/etapa2/antrenament.jsonl --out antrenament/etapa2 --steps $STEPS --accum 4 --rank 32 --alpha 64 --max-len 2048 --save-every 50 > antrenament/etapa2.log 2>&1 &
pazeste $!
grep -E "GATA|OPRIT|Error|Traceback" antrenament/etapa2.log | tail -3 >> $L
[ -f antrenament/etapa2/final/adapters.safetensors ] || { echo "antrenamentul nu s-a terminat" >> $L; exit 1; }
cd teste
liber && { python3 -I evalueaza.py fara2 > eval-fara2.log 2>&1 & pazeste $!; }
liber && { python3 -I evalueaza.py etapa2 "$PWD/../antrenament/etapa2/final" > eval-etapa2.log 2>&1 & pazeste $!; }
liber && { python3 -I agent_test.py etapa2 "$PWD/../antrenament/etapa2/final" > agent-etapa2.log 2>&1 & pazeste $!; }
cd ..; echo "$(date +%H:%M) GATA etapa 2" >> $L
tail -2 teste/eval-fara2.log >> $L; tail -2 teste/eval-etapa2.log >> $L
