"""Kenali isi folder: mana kamera, mana mic, sinkron, mana wide, close-up milik mic siapa. Tanpa tanya pemakai."""
import os,re,subprocess,itertools,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from alat import *
VID=('.mp4','.mov','.mxf','.m4v','.avi','.mts'); AUD=('.wav','.aif','.aiff','.mp3','.m4a','.flac','.bwf')
SKIP=re.compile(r'^(DUMBPOD|AUDIO GAIN|AUDIO BERSIH|Adobe Premiere Pro|.*Auto-Save|.*Previews.*|HOOK PREVIEW|INSERT|THUMBNAIL|_)',re.I)
MIX=re.compile(r'master|mix|stereo|_lr\b|bounce',re.I)
def cari(folder):
    V,A=[],[]
    for r,ds,fs in os.walk(folder):
        ds[:]=sorted(d for d in ds if not d.startswith('.') and not SKIP.match(d))
        if r[len(folder):].count(os.sep)>3: ds[:]=[]
        for f in sorted(fs):
            if f.startswith('.'): continue
            e=os.path.splitext(f)[1].lower()
            (V if e in VID else A if e in AUD else []).append(os.path.join(r,f))
    with TP(6) as p: V=list(p.map(info,V)); A=list(p.map(info,A))
    V=[v for v in V if v['v'] and v['dur']>60]; A=[a for a in A if a['a'] and a['dur']>60]
    return V,A
# ---------------------------------------------------------------- sinkron
def _fft(ref,n): return np.fft.rfft(ref,n)
def phat(Fr,n,b,sr,lo=150,hi=1800):
    B=np.fft.rfft(b,n); R=np.conj(B)*Fr; R/=np.abs(R)+1e-9; f=np.fft.rfftfreq(n,1/sr); R[(f<lo)|(f>hi)]=0
    c=np.fft.irfft(R,n); k=int(np.argmax(c)); s=float(c[k]/(np.std(c)+1e-12)); return (k if k<n-len(b) else k-n)/sr,s      # b mulai di detik ke-? pada ref
