#!/bin/sh
# Reia etapa 2 cand Mac-ul e liber 10 minute la rand (oMLX fara model, fara DAW/OBS). Repeta daca e oprita iar.
cd "$(dirname "$0")"
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}"; }
i=0; while [ $i -lt 10 ] && { [ ! -f antrenament/etapa2/final/adapters.safetensors ] || ! grep -q "GATA etapa 2" etapa2.log; }; do i=$((i+1))
  n=0; while [ $n -lt 30 ]; do sleep 20; if liber; then n=$((n+1)); else n=0; fi; done
  echo "$(date +%H:%M) Mac liber de 10 minute: reiau" >> etapa2.log
  ./noapte2.sh
done
