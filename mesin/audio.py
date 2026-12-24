"""Audio per orang: gain -> bersih bocoran -> siapa bicara (5 ms) -> berkas untuk transkrip. Semua per blok, hemat memori.
Algoritma = putbal-edit gain.py / debleed.py / vad.py / gate.py (hasilnya sudah dipakai di XML final user)."""
import os
for v in ("OMP_NUM_THREADS","VECLIB_MAXIMUM_THREADS","OPENBLAS_NUM_THREADS"): os.environ.setdefault(v,"2")
import sys,subprocess,soundfile as sf,numpy as np
from scipy.signal import stft,istft,resample_poly
from scipy.ndimage import maximum_filter1d,minimum_filter1d,uniform_filter1d,label,binary_closing
from multiprocessing import Pool
from alat import *
SR=48000;NF=2048;H=512;L=8;FL=SR/H;C=10**(-6/20)
db=lambda p:10*np.log10(p+1e-12)
def siapkan(S,WD):
    """tiap mic jadi WAV mono 48 kHz (yang sudah begitu dipakai langsung)"""
    out=[]
    for i,(p,c,a) in enumerate(S):
        x=a['a'][0]
        if x['ch']==1 and x['sr']==SR and p.lower().endswith('.wav') and c==0:
            try: sf.info(p); out.append(p); continue
            except Exception: pass
        q=f'{WD}/r{i+1}.wav'; st,ch=(c[1],c[2]) if isinstance(c,(tuple,list)) else (0,c)
        subprocess.run([FF,'-nostdin','-y','-v','error','-i',p,'-map',f'0:a:{st}','-af',f'pan=mono|c0=c{ch}','-ar',str(SR),'-c:a','pcm_s24le','-rf64','auto',q],check=True); out.append(q)
    return out
def lim(x):
    n=int(.004*SR); q=np.minimum(1,C/np.maximum(abs(x),1e-9)); q=uniform_filter1d(minimum_filter1d(q,2*n+1),n); return np.clip(x*q,-C,C)