def sinkron(ref16,cams):
    """ref16 = jumlah semua mic 16 kHz. hasil per kamera: d0 + k*t (t recorder -> waktu file kamera) atau None"""
    r4=ref16[:len(ref16)//4*4].reshape(-1,4).mean(1); n=1<<int(np.ceil(np.log2(len(r4)+4000*40))); Fr=_fft(r4,n); T=len(ref16)/16000; out=[]
    for c in cams:
        if not c['a']: out.append(None); continue
        P=[]
        for ts in ([c['dur']*x for x in (.12,.3,.5,.7,.88)],[c['dur']*x for x in (.06,.2,.25,.4,.6,.65,.8,.94)]):
          if P and len(P)>=4 and abs(np.array([p[1] for p in P])-np.median([p[1] for p in P])).max()<.006: break
          with TP(5) as p: W=list(p.map(lambda t:pcm(c['path'],16000,t,min(30,c['dur']/6)),ts))
          for t,w in zip(ts,W):
              if len(w)<16000*5 or w.std()<1e-6: continue
              q=w[:len(w)//4*4].reshape(-1,4).mean(1); d,s=phat(Fr,n,q,4000)
              if s<9: continue
              a=int((d-.5)*16000); L=len(w)+16000
              if a<0 or a+L>len(ref16): continue
              m=1<<int(np.ceil(np.log2(L+len(w)))); dd,s2=phat(_fft(ref16[a:a+L],m),m,w,16000,200,3000); tr=a/16000+dd; P.append((tr,t-tr,s))
        catat(os.path.basename(c['path']),[(round(a),round(b,4),round(s)) for a,b,s in P])
        if len(P)<2: out.append(None); continue
        med=float(np.median([p[1] for p in P])); G=[p for p in P if abs(p[1]-med)<.25]
        if len(G)<max(2,.5*len(P)): out.append(None); continue
        if len(G)>=3:
            k,b=np.polyfit([g[0] for g in G],[g[1] for g in G],1); r=np.array([g[1]-k*g[0]-b for g in G])
            if abs(r).max()>.02: G=[g for g,x in zip(G,r) if abs(x)<np.median(abs(r))*2.5+1e-4]; k,b=np.polyfit([g[0] for g in G],[g[1] for g in G],1)
            if abs(k)>2e-4: k,b=0.,med
        else: k,b=0.,med
        out.append(dict(d0=float(b),k=float(k),dur=c['dur'],n=len(G),err=float(1000*max(abs(g[1]-k*g[0]-b) for g in G))))
    return out
def pilih_mic(V,A):
    """kelompok rekaman (satu sesi recorder = durasi sama) yang cocok dengan kamera. kalau tidak ada: mic per kanal di kamera."""
    G={}
    for a in A: G.setdefault((os.path.dirname(a['path']),a['a'][0]['sr'],round(a['dur'])),[]).append(a)
    # satu folder bisa memuat tiap mic di folder sendiri: gabungkan yang durasinya sama
    H={}
    for (d,sr,t),x in G.items(): H.setdefault(next((q for q in H if abs(q-t)<=1),t),[]).extend(x)
    coba=0
    for t in sorted(H,reverse=True):
        x=H[t]; mono=[a for a in x if a['a'][0]['ch']==1 and not MIX.search(os.path.basename(a['path']))]
        if len(mono)>=2: S=[(a['path'],0,a) for a in mono]
        else:
            many=[a for a in x if a['a'][0]['ch']>=2]; 
            if not many: continue
            S=[(a['path'],c,a) for a in many[:1] for c in range(a['a'][0]['ch'])]
        S=[s for i,s in enumerate(S) if not any(os.path.basename(s[0])==os.path.basename(z[0]) and s[1]==z[1] for z in S[:i])]
        with TP(4) as p: Y=list(p.map(lambda s:pcm(s[0],16000,af=None if s[2]['a'][0]['ch']==1 else f'pan=mono|c0=c{s[1]}'),S))
        n=min(map(len,Y)); Y=[y[:n] for y in Y]; ok=[y.std()>1e-5 for y in Y]; S=[s for s,o in zip(S,ok) if o]; Y=[y for y,o in zip(Y,ok) if o]
        q=slice(0,n,7); keep=[]                       # kanal kembar = satu mic yang direkam dua kali
        for i in range(len(Y)):
            if not any(abs(np.corrcoef(Y[i][q],Y[j][q])[0,1])>.97 for j in keep): keep.append(i)
        S=[S[i] for i in keep]; Y=[Y[i] for i in keep]
        if len(S)<2: continue
        coba+=1; sy=sinkron(sum(y/(y.std()+1e-9) for y in Y).astype(np.float32),V)
        if any(sy): return S,Y,sy
    for v in sorted(V,key=lambda v:-v['dur'])[:4]:
        if v['a'] and (v['a'][0]['ch']>=2 or len(v['a'])>=2):
            src=[(0,0),(0,1)] if v['a'][0]['ch']>=2 else [(i,0) for i in range(min(4,len(v['a'])))]
            ambil=lambda **k:[pcm(v['path'],16000,af=f'pan=mono|c0=c{c}',amap=f'0:a:{a}',**k) for a,c in src]
            Y=ambil(ss=v['dur']*.4,t=300); n=min(map(len,Y)); Y=[y[:n] for y in Y]
            if n<1600*50 or any(y.std()<1e-5 for y in Y): continue
            m=n//1600; E=np.array([20*np.log10(np.sqrt((y[:m*1600].reshape(m,1600)**2).mean(1))+1e-7) for y in Y]); ram=E.max(0)>np.percentile(E.max(0),50)
            sendiri=[float((E[i]>np.delete(E,i,0).max(0)+6)[ram].mean()) for i in range(len(Y))]; catat('kanal kamera',os.path.basename(v['path']),'dominan sendiri',np.round(sendiri,2))
            if sorted(sendiri)[-2]>.08:                       # tiap kanal memang mic orang yang berbeda, bukan stereo biasa
                Y=ambil(); n=min(map(len,Y)); Y=[y[:n] for y in Y]; sy=sinkron(sum(Y).astype(np.float32),V); return [(v['path'],('kamera',a,c),v) for a,c in src],Y,sy
    if coba: raise Masalah('Rekaman mic-nya nggak cocok dengan videonya, kayaknya dari episode lain. Cek lagi isi foldernya.')
    raise Masalah('Aku nggak nemu rekaman mic per orang di folder ini. Masukkan file mic-nya (misalnya TRACK01.WAV dan TRACK02.WAV) ke folder yang sama dengan videonya, lalu coba lagi.')
# ---------------------------------------------------------------- wajah
_L=None
def _lm():
    global _L
    if _L is None:
        import mediapipe as mp
        o=mp.tasks.vision.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=open(MODEL+'/face_landmarker.task','rb').read()),num_faces=4,min_face_detection_confidence=.4)
        _L=(mp,mp.tasks.vision.FaceLandmarker.create_from_options(o))
    return _L
