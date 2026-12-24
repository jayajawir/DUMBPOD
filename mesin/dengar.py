"""Telinga lokal (offline): whisper = teks per kata tiap mic, AST AudioSet = ketawa.
Mac = mlx-whisper, Windows = faster-whisper (NVIDIA kalau ada, kalau tidak CPU). Modelnya sama: large-v3-turbo.
pakai: dengar.py teks WD NMIC   |   dengar.py ketawa WD"""
import os,sys,re
os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'
import numpy as np,soundfile as sf
from alat import *
PROMPT=("Podcast bahasa Indonesia, obrolan santai. Assalamu'alaikum, Allah, Rasulullah, shallallahu 'alaihi wa sallam, Al-Qur'an, hadits, ayat, sahabat, ulama, ummat, "
 "Baitul Maqdis, Palestina, Gaza, insya Allah, masya Allah, alhamdulillah, iya, he'eh, betul, nah, gitu ya.")
CT2=WIN or os.environ.get('DUMBPOD_TELINGA')=='ct2'       # 'ct2' di Mac = menguji jalur Windows
def buka_ct2():
    if WIN:                                             # dll NVIDIA dari pip harus terlihat sebelum ctranslate2 dimuat
        import glob
        for d in glob.glob(os.path.join(sys.prefix,'Lib','site-packages','nvidia','*','bin')): os.add_dll_directory(d); os.environ['PATH']=d+os.pathsep+os.environ['PATH']
    import ctranslate2; from faster_whisper import WhisperModel
    def coba(dev,tipe):
        m=WhisperModel(MODEL+'/whisper',device=dev,compute_type=tipe,cpu_threads=max(2,(os.cpu_count() or 4)*2//3)); list(m.transcribe(np.random.default_rng(0).normal(0,.01,16000).astype(np.float32),language='id')[0]); return m
    if ctranslate2.get_cuda_device_count():
        for tipe in ('float16','int8_float16'):
            try: m=coba('cuda',tipe); catat('telinga: NVIDIA',tipe); return m
            except Exception as e: catat('NVIDIA tidak bisa dipakai:',str(e)[:200])
    catat('telinga: CPU'); return coba('cpu','int8')
def pendengar():
    """fungsi(audio 16 kHz) -> [(kata, mulai, selesai)]"""
    pr=PROMPT if BHS=='id' else None
    if CT2:
        m=buka_ct2()
        return lambda y:[(w.word,w.start,w.end) for s in m.transcribe(y,language=BHS,beam_size=1,word_timestamps=True,condition_on_previous_text=False,initial_prompt=pr)[0] for w in s.words or []]
    import mlx_whisper
    return lambda y:[(w['word'],w['start'],w['end']) for s in mlx_whisper.transcribe(y,path_or_hf_repo=MODEL+'/whisper',language=BHS,word_timestamps=True,condition_on_previous_text=False,initial_prompt=pr,verbose=None)['segments'] for w in s.get('words',[])]
def teks(WD,NM):
    dengar=None
    own=np.load(WD+'/own5.npy'); T=[]; H=.005; N=own.shape[1]
    for i in range(NM):                                 # hanya bagian saat mic ini bicara (jeda >1 dtk dipadatkan), dikelompokkan ±4 menit
        d=np.flatnonzero(np.diff(np.r_[0,own[i].astype(int),0])); Q=[]
        for a,b in zip(d[::2],d[1::2]):
            if Q and (a-Q[-1][1])*H<=1: Q[-1][1]=b; Q[-1][2]+=b-a
            else: Q.append([a,b,b-a])
        Q=[(max(0,a*H-.35),min(N*H,b*H+.35)) for a,b,v in Q if v*H>=.12]; g=[]
        for q in Q:
            g.append(q)
            if sum(y-x for x,y in g)>=230: T.append((i,g)); g=[]
        if g: T.append((i,g))
    tot=sum(y-x for _,g in T for x,y in g) or 1; done=0; R=[[] for _ in range(NM)]
    def tulis(i,g):
        with sf.SoundFile(f'{WD}/g{i+1}.wav') as f:
            Y=[]; P=[0.]                                # P = posisi awal tiap bagian di audio padat
            for x,y in g: f.seek(int(x*16000)); s=f.read(int((y-x)*16000),dtype='float32'); Y.append(s); P.append(P[-1]+len(s)/16000)
        nonlocal dengar; dengar=dengar or pendengar(); L=[]; P=np.array(P)
        for t,a,b in dengar(np.concatenate(Y)):
            t=t.strip(); a,b=float(a),float(b); k=int(np.clip(np.searchsorted(P,(a+b)/2,'right')-1,0,len(g)-1)); off=g[k][0]-P[k]; a,b=max(a,P[k])+off,min(b,P[k+1])+off
            if t.startswith('-') and L: L[-1]['word']+=t; L[-1]['end']=round(b,3)
            elif t: L.append(dict(word=t,start=round(a,3),end=round(max(b,a+.02),3)))
        return L
    for i,g in T:
        q=f'{WD}/teks_{i+1}_{int(g[0][0]*1000)}.json'
        if os.path.exists(q): L=baca(q)
        else: L=tulis(i,g); simpan(q,L)
        R[i]+=L; done+=sum(y-x for x,y in g); kabar(sub=done/tot*.93)
    for i in range(NM):                                 # celah: bicara >3 dtk dalam 10 dtk tapi tidak ada kata -> ulang bagian itu
        W=sorted(R[i],key=lambda w:w['start']); k=0; mid=np.array([(w['start']+w['end'])/2 for w in W]) if W else np.zeros(0); G=[]
        for a in np.arange(0,N*H-10,5):
            if own[i,int(a/H):int((a+10)/H)].sum()*H>3 and not ((mid>=a)&(mid<a+10)).any():
                if G and a<=G[-1][1]: G[-1][1]=a+10
                else: G.append([a,a+10])
        for a,b in G:
            a,b=max(0,a-1),b+1; L=tulis(i,[(a,b)]); L=[w for w in L if not any(abs(w['start']-z['start'])<.15 for z in W)]; k+=len(L); W+=L
        W=[w for w in sorted(W,key=lambda w:w['start'])]; catat(f'mic {i+1}: {len(W)} kata, celah diulang {len(G)} (+{k} kata)'); simpan(f'{WD}/g{i+1}.words.json',W)
def ketawa(WD):
    import torch
    from transformers import ASTFeatureExtractor,ASTForAudioClassification
    dev='mps' if torch.backends.mps.is_available() else 'cpu'
    fe=ASTFeatureExtractor.from_pretrained(MODEL+'/ast'); m=ASTForAudioClassification.from_pretrained(MODEL+'/ast').to(dev).eval()
    L=[i for i,n in m.config.id2label.items() if any(k in n for k in ('Laugh','Giggle','Chuckle','Snicker','Chortle'))]
    if dev=='mps': m=m.half()
    y,sr=sf.read(WD+'/mix.wav',dtype='float32'); W,H=sr,sr//2; st=np.arange(0,len(y)-W,H); lp=np.zeros(len(st),np.float32)
    # ketawa hanya dipakai untuk suara TANPA kata atau saat dua orang bersuara bareng, jadi cukup jendela itu yang didengar
    own=np.load(WD+'/own5.npy'); N=own.shape[1]; cari=own.sum(0)>1
    for i in range(len(own)):
        kata=np.zeros(N,bool)
        for w in baca(f'{WD}/g{i+1}.words.json'): kata[max(0,int(w['start']*200)-20):int(w['end']*200)+20]=True
        cari|=own[i]&~kata
    c=np.r_[0,np.cumsum(cari)]; f0=np.minimum(st*200//sr,N); f1=np.minimum((st+W)*200//sr,N); pilih=np.flatnonzero(c[f1]-c[f0]>=40)      # >=0,2 dtk
    for b in range(0,len(pilih),16):
        q=pilih[b:b+16]; f=fe([y[s:s+W] for s in st[q]],sampling_rate=sr,return_tensors='pt')['input_values'].to(dev,m.dtype)
        with torch.no_grad(): lp[q]=torch.sigmoid(m(f).logits.float()).cpu().numpy()[:,L].max(1)
        if b%160==0:
            kabar(sub=b/len(pilih))
            if dev=='mps': torch.mps.empty_cache()
    catat('jendela didengar',len(pilih),'dari',len(st))
    np.savez(WD+'/laugh.npz',t=st/sr,p=lp); catat('ketawa: jendela >0.3 =',int((lp>.3).sum()))
BHS=os.environ.get('DUMBPOD_BAHASA','id')
if __name__=='__main__':
    if sys.argv[1]=='teks': teks(sys.argv[2],int(sys.argv[3]))
    else: ketawa(sys.argv[2])
