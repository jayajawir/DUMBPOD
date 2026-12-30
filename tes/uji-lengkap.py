"""Tes ujung ke ujung tanpa footage orang asli: dua suara buatan komputer + tiga video polos -> timeline.
Dipakai GitHub Actions di Windows, bisa juga di Mac. pakai: python tes/uji-lengkap.py FOLDER_KERJA [mesin/dumbpod.py]"""
import json,os,subprocess,sys,time,xml.etree.ElementTree as ET
D=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); MESIN=os.path.abspath(sys.argv[2]) if len(sys.argv)>2 else os.path.join(D,'mesin','dumbpod.py'); sys.path.insert(0,os.path.dirname(MESIN))
from alat import *
import numpy as np,soundfile as sf
T=os.path.join(os.path.abspath(sys.argv[1]),'Episode Tes #1 & kedua'); os.makedirs(T,exist_ok=True); os.environ['DUMBPOD_BAHASA']='en'
OBROLAN=[(0,'Welcome back to the show. Today we are going to talk about travelling with a very small budget.'),(1,'Thank you for having me. I have been looking forward to this conversation for a long time.'),
(0,'So how did you start? Was it an easy decision to leave your job?'),(1,'Not at all. I was working in a bank for eleven years, and every single morning I looked at the same map on the wall. One day I bought a ticket and I told nobody except my sister.'),
(0,'Only your sister?'),(1,'Only my sister. She laughed for about five minutes and then she helped me pack my bag.'),(0,'That is a good sister. What was the first country?'),
(1,'The first country was Portugal. I arrived at night, it was raining, and the hotel had lost my reservation. I slept in the train station with a farmer and two dogs.'),(0,'Two dogs? That sounds like a terrible start.'),
(1,'It was actually the best start. The farmer invited me to his village, and I stayed there for three weeks picking oranges in the morning and learning the language in the evening.'),
(0,'Let me ask about money, because that is what everybody wants to know. How much did you spend every day?'),(1,'About fifteen dollars. Food was cheap, sleeping was free most of the time, and walking costs nothing.'),(0,'Fifteen dollars is amazing.'),
(1,'You learn to say yes to everything. Somebody offers you soup, you say yes. Somebody offers you work, you say yes.'),(0,'And did you ever want to go home?'),(1,'Every Sunday. Sunday is the hardest day because all the shops are closed and all the families are together.'),
(0,'What would you tell somebody who is listening right now and wants to do the same thing?'),(1,'Start with one week. Do not sell your house. Go somewhere near, carry one bag, and see how you feel when nobody knows your name.'),
(0,'That is a beautiful place to finish. Thank you so much for coming today.'),(1,'Thank you. It was a pleasure.')]
def suara(n,o,t,p):
    if WIN:
        ps="Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v=@($s.GetInstalledVoices()|%{$_.VoiceInfo.Name}); $s.SelectVoice($v[[Math]::Min(%d,$v.Count-1)]); $s.Rate=%d; $s.SetOutputToWaveFile('%s'); $s.Speak('%s'); $s.Dispose()".replace('%{','%%{')%(o,1-o,p.replace("'","''"),t.replace("'","''"))
        subprocess.run(['powershell','-NoProfile','-Command',ps],check=True)
    else: subprocess.run(['say','-v',('Daniel','Samantha')[o],'-o',p,'--data-format=LEI16@22050',t],check=True)
def buat():
    rng=np.random.default_rng(3); L=[]; t=2.
    for n,(o,x) in enumerate(OBROLAN):
        p=os.path.join(os.path.dirname(T),f's{n}.wav'); suara(n,o,x,p); y=pcm(p,48000); y=y/abs(y).max()*.25; L.append((o,t,y)); t+=len(y)/48000+rng.uniform(.1,.6)
    N=int((t+3)*48000); M=np.zeros((2,N),np.float32)
    for o,a,y in L: a=int(a*48000); M[o,a:a+len(y)]+=y
    M=M+.03*np.roll(M[::-1],90,1)+rng.normal(0,.0004,M.shape)                # bocoran antar mic + desis
    for i in (0,1): sf.write(os.path.join(T,f'TRACK0{i+1}.WAV'),M[i],48000,subtype='PCM_24')
    for k,(w,geser) in {'WIDE':('gray',1.3),'HOST':('navy',2.1),'TAMU':('maroon',.7)}.items():
        g=int(geser*48000); y=np.r_[rng.normal(0,.001,g),(M[0]+M[1])*.4+rng.normal(0,.002,N)]; a=os.path.join(os.path.dirname(T),k+'.wav'); sf.write(a,y,48000)
        subprocess.run([FF,'-nostdin','-y','-v','error','-f','lavfi','-i',f'color={w}:s=640x360:r=24000/1001','-i',a,'-shortest','-c:v','libx264','-preset','ultrafast','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k',os.path.join(T,k+'.mp4')],check=True)
    return len(OBROLAN),N/48000
def jalan(gaya,jawab):
    """dijalankan persis seperti panel: Windows lewat pythonw tanpa jendela + --catatan"""
    log=os.path.join(os.path.dirname(T),f'catatan {gaya}.txt'); py=re.sub(r'python\.exe$','pythonw.exe',sys.executable) if WIN else sys.executable; t=time.time()
    subprocess.run([py,'-u',MESIN,T,'--gaya',gaya,'--jawab',jawab,'--catatan',log],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    x=open(log,encoding='utf-8').read(); print(x[-2500:]); J=[json.loads(l[2:]) for l in x.splitlines() if l.startswith('@@')]; assert 'selesai' in J[-1],J[-1]; print(gaya,'%.0f dtk'%(time.time()-t)); return J[-1]['selesai']
if __name__=='__main__':
    if WIN: sys.stdout.reconfigure(encoding='utf-8')
    n,d=buat(); print('episode tes',round(d),'dtk'); import kenali; V,_=kenali.cari(T); nama=[os.path.basename(v['path']) for v in V]; ix=lambda k:nama.index(k+'.mp4')
    j=os.path.join(os.path.dirname(T),'jawab.json'); simpan(j,dict(wide=ix('WIDE'),punya={str(ix('HOST')):[0],str(ix('TAMU')):[1]},yakin=1))      # video polos tidak punya wajah, jadi peran kamera diberi tahu
    A=jalan('calm',j); B=jalan('rame',j); assert A['xml']!=B['xml'] and os.path.exists(A['xml']) and os.path.exists(B['xml']),(A['xml'],B['xml'])
    q=ET.parse(A['xml']).getroot(); U=sorted({u.text for u in q.iter('pathurl')}); print('\n'.join(U)); assert len(U)==5 and all(os.path.exists(dari_url(u)) for u in U)
    mentah=open(A['xml'],encoding='utf-8').read(); assert '%26' not in mentah and '%20&amp;%20kedua/' in mentah,'tanda & di pathurl harus &amp;'
    if WIN: assert all(re.match(r'file://localhost/[A-Za-z]%3a/',u) for u in U)
    K={o:0 for o in ('HOST','TAMU')}
    for c in q.find('sequence/media/video').iter('clipitem'):
        if c.findtext('enabled')=='TRUE' and c.findtext('name')[:4] in K: K[c.findtext('name')[:4]]+=int(c.findtext('end'))-int(c.findtext('start'))
    print('frame per close-up',K,'| potongan',A['potongan'],B['potongan'],'| sinkron',A['err_ms'],'ms'); assert min(K.values())>200 and A['potongan']>=8 and A['err_ms']<25; print('LOLOS')
