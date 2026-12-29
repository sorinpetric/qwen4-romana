# Qwen4 în română

Un adaptor LoRA care îl învață pe **Qwen4-35B-A3B** să scrie româna corect: fără cuvinte inventate, fără engleză amestecată, cu diacritice corecte. Antrenamentul se face integral pe un Mac (Apple Silicon), cu oMLX și MLX.

> Antrenamentul s-a încheiat cu etapa 4. Adaptorul final urmează să fie publicat separat pe Hugging Face, cu licență necomercială (vezi „Licență”).

## Ideea

Modelul rămâne neschimbat. Peste el se antrenează un adaptor mic, care poate fi pornit sau oprit oricând în oMLX.

1. **Corectorul** (`corector.py`) verifică fiecare cuvânt în formele flexionare din [dexonline](https://dexonline.ro) (circa 1,5 milioane de forme). Semnalează cuvintele inexistente, engleza pusă aiurea, sedilele (ş/ţ în loc de ș/ț) și alte alfabete.
2. **Datele** vin din trei surse:
   - texte scrise de oameni: Wikipedia în română și fineweb2 (filtrate cu corectorul);
   - răspunsuri scrise chiar de Qwen, păstrate doar dacă trec de corector;
   - întrebări despre un text dat, la care Qwen răspunde doar din text sau spune cinstit „textul nu conține informația”.
3. **Antrenamentul** (`antrenament/train_ro.py`) este un LoRA pe straturile de atenție și pe expertul comun, cu modelul cuantizat pe 8 biți. Se poate relua oricând de la ultimul punct salvat.
4. **Testele** (`teste/`) rulează aceleași întrebări nevăzute la antrenament, cu și fără adaptor. Testul principal este `teste/test4.py`:
   - 200 de cereri reale nevăzute: măsoară cuvintele inventate și englezești, răspunsurile care se repetă, cele care copiază cererea și cele prea scurte;
   - 88 de întrebări pe un text dat: răspunde doar din text și spune cinstit când informația lipsește;
   - 30 de cazuri de unelte, inclusiv cereri cu informații lipsă, unde modelul trebuie să întrebe, nu să inventeze.

## Rezultate (test4)

| | Qwen4 fără adaptor | Etapa 1 | Etapa 2 | Etapa 3 | **Etapa 4 (finală)** |
|---|---|---|---|---|---|
| Răspunsuri care se repetă (din 200) | 2 | 3 | 8 | 40 | **8** |
| Copiază cererea | 0 | 0 | 1 | 8 | **1** |
| Sub 20 de cuvinte | 3 | 5 | 3 | 32 | **3** |
| Cuvinte inventate, la mie (răspunsuri libere) | 10,1 | 9,4 | 8,7 | 3,3 | **8,3** |
| Cuvinte inventate, la mie (răspunsuri pe un text) | – | – | 1,4 | 1,6 | **1,3** |
| Cuvinte englezești, la mie | 31,8* | 6,7 | 4,5 | 2,8 | **6,2** |
| Spune că textul nu conține informația | 11/22 | 16/22 | 22/22 | 21/22 | **22/22** |
| Refuză degeaba | 1/66 | 0/66 | 1/66 | 2/66 | **2/66** |
| Unelte corecte | 24/30 | 27/30 | 27/30 | 26/30 | **29/30** |

\*Modelul de bază are un răspuns stricat care repetă „should” de peste o mie de ori.

Etapele, pe scurt:
- **Etapa 1:** răspunsuri scrise de Qwen și verificate de corector.
- **Etapa 2:** întrebări ancorate în texte din Wikipedia și fineweb2.
- **Etapa 3** (abandonată): a adăugat răspunsuri OpenLLM-Ro și text brut din fineweb2. Pe corector arăta cel mai bine, dar la test4 se repeta în 40 din 200 de răspunsuri. Lecția: o etapă se judecă după test4, nu doar după corector.
- **Etapa 4** (finală): pornește din etapa 2. Folosește doar cererile oamenilor din OpenLLM-Ro (norobots, oasst), iar răspunsurile le scrie Qwen și le corectează cu ajutorul corectorului. Are și exemple de unelte: cereri cu informații lipsă, completări și acțiuni pe care nu le poate face.

Englezeștile rămase sunt mai ales termeni tehnici la cererile despre cod.

## Ce trebuie

- Un Mac cu Apple Silicon și multă memorie unificată (antrenamentul a ajuns la circa 120 GB).
- oMLX, cu modelul `Qwen4-35B-A3B-oQ8e-mtp`. Calea modelelor se dă prin variabila `QWEN_MODEL_DIR`.
- Exportul public dexonline, transformat cu `construieste_dex.py`.

## Cum poți ajuta

Cel mai valoros lucru e un vorbitor nativ care citește și spune „asta nu sună românește”. Deschide un issue cu exemplul greșit și varianta corectă. Este binevenită și o listă de termeni tehnici care trebuie acceptați.

## Regulă

Datele de antrenament conțin doar texte scrise de oameni și texte scrise de Qwen însuși. Nu conțin texte generate de alte modele comerciale.

## Licență

Codul din acest depozit este publicat sub licența [Apache 2.0](LICENSE). Datele nu sunt publicate, dar codul le poate reface din sursele publice.

Adaptorul va fi publicat sub **CC-BY-NC-4.0**: îl poți folosi și studia, dar nu în scop comercial. Restricția vine de la cererile din OpenLLM-Ro, care au licență necomercială. Celelalte surse sunt Wikipedia (CC-BY-SA), fineweb2 (ODC-BY), dexonline și Qwen4 (Apache 2.0).