def blok(N,B=60*SR,V=SR//2):
    for a in range(0,N,B): s,e=max(0,a-V),min(N,a+B+V); yield a,min(N,a+B),s,e
def rd(p,a,b): return sf.read(p,start=a,stop=b,dtype='float32')[0]
def gain(RAW,WD):
    N=min(sf.info(r).frames for r in RAW); h=SR//100; m=N//h; E=np.zeros((len(RAW),m),np.float32); PK=E.copy()
    for i,r in enumerate(RAW):
        for a in range(0,m,6000):
            b=min(m,a+6000); y=rd(r,a*h,b*h).reshape(-1,h); E[i,a:b]=20*np.log10(np.sqrt((y**2).mean(1))+1e-7); PK[i,a:b]=20*np.log10(np.abs(y).max(1)+1e-7)
    G=[]; Q=[]
    for i,r in enumerate(RAW):
        o=np.delete(E,i,0).max(0); q=[]
        for sp in ((E[i]>o+10)&(E[i]>np.percentile(E[i],85)),(E[i]>o+6)&(E[i]>np.percentile(E[i],10)+15)):      # kedua = untuk orang yang jarang bicara
            if len(q)<10: q=[PK[i,k:k+30].max() for k in range(0,m-30,30) if sp[k:k+30].mean()>.4]
        Q.append(len(q)); G.append(float(10**((-8-np.percentile(q,90))/20)) if len(q)>=10 else None)      # contoh terlalu sedikit -> ikut gain mic lain, supaya bocoran tidak ikut terangkat
    med=float(np.median([g for g in G if g])) if any(G) else 1.
    G=[g or med for g in G]
    for i,r in enumerate(RAW):
        catat(f'mic {i+1} gain {20*np.log10(G[i]):+.1f} dB, suara sendiri {Q[i]*.3:.0f} dtk')
        with sf.SoundFile(f'{WD}/T{i+1}_gain.wav','w',SR,1,'PCM_24') as f:
            for a,b,s,e in blok(N): f.write(lim(rd(r,s,e)*G[i])[a-s:b-s])
    return G,N,Q
def proc(x):
    NM=len(x); f,_,X=stft(x,SR,nperseg=NF,noverlap=NF-H,window='hann'); X=X.astype(np.complex64)
    T=X.shape[2]; band=(f>200)&(f<5000); e=db((abs(X[:,band])**2).sum(1)); es=uniform_filter1d(e,5,axis=1); nf=np.percentile(es,8,axis=1); Y=X.copy(); out=[];own=[]
    for i in range(NM):
        o=[j for j in range(NM) if j!=i]
        dom=(es[o].max(0)>es[i]+8)&(es[o].max(0)>nf[o].max()+12); dom=minimum_filter1d(dom.astype(int),5).astype(bool)
        if dom.sum()>150:
            for k in range(X.shape[1]):
                A=np.zeros((T,len(o)*L),np.complex64)
                for c,j in enumerate(o):
                    for l in range(L): A[l:,c*L+l]=X[j,k,:T-l]
                Ad=A[dom]; w=1/(abs(X[i,k][dom])**2+np.mean(abs(X[i,k][dom])**2)*.1+1e-14)
                R=(Ad.conj().T*w)@Ad; R+=np.eye(len(o)*L)*np.trace(R).real/(len(o)*L)*3e-3
                try: h=np.linalg.solve(R,(Ad.conj().T*w)@X[i,k][dom]); Y[i,k]=X[i,k]-A@h
                except np.linalg.LinAlgError: pass
        tail=np.zeros((len(o),)+X.shape[1:],np.float32)
        for c,j in enumerate(o):
            p=abs(X[j])**2; a=10**(-60/10/(0.30*FL)); s=np.zeros(p.shape[0],np.float32)
            for t in range(T): s=np.maximum(p[:,t],s*a); tail[c,:,t]=s
        PY=abs(Y[i])**2; noise=np.percentile(PY,10,axis=1)[:,None]; I=np.zeros_like(PY)
        for c,j in enumerate(o):
            m=dom&(es[j]>es[o].max(0)-1)
            if m.sum()<80: m=dom
            r=np.median(np.maximum(PY[:,m]-noise,0)/(tail[c][:,m]+1e-14),axis=1) if m.sum()>30 else np.full(len(f),10**-2.5)
            r=uniform_filter1d(r,5); I+=r[:,None]*tail[c]
        ey=db(PY[band].sum(0)); ei=db(I[band].sum(0)+noise[band].sum()); d=uniform_filter1d(ey-ei,5); raw=uniform_filter1d(es[i]-es[o].max(0),3)
        strong=((d>9)&(ey>nf[i]+12)&(raw>-9)); weak=(d>5)&(raw>-13)&(ey>nf[i]+7); strong=uniform_filter1d(strong.astype(float),5)>.75; on=strong.copy()
        for t in range(1,T): on[t]|=on[t-1]&weak[t]
        for t in range(T-2,-1,-1): on[t]|=on[t+1]&weak[t]
        M=np.clip(1-2.0*I/(PY+1e-14),10**(-12/20),1); M=uniform_filter1d(uniform_filter1d(M,3,axis=0),3,axis=1); Y[i]*=M; own.append(on)
    n=int(.2*FL); op=np.array([maximum_filter1d(o.astype(float),2*n+1) for o in own]); last=NM-1
    for t in range(T):
        if op[:,t].max()>0: last=last if op[last,t]>0 else int(np.argmax(op[:,t]*(1+es[:,t]-es[:,t].min())))
        else: op[last,t]=1
    for i in range(NM):
        g=uniform_filter1d(op[i],7); _,z=istft(Y[i]*10**((-30*(1-g))/20),SR,nperseg=NF,noverlap=NF-H,window='hann'); z=z[:x.shape[1]]; out.append(np.pad(z,(0,x.shape[1]-len(z))))
    return np.array(out,np.float32)
B_=90*SR;V_=4*SR
def _job(arg):
    a,RAW,g,N,WD=arg; q=f'{WD}/blok/c{a//B_:03d}.npy'
    if not os.path.exists(q):
        s=max(0,a-V_);e=min(N,a+B_+V_); y=proc(np.array([rd(r,s,e) for r in RAW])*np.array(g)[:,None]).astype(np.float32); np.save(q+'.t.npy',y); geser_file(q+'.t.npy',q)
    return a
def bersih(RAW,G,N,WD,OUT,NAMA,lapor=lambda x:None):
    os.makedirs(WD+'/blok',exist_ok=True); NM=len(RAW); As=list(range(0,N,B_)); X=SR//10
    with Pool(max(2,min(4,(os.cpu_count() or 4)//2))) as p:
        for k,_ in enumerate(p.imap_unordered(_job,[(a,RAW,G,N,WD) for a in As])): lapor((k+1)/len(As)*.9)
    ld=lambda a:np.load(f'{WD}/blok/c{a//B_:03d}.npy',mmap_mode='r')
    def rakit(s0,e0):                       # sambungan crossfade 100 ms antar blok
        o=np.zeros((NM,e0-s0),np.float32)
        for a in As:
            s=max(0,a-V_); y=ld(a); lo,hi=max(s,s0,a-X if a else 0),min(s+y.shape[1],e0,a+B_+X)
            if hi<=lo: continue
            t=np.arange(lo,hi); w=np.ones(hi-lo,np.float32)
            if a>0: w*=np.clip((t-(a-X/2))/X,0,1)
            if a+B_<N: w*=np.clip(((a+B_+X/2)-t)/X,0,1)
            o[:,lo-s0:hi-s0]+=y[:,lo-s:hi-s]*w
        return np.array([lim(q) for q in o])
    h=SR//20; n=N//h; ea,eb=np.zeros((NM,n)),np.zeros((NM,n)); GW=[f'{WD}/T{i+1}_gain.wav' for i in range(NM)]; tmp=[f'{WD}/b{i+1}.wav' for i in range(NM)]
    W=[sf.SoundFile(t,'w',SR,1,'PCM_24') for t in tmp]
    for a,b,s,e in blok(N):
        y=rakit(s,e)[:,a-s:b-s]; k=(b-a)//h
        for i in range(NM):
            W[i].write(y[i]); eb[i,a//h:a//h+k]=db((y[i][:k*h].reshape(k,h)**2).mean(1)); ea[i,a//h:a//h+k]=db((rd(GW[i],a,b)[:k*h].reshape(k,h)**2).mean(1))
    for w in W: w.close()
    F=[]
    for w in range(NM):                     # celetukan pendek yang ikut teredam dikembalikan
        o=[j for j in range(NM) if j!=w]; l,c=label(binary_closing((ea[w]>-40)&(ea[w]>ea[o].max(0)-4)&(eb[w]<ea[w]-10),np.ones(5))); R=[]
        for q in range(1,c+1):
            z=np.where(l==q)[0]
            if len(z)>=2: R.append((max(z[0]*h-int(.06*SR),0),min((z[-1]+1)*h+int(.1*SR),N)))
        q=f'{OUT}/{NAMA[w]}'; F.append(q); f=int(.03*SR)
        with sf.SoundFile(q+'.tmp','w',SR,1,'PCM_24',format='WAV') as fo:
            for a in range(0,N,60*SR):
                b=min(N,a+60*SR); y=rd(tmp[w],a,b); m=np.zeros(b-a,np.float32)
                for s,t in R:
                    if t<=a or s>=b: continue
                    g=np.arange(max(s,a),min(t,b)); m[g-a]=np.maximum(m[g-a],np.clip(np.minimum((g-s)/f,(t-1-g)/f),0,1))
                fo.write(y*(1-m)+rd(GW[w],a,b)*m)
        geser_file(q+'.tmp',q); m=(ea[w]>ea[o].max(0)+8)&(ea[w]>-35); mb=np.median(ea[:,m],1).round(1) if m.any() else []
        catat(NAMA[w],'celetukan dikembalikan',len(R),'| saat bicara sendiri, dB sebelum',mb,'sesudah',np.median(eb[:,m],1).round(1) if m.any() else [])
    for t in tmp: os.remove(t)
    for a in As: os.remove(f'{WD}/blok/c{a//B_:03d}.npy')
    lapor(1); return F
def siapa(WD,NM):
    """own5.npy (NM x 5 ms: mic ini memang suaranya sendiri), E5.npy, g{i}.wav 16 kHz untuk transkrip, mix.wav"""
    GW=[f'{WD}/T{i+1}_gain.wav' for i in range(NM)]; N=min(sf.info(g).frames for g in GW); h=240; m=N//h; E=np.zeros((NM,m),np.float32)
    for i in range(NM):
        for a in range(0,m,12000): b=min(m,a+12000); y=rd(GW[i],a*h,b*h).reshape(-1,h); E[i,a:b]=20*np.log10(np.sqrt((y**2).mean(1))+1e-7)
    Es=np.array([uniform_filter1d(e,5) for e in E]); own=np.array([(Es[i]>np.delete(Es,i,0).max(0)-9)&(Es[i]>-46) for i in range(NM)]); np.save(WD+'/E5.npy',E); np.save(WD+'/own5.npy',own)
    h=480; m=N//h; e10=np.zeros((NM,m),np.float32)
    for i in range(NM): e10[i]=20*np.log10(np.sqrt((10**(E[i][:m*2].reshape(m,2)/10)).mean(1))+1e-7)
    es=np.array([uniform_filter1d(e,5) for e in e10]); g=[]
    for i in range(NM):
        on=(es[i]>np.delete(es,i,0).max(0)-9)&(es[i]>-48); g.append(uniform_filter1d(maximum_filter1d(on.astype(float),size=31),5)*.97+.03)
    W=[sf.SoundFile(f'{WD}/g{i+1}.wav','w',16000,1,'PCM_16') for i in range(NM)]; M=sf.SoundFile(WD+'/mix.wav','w',16000,1,'PCM_16'); N=m*h
    for a,b,s,e in blok(N,60*SR,4800):
        t=0
        for i in range(NM):
            y=resample_poly(rd(GW[i],s,e),1,3).astype(np.float32); y=y[(a-s)//3:(a-s)//3+(b-a)//3]*np.repeat(g[i][a//h:b//h],160); W[i].write(y); t=t+y
        M.write(np.clip(t,-1,1))
    for w in W+[M]: w.close()
    return own
def saat_sendiri(own,n=8):
    """(waktu, lama) dtk saat tiap mic bicara sendirian paling jelas; 5 dtk, atau celetukan 1,5 dtk untuk orang yang jarang bicara"""
    out=[]; m=own.shape[1]
    for i in range(len(own)):
        o=np.delete(own,i,0).any(0); s=np.cumsum(np.r_[0.,(own[i]&~o).astype(float)-2.0*o]); pick=[]
        for dur,amb,jarak in ((5.,.35,60),(1.5,.4,8)):
            w=int(dur*200); r=(s[w:]-s[:-w])/w; r[:200*8]=-9; pick=[]
            for k in np.argsort(-r):
                if r[k]<amb or len(pick)>=n: break
                if all(abs(k-p)>200*jarak for p in pick): pick.append(int(k))
            if len(pick)>=2: break
        out.append([(p/200,dur) for p in pick])
    return out
