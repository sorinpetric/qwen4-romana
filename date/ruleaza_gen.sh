#!/bin/sh
# porneste generatorul si il opreste daca folosesti oMLX sau un program audio/video
cd "$(dirname "$0")/.."
MOD=${MOD:-} python3 -I genereaza2.py "${1:-1500}" >> etapa2/genereaza.log 2>&1 &
G=$!
while kill -0 $G 2>/dev/null; do
  sleep 20
  if ! curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' || pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}"; then
    echo "$(date +%H:%M) Mac-ul e folosit: opresc" >> etapa2/genereaza.log; touch STOP; kill -TERM $G
  fi
done
wait $G; echo "$(date +%H:%M) generator oprit" >> etapa2/genereaza.log
