#!/bin/sh
# Ruleaza test4 pe etichetele date (eticheta=folder adaptor sau "baza"), doar cand Mac-ul e liber.
cd "$(dirname "$0")"
liber(){ curl -s http://127.0.0.1:8000/health | grep -q '"loaded_count":0' && ! pgrep -xq "${PROGRAME_PAZA:-Logic Pro|Ableton Live|Cubase|OBS}" && ! pgrep -f "Blender.app/Contents/MacOS/Blender -b" >/dev/null; }
for t in "$@"; do
  grep -q '"corecte"' test4-$t.log 2>/dev/null && continue
  liber || { echo "Mac folosit, nu pornesc test4 $t"; exit 1; }
  if [ "$t" = baza ]; then python3 -I test4.py baza > test4-baza.log 2>&1
  else python3 -I test4.py $t "$PWD/../antrenament/$t/final" > test4-$t.log 2>&1; fi
  echo "gata test4 $t"
done
