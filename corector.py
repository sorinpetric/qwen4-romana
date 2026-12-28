"""Corector romanesc pe dictionarul dexonline (forme.tsv).
Pentru fiecare text numara: cuvinte necunoscute (lipsesc din dexonline), cuvinte rare/suspecte (exista doar
ca forme foarte rare), litere cu sedila (ş ţ in loc de ș ț) si caractere din alte alfabete.
Folosire: python3 corector.py fisier.txt [mai multe]   sau   ... | python3 corector.py -
Textele separate cu \\x01eticheta\\x02 sunt raportate separat."""
import re,sys,os,json,unicodedata
H=os.path.dirname(os.path.abspath(__file__))
F={}
for l in open(os.path.join(H,'dex','forme.tsv'),encoding='utf-8'):
    w,_,f=l.rstrip('\n').partition('\t');F[w]=float(f or 0)
RAR=0.2
# termeni tehnici/englezesti uzuali in audio, video, IT si sport: nu sunt greseli de limba romana
TEH=set('''ok live stream streamer streameri streamul streaming mix mixul mixuri master mastering masterul gain staging plugin pluginul pluginuri daw cubase nuendo luna logic apollo uad obs tiktok sony bitrate fps hdr lut softbox reverb reverbul delay delayul compressor attack release threshold ratio sidechain bassline punch feel smooth makeup bypass preset presetul presetări setup setupul workflow workflowul feedback brand branding post postare hashtag reel reels story stories like likeuri follow followeri online offline email emailul app aplicație api mcp ai llm qwen omlx mlx mac macos ios iphone ipad usb wifi bluetooth hardware software laptop desktop chat chatul prompt promptul token tokeni podcast vlog youtube instagram facebook whatsapp google pdf png jpg mp3 wav hz khz db ms dsp cpu gpu ram ssd kbps encoder preamp mirrorless overdubbing downscale'''.split())
ARTENG=re.compile(r"^[a-z]+(-[a-z]+)*-(ul|ului|urile|urilor|uri|le|lui|a|ei|ii|ul)$")
EW=set('''the and with only because which just really what when where this that these those your you we they them their its is are was were be been have has had do does did not no yes from for into over under about after before then than there here very more most some any all each every other such own same so too can will would should could may might must shall it's don't you're what's i'm let's still also even while if else both either neither of on in at by to as an or nor but up down out off again further once why how who whom whose through during above below between against without within along across behind beyond plus except near around'''.split())
try: DICT_EN={l.strip().lower() for l in open('/usr/share/dict/words',encoding='utf-8',errors='ignore')}
except OSError: DICT_EN=set()
def ENG(w):
    b=w.replace("'s","")
    return w in EW or w.endswith("'s") or b in DICT_EN or (b.endswith('s') and b[:-1] in DICT_EN) or (b.endswith('ing') and b[:-3] in DICT_EN) or (b.endswith('ed') and b[:-2] in DICT_EN)
CLIT=re.compile(r"^(s|n|l|m|ți|i|v|ne|le|mi|ți|și|într|dintr|printr|c|ce|să|nu|o|un|-)$")
def ok(w):
    if w in F: return F[w]
    return None
def verifica(text):
    t=unicodedata.normalize('NFC',text)
    t=re.sub(r'```.*?```','',t,flags=re.S);t=re.sub(r'`[^`]*`','',t);t=re.sub(r'https?://\S+','',t)
    sed=len(re.findall('[şţŞŢ]',t))
    strain=re.findall(r'[\u0400-\u04ff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af\u0e00-\u0e7f]+',t)
    t=t.replace('ş','ș').replace('ţ','ț').replace('Ş','Ș').replace('Ţ','Ț')
    nec=[];rar=[];eng=[];n=0
    for m in re.finditer(r"[A-Za-zĂÂÎȘȚăâîșțÁÉÍÓÚáéíóúäöüß]+(?:[-’'][A-Za-zĂÂÎȘȚăâîșț]+)*",t):
        w=m.group(0);n+=1
        if len(w)<2 or w.isupper(): continue
        lw=w.lower().replace('’',"'")
        if lw in TEH: continue
        st=m.start();prev=t[max(0,st-2):st]
        if w[0].isupper() and not re.search(r'(^|[.!?:\n]\s*)$',t[max(0,st-3):st]) and ok(lw) is None: continue  # nume proprii in mijlocul propozitiei
        f=ok(lw)
        if '-' in lw:
            parts=lw.split('-')
            if all(ok(p) is not None or CLIT.match(p) or p in TEH for p in parts): f=1.0
            elif ARTENG.match(lw): f=1.0      # termen englezesc cu articol romanesc: setup-ul, bitrate-uri
        if f is None and ENG(lw): eng.append(w); continue
        if f is None: nec.append(w)
        elif f<RAR and lw not in TEH: rar.append(w)
    return dict(cuvinte=n,necunoscute=nec,rare=rar,englezesti=eng,sedila=sed,alt_alfabet=strain)
def raport(et,text):
    r=verifica(text);k=max(r['cuvinte'],1)
    print(f"{et}: {r['cuvinte']} cuvinte | inventate {len(r['necunoscute'])} ({1000*len(r['necunoscute'])/k:.1f}‰) | rare {len(r['rare'])} ({1000*len(r['rare'])/k:.1f}‰) | englezesti {len(r['englezesti'])} | sedile {r['sedila']} | alt alfabet {len(r['alt_alfabet'])}")
    print('   inventate:',' '.join(r['necunoscute'][:40]));print('   rare:',' '.join(r['rare'][:25]));print('   englezesti:',' '.join(r['englezesti'][:25]));return r
if __name__=='__main__':
    for p in sys.argv[1:]:
        s=sys.stdin.read() if p=='-' else open(p,encoding='utf-8').read()
        if '\x01' in s:
            for b in s.split('\x01')[1:]:
                et,_,tx=b.partition('\x02');raport(et,tx)
        else: raport(os.path.basename(p),s)
