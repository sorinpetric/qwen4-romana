# Qwen4 în română

Un adaptor LoRA care îl învață pe **Qwen4-35B-A3B** să scrie româna corect: fără cuvinte inventate, fără engleză amestecată, cu diacritice corecte. Antrenamentul se face integral pe un Mac (Apple Silicon), cu oMLX și MLX.

> Proiect în lucru. Adaptorul nu e publicat încă: îl publicăm când rezultatele sunt bune.

## Ideea

Modelul rămâne neschimbat. Peste el se antrenează un adaptor mic, care poate fi pornit sau oprit oricând în oMLX.

1. **Corectorul** (`corector.py`) verifică fiecare cuvânt în formele flexionare din [dexonline](https://dexonline.ro) (circa 1,5 milioane de forme). Semnalează cuvintele inexistente, engleza pusă aiurea, sedilele (ş/ţ în loc de ș/ț) și alte alfabete.
2. **Datele** vin din trei surse:
   - texte scrise de oameni: Wikipedia în română și fineweb2 (filtrate cu corectorul);
   - răspunsuri scrise chiar de Qwen, păstrate doar dacă trec de corector;
   - întrebări despre un text dat, la care Qwen răspunde doar din text sau spune cinstit „textul nu conține informația”.
3. **Antrenamentul** (`antrenament/train_ro.py`) este un LoRA pe straturile de atenție și pe expertul comun, cu modelul cuantizat pe 8 biți. Se poate relua oricând de la ultimul punct salvat.
4. **Testele** (`teste/`) rulează aceleași întrebări nevăzute la antrenament, cu și fără adaptor, plus un test de agent (unelte, doi agenți).

## Rezultate până acum

| | Qwen4 fără adaptor | Etapa 1 |
|---|---|---|
| Cuvinte inventate, la mia de cuvinte | 8,9 | 6,9 |
| Cuvinte englezești, la mia de cuvinte | 5,7 | 4,4 |
| Unelte alese corect | 4 din 6 | 6 din 6 |

Etapa 2 (date ancorate în texte) și etapa 3 (texte umane din fineweb2) sunt în lucru.

## Ce trebuie

- Un Mac cu Apple Silicon și multă memorie unificată (antrenamentul a ajuns la circa 120 GB).
- oMLX, cu modelul `Qwen4-35B-A3B-oQ8e-mtp`. Calea modelelor se dă prin variabila `QWEN_MODEL_DIR`.
- Exportul public dexonline, transformat cu `construieste_dex.py`.

## Cum poți ajuta

Cel mai valoros lucru e un vorbitor nativ care citește și spune „asta nu sună românește”. Deschide un issue cu exemplul greșit și varianta corectă. Este binevenită și o listă de termeni tehnici care trebuie acceptați.

## Regulă

Datele de antrenament conțin doar texte scrise de oameni și texte scrise de Qwen însuși. Nu conțin texte generate de alte modele comerciale.

## Licență

Codul din acest depozit este publicat sub licența [Apache 2.0](LICENSE). Adaptorul și datele vor avea licențe separate, care respectă sursele folosite (Wikipedia, fineweb2, dexonline, Qwen4). Acestea vor fi anunțate la publicare.
