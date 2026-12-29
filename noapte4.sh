#!/bin/sh
# ETAPA 4: date noi (raspunsuri Qwen corectate + unelte: lipsa/completare/fara unealta), antrenament din etapa 2, test4.
cd "$(dirname "$0")"; L=etapa4.log; E=date/etapa4; mkdir -p $E
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}" && ! pgrep -f "Blender.app/Contents/MacOS/Blender -b" >/dev/null; }
pazeste(){ while kill -0 $1 2>/dev/null; do sleep 20; liber || { echo "$(date +%H:%M) Mac-ul e folosit: opresc pasul" >> $L; kill -TERM $1; }; done; wait $1; }
pas(){ liber || { echo "$(date +%H:%M) Mac folosit, nu pornesc: $1" >> $L; exit 1; }; echo "$(date +%H:%M) pornesc: $1" >> $L; }
if ! grep -q "GATA general" $E/general.log 2>/dev/null; then pas "raspunsurile generale"; python3 -I date/genereaza4.py 2400 > $E/general.log 2>&1 & pazeste $!; grep -q "GATA general" $E/general.log || { tail -1 $E/general.log >> $L; exit 1; }; fi
tail -1 $E/general.log >> $L
if ! grep -q "GATA unelte" $E/unelte.log 2>/dev/null; then pas "uneltele noi"; python3 -I date/unelte4.py 350 > $E/unelte.log 2>&1 & pazeste $!; grep -q "GATA unelte" $E/unelte.log || { echo "uneltele nu s-au terminat" >> $L; exit 1; }; fi
tail -1 $E/unelte.log >> $L
[ -s $E/antrenament.jsonl ] || python3 -I date/amesteca4.py >> $L 2>&1
ROWS=$(wc -l < $E/antrenament.jsonl); STEPS=$((ROWS/4))
if [ ! -f antrenament/etapa4/final/adapters.safetensors ]; then
  pas "antrenamentul: $ROWS exemple, $STEPS pasi"
  antrenament/ruleaza.sh antrenament/train_ro.py --data $E/antrenament.jsonl --out antrenament/etapa4 --init antrenament/etapa2/final --lr 5e-5 --steps $STEPS --accum 4 --rank 32 --alpha 64 --max-len 2048 --save-every 50 >> antrenament/etapa4.log 2>&1 &
  pazeste $!
  grep -E "GATA|OPRIT|Error|Traceback" antrenament/etapa4.log | tail -2 >> $L
  [ -f antrenament/etapa4/final/adapters.safetensors ] || exit 1
fi
cd teste
grep -q '"corecte"' test4-etapa4.log 2>/dev/null || { liber && { python3 -I test4.py etapa4 "$PWD/../antrenament/etapa4/final" > test4-etapa4.log 2>&1 & pazeste $!; }; }
grep -q '"corecte"' test4-etapa4.log || { echo "testul nu s-a terminat" >> ../$L; exit 1; }
cd ..; echo "$(date +%H:%M) GATA etapa 4" >> $L