def lihat(im):
    mp,L=_lm(); r=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(im))).face_landmarks
    return [np.array([(p.x,p.y) for p in f]) for f in r]
def bingkai(p,t,w=960,h=540):
    b=subprocess.run([FF,'-nostdin','-v','error','-ss','%.3f'%max(0,t),'-i',p,'-frames:v','1','-vf',f'scale={w}:{h}','-pix_fmt','rgb24','-f','rawvideo','-'],capture_output=True).stdout
    return np.frombuffer(b,np.uint8).reshape(h,w,3) if len(b)==w*h*3 else None
def wajah(im):
    """semua wajah di gambar (tengah-x, tengah-y, tinggi) relatif gambar; petak supaya wajah kecil di wide juga ketemu"""
    import cv2
    h,w=im.shape[:2]; F=[]
    def add(L,x0,y0,s):
        for f in L:
            a,b=f.min(0),f.max(0); c=((x0+s*(a[0]+b[0])/2)/w,(y0+s*(a[1]+b[1])/2)/h,s*(b[1]-a[1])/h)
            if c[2]>.03 and not any(abs(c[0]-g[0])<.05 and abs(c[1]-g[1])<.1 for g in F): F.append(c)
    for s,nx,y in ((h,3,0),(int(h*.55),5,int(h*.12))):
        for k in range(nx):
            x=int(k*(w-s)/(nx-1)); add(lihat(cv2.resize(im[y:y+s,x:x+s],(512,512))),x,y,s)
    return F
def gerak_bibir(p,t,box,L=5.0):
    """seberapa banyak bibir bergerak selama L detik di kotak wajah"""
    cx,cy,fh,W,H=box; s=int(min(H,fh*H*2.0))//2*2; x=int(np.clip(cx*W-s/2,0,W-s)); y=int(np.clip(cy*H-s/2,0,H-s))
    c=[FF,'-nostdin','-v','error',*([] if WIN else ['-hwaccel','videotoolbox']),'-ss','%.3f'%t,'-t',str(L),'-i',p,'-vf',f'fps=12.5,crop={s}:{s}:{x}:{y},scale=384:384','-pix_fmt','rgb24','-f','rawvideo','-']
    b=subprocess.run(c,capture_output=True).stdout; n=len(b)//(384*384*3)
    return np.frombuffer(b[:n*384*384*3],np.uint8).reshape(n,384,384,3)
