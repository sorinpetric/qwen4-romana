#!/bin/sh
# Porneste etapa 4 si o reia cand Mac-ul e liber 10 minute la rand (oMLX fara model, fara DAW/OBS, fara randare Blender). Cel mult 15 incercari.
cd "$(dirname "$0")"
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}" && ! pgrep -f "Blender.app/Contents/MacOS/Blender -b" >/dev/null; }
i=0; while [ $i -lt 15 ] && ! grep -q "GATA etapa 4" etapa4.log 2>/dev/null; do i=$((i+1))
  [ $i -gt 1 ] && { n=0; while [ $n -lt 30 ]; do sleep 20; if liber; then n=$((n+1)); else n=0; fi; done; echo "$(date +%H:%M) Mac liber de 10 minute: reiau" >> etapa4.log; }
  ./noapte4.sh
done
