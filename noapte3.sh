#!/bin/sh
# Etapa 3, automat: noteaza OpenLLM-Ro, alege fineweb2, face exemple de unelte, amesteca, antreneaza din adaptorul etapei 2, testeaza.
# Orice pas se opreste daca folosesti oMLX, porneste un program audio/video (lista in PROGRAME_PAZA) sau ruleaza o randare Blender.
# Fiecare pas sare peste ce e deja facut, deci scriptul se poate porni din nou oricand (reia3.sh).
cd "$(dirname "$0")"; L=etapa3.log; E=date/etapa3
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}" && ! pgrep -f "Blender.app/Contents/MacOS/Blender -b" >/dev/null; }
pazeste(){ while kill -0 $1 2>/dev/null; do sleep 20; liber || { echo "$(date +%H:%M) Mac-ul e folosit: opresc pasul" >> $L; kill -TERM $1; }; done; wait $1; }
pas(){ liber || { echo "$(date +%H:%M) Mac folosit, nu pornesc: $1" >> $L; exit 1; }; echo "$(date +%H:%M) pornesc: $1" >> $L; }
if ! grep -q "GATA note" $E/note.log 2>/dev/null; then pas "notele OpenLLM-Ro"; python3 -I date/noteaza3.py 8000 > $E/note.log 2>&1 & pazeste $!; grep -q "GATA note" $E/note.log || { echo "notele nu s-au terminat" >> $L; exit 1; }; fi
tail -1 $E/note.log >> $L
[ -s $E/fineweb.jsonl ] && [ "$(wc -l < $E/fineweb.jsonl)" -ge 1500 ] || { echo "$(date +%H:%M) aleg fineweb2" >> $L; venv/bin/python -I date/fineweb3.py 1500 > $E/fineweb.log 2>&1; tail -1 $E/fineweb.log >> $L; }
if ! grep -q "GATA unelte" $E/unelte.log 2>/dev/null; then pas "exemplele cu unelte"; python3 -I date/unelte3.py 700 > $E/unelte.log 2>&1 & pazeste $!; grep -q "GATA unelte" $E/unelte.log || { echo "uneltele nu s-au terminat" >> $L; exit 1; }; fi
tail -1 $E/unelte.log >> $L
[ -s $E/antrenament.jsonl ] || python3 -I date/amesteca3.py >> $L 2>&1
ROWS=$(wc -l < $E/antrenament.jsonl); STEPS=$((ROWS/4))
if [ ! -f antrenament/etapa3/final/adapters.safetensors ]; then
  pas "antrenamentul: $ROWS exemple, $STEPS pasi"
  antrenament/ruleaza.sh antrenament/train_ro.py --data $E/antrenament.jsonl --out antrenament/etapa3 --init antrenament/etapa2/final --lr 5e-5 --steps $STEPS --accum 4 --rank 32 --alpha 64 --max-len 2048 --save-every 50 >> antrenament/etapa3.log 2>&1 &
  pazeste $!
  grep -E "GATA|OPRIT|Error|Traceback" antrenament/etapa3.log | tail -2 >> $L
  [ -f antrenament/etapa3/final/adapters.safetensors ] || { echo "antrenamentul nu s-a terminat" >> $L; exit 1; }
fi
cd teste
grep -q inventate_la_mie eval-etapa3.log 2>/dev/null || { liber && { python3 -I evalueaza.py etapa3 "$PWD/../antrenament/etapa3/final" > eval-etapa3.log 2>&1 & pazeste $!; }; }
grep -q unelte_corecte agent-etapa3.log 2>/dev/null || { liber && { python3 -I agent_test.py etapa3 "$PWD/../antrenament/etapa3/final" > agent-etapa3.log 2>&1 & pazeste $!; }; }
grep -q inventate_la_mie eval-etapa3.log && grep -q unelte_corecte agent-etapa3.log || { echo "testele nu s-au terminat" >> ../$L; exit 1; }
cd ..; echo "$(date +%H:%M) GATA etapa 3" >> $L
tail -2 teste/eval-etapa3.log >> $L; grep unelte_corecte teste/agent-etapa3.log >> $L