def peran_kamera(cams,sy,solo):
    """cams: info video yang sinkron; solo[i] = daftar (waktu recorder, lama) saat mic i bicara sendirian.
    hasil: wide (idx), punya {idx kamera: [mic]}, yakin 0..1, catatan"""
    n=len(solo); F=[]
    alls=sorted(t for s in solo for t,_ in s); pick=[alls[int(i)] for i in np.linspace(0,len(alls)-1,min(8,len(alls)))]
    jobs=[(i,t+1+sy[i]['d0']+sy[i]['k']*t) for i in range(len(cams)) for t in pick]
    with TP(5) as p: I=list(p.map(lambda j:bingkai(cams[j[0]]['path'],j[1]),jobs))
    for i in range(len(cams)):
        S=[wajah(im) for (c,_),im in zip(jobs,I) if c==i and im is not None]; big=[max([f[2] for f in s] or [0]) for s in S]
        m=float(np.median(big)) if big else 0; cnt=float(np.median([sum(f[2]>.12 for f in s) for s in S])) if S else 0
        near=[max(s,key=lambda f:f[2]) for s in S if s]; F.append(dict(h=m,n=cnt,all=S,c=[float(np.median([f[k] for f in near])) for k in range(3)] if near else None))
        catat(os.path.basename(cams[i]['path']),'tinggi wajah %.2f, wajah besar %.0f'%(m,cnt))
    wide=min(range(len(cams)),key=lambda i:F[i]['h']); cu=[i for i in range(len(cams)) if i!=wide]
    beda=min(F[i]['h'] for i in cu)/max(F[wide]['h'],.05); yakin_w=float(np.clip((beda-1.15)/.5,0,1))
    M=np.zeros((len(cu),n)); J=[(a,i,m,t) for a,i in enumerate(cu) if F[i]['c'] for m in range(n) for t in solo[m][:7]]
    def ambil(j):
        a,i,m,(t,L)=j; v=cams[i]['v']; return gerak_bibir(cams[i]['path'],t+sy[i]['d0']+sy[i]['k']*t,(*F[i]['c'],v['w'],v['h']),L)
    R={}
    with TP(4) as p:
        for (a,i,m,t),fr in zip(J,p.map(ambil,J)):
            g=[]
            for im in fr:
                L=lihat(im)
                if L: f=L[0]; g.append(abs(f[14,1]-f[13,1])/(f[152,1]-f[10,1]+1e-6))
            if len(g)>=.35*len(fr) and len(g)>=8: R.setdefault((a,m),[]).append(float(np.std(g)+np.mean(np.abs(np.diff(g)))))
    for (a,m),g in R.items(): M[a,m]=np.median(g)
    catat('gerak bibir (baris = kamera dekat, kolom = mic)\n',np.round(M*1000,1))
    ada=[m for m in range(n) if any((a,m) in R for a in range(len(cu)))]; Q=np.zeros_like(M)      # mic tanpa contoh suara = netral, dapat kamera lewat eliminasi
    if ada: X=M[:,ada]+.004; Q[:,ada]=np.log(X/X.mean(1,keepdims=True))+.5*np.log(X/X.mean(0,keepdims=True))
    # tiap orang -> satu kamera dekat (atau None = cuma kelihatan di wide). kamera dengan 2+ wajah besar boleh dipakai berdua.
    muat=[max(1,int(round(F[i]['n']))) for i in cu]
    for a in range(len(cu)):
        if muat[a]>1: Q[a]=0                               # bibir di kamera berdua tidak dipakai: pemiliknya lewat eliminasi
    S=[]
    for pm in itertools.product([None]+list(range(len(cu))),repeat=n):
        if any(pm.count(a)>muat[a] for a in range(len(cu))): continue
        S.append((10*sum(a is not None for a in pm)+sum(Q[a,m] for m,a in enumerate(pm) if a is not None),pm))
    S.sort(key=lambda s:-s[0]); margin=S[0][0]-S[1][0] if len(S)>1 else 9.
    punya={}
    for m,a in enumerate(S[0][1]):
        if a is not None: punya.setdefault(cu[a],[]).append(m)
    return dict(wide=wide,punya=punya,yakin=float(min(yakin_w,np.clip(margin/.5,0,1))),margin=float(margin),beda=float(beda),muka={i:F[i]['c'] for i in range(len(cams))},M=M.tolist())
