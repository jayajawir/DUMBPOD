"""Rencana kamera 2 sisi: WIDE=1, TAMU=2, HOST=3 (host selalu orang terakhir). Dari putbal-edit plan2.py."""
import json,os,re,sys,numpy as np
from scipy.ndimage import uniform_filter1d
from alat import *
import gaya
S=sys.argv[1]; K_=baca(S+'/peran.json'); F=K_['fps']; H=.005; ORD=K_['urut']; NM=K_['nama']; NP=len(ORD)
TUTUP=re.compile(r"assalam|wassalam|bye|dadah|sampai jumpa|sampai ketemu")
def kata(i): return baca(f'{S}/g{ORD[i]+1}.words.json')
def salam_pertama(W): return K_['salam'] if K_.get('salam') is not None else (W[0]['s'] if W else 0)
def tutup_akhir(W,END):
    q=[w for w in W if w['s']>END-300 and TUTUP.search(w['w'].lower())]; return q[-1]['s'] if q else W[-1]['s']
Y=gaya.ambil(K_); P=dict(wmin=Y['wmin'],open_s=12,cu_run=32,wmax=14,short=8,zone=.5,zov=1.0,ljoin=1.0,lgmin=.1,laugh=.04,minpause=.28)
own=np.load(S+'/own5.npy')[ORD]; E=np.load(S+'/E5.npy')[ORD]; N=own.shape[1]; END=N*H
def clean(x):   # drop <40 ms blips, fill <120 ms holes
    x=x.copy()
    for val,L in ((False,24),(True,8)):
        d=np.flatnonzero(np.diff(np.r_[0,(x==val).astype(int),0])); 
        for a,b in zip(d[::2],d[1::2]):
            if b-a<L and a>0 and b<N: x[a:b]=not val
    return x
V=np.array([clean(o) for o in own]); np.save(S+'/V.npy',V)
SIDE=[2]*(NP-1)+[3]; CN={1:'WIDE',2:'TAMU',3:'HOST'}
FILL=set("iya ya yaa iyah he'eh heeh hem hmm hm mm em oke ok okay betul bener benar oh o oo wah haha hehe eh nggih mantap siap ah loh lho nah aduh gitu tuh kan sip masya allah masyaallah masyaalah alhamdulillah subhanallah insya insyaallah amin aamiin he huh yes yess ee eee terima kasih makasih beneran bener-bener betul-betul iya-iya banget sih dong lah deh tat tad mas ustadz ustaz ok yup yoi gitu-gitu berarti".split())
STOP=set("dan yang kita itu ini untuk karena kemudian terus atau tapi tetapi juga di ke dari dengan apa aku saya kalau kalo jadi nah sama buat bahwa agar supaya ketika saat pada lebih sangat ada akan bisa harus mau udah sudah lagi gitu kan ya eh em".split())
norm=lambda w:re.sub(r"[^a-z0-9']","",w.lower())
W=[]
for i in range(NP):
    for w in kata(i):
        a,b=int(w['start']/H),min(N,max(int(w['end']/H),int(w['start']/H)+10))
        if a>=N: continue
        if V[i,a:b].mean()>=.35: W.append(dict(s=w['start'],e=w['end'],w=w['word'].strip(),p=i))
W.sort(key=lambda w:w['s'])
z=np.load(S+'/laugh.npz'); LT,LP=z['t'],z['p']
U=[]
for i in range(NP):
    d=np.flatnonzero(np.diff(np.r_[0,V[i].astype(int),0])); R=[]
    for a,b in zip(d[::2],d[1::2]):
        if R and (a-R[-1][1])*H<=.5: R[-1][1]=b
        else: R.append([a,b])
    ws=[w for w in W if w['p']==i]
    for a,b in R:
        t=[w for w in ws if a*H-.15<=(w['s']+w['e'])/2<=b*H+.15]; v=V[i,a:b].sum()*H
        tok=[norm(w['w']) for w in t if norm(w['w'])]
        lg=LP[(LT>=a*H-.7)&(LT<=b*H)]; lg=float(lg.max()) if len(lg) else 0
        fill=all(k in FILL for k in tok)
        kind='talk'
        if not tok: kind='laugh' if (v>=.5 and lg>=P['laugh']) else 'noise'
        elif fill: kind='bc'
        elif len(tok)<=2 and v<.9: kind='bc'
        U.append(dict(s=a*H,e=b*H,v=v,p=i,side=SIDE[i],txt=' '.join(w['w'] for w in t),k=kind,lg=lg,n=len(tok)))
U.sort(key=lambda u:u['s']); json.dump(U,open(S+'/utt.json','w'))
for i in range(NP):        # breaths / chair noise are not voice
    for u in U:
        if u['p']==i and u['k']=='noise':
            a,b=int(u['s']/H),int(u['e']/H)
            if u['v']<.3 or np.percentile(E[i][a:b+1],80)<-32: V[i,a:b+1]=False
# a short "bc" that stands alone (nobody on the other side for 0.8 s around) and is a real reply keeps the floor
for u in U:
    if u['k']=='bc' and u['v']>=1.0:
        o=V[[i for i in range(NP) if SIDE[i]!=u['side']]].any(0); a,b=int(u['s']/H),int(u['e']/H)
        if not o[max(0,a-60):b+60].any(): u['k']='talk'
TK=[u for u in U if u['k']=='talk']
T=[]
for u in TK:
    if T and T[-1]['side']==u['side']: T[-1]['e']=max(T[-1]['e'],u['e']); T[-1]['u'].append(u); continue
    if T and u['e']<=T[-1]['e']:            # contained interjection: no turn (zone handles it)
        continue
    T.append(dict(s=u['s'],e=u['e'],side=u['side'],u=[u]))
# real overlap zones between sides (content or laughter, not iya)
CON=np.zeros((2,N),bool)
for u in U:
    if u['k'] in('talk','laugh'): CON[0 if u['side']==2 else 1,int(u['s']/H):int(u['e']/H)]|=V[u['p'],int(u['s']/H):int(u['e']/H)]
both=CON[0]&CON[1]; d=np.flatnonzero(np.diff(np.r_[0,both.astype(int),0])); Z=[]
for a,b in zip(d[::2],d[1::2]):
    if Z and (a-Z[-1][1])*H<1.5: Z[-1][1]=b; Z[-1][2]+=(b-a)*H
    else: Z.append([a,b,(b-a)*H])
Z=[[a*H,b*H,'numpuk'] for a,b,v in Z if v>=P['zov']]
for u in U:                                   # laughter from the side that is off camera
    if u['k']=='laugh' and (u['v']<P['ljoin'] or u['lg']<P['lgmin']): continue
    if u['k']=='laugh': Z.append([u['s'],u['e'],'ketawa '+NM[u['p']]])
    elif u['k']=='talk':                      # interjection with content inside the other side's talk
        for t in T:
            if t['side']!=u['side'] and t['s']+.3<u['s'] and u['e']<t['e']-.3 and u['v']>=1.2: Z.append([u['s'],u['e'],NM[u['p']]+' ikut bicara']); break
for t_ in T:
    c=CON[1 if t_['side']==2 else 0]; i0,i1=int((t_['s']+.4)/H),int((t_['e']-.4)/H)
    if i1-i0<800: continue
    k=np.convolve(c[i0:i1].astype(int),np.ones(800,int),'valid')*H; k_=0
    while k_<len(k):
        if k[k_]>=1.3: Z.append([(i0+k_)*H+.0,(i0+k_+800)*H,'numpuk/sahut cepat']); k_+=800
        else: k_+=20
Z.sort()
# ---- allowed cut points
ANY=V.any(0)
def prev_end(i):
    j=i-1
    while j>0 and not ANY[j]: j-=1
    return j+1
def fr_before(on,pe):
    """frame just before onset (hop idx), >=1 f early, after previous voice if possible"""
    f=int(np.floor((on*H-.02)*F)); lo=int(np.ceil(pe*H*F))
    g=int(np.floor((on*H-.05)*F))
    return g if g>=lo else f
HP={}
for a,b in zip(T,T[1:]):
    on=int(round(b['s']/H)); HP[fr_before(on,prev_end(on))]=on*H
# jawaban pendek yang berisi ("cuma 4 kota", "gila ya") juga giliran: boleh jadi titik potong, dan orangnya sebaiknya kelihatan
gaya.tandai(U,W,norm,FILL,V,H,baca(S+'/ekspresi.json') if os.path.exists(S+'/ekspresi.json') else {}); json.dump(U,open(S+'/utt.json','w')); JW=gaya.jawaban(U,Y); CR=CON.copy(); IM=np.zeros((2,N+1)); IB=np.zeros(N+1)
for u in JW:
    q_=0 if u['side']==2 else 1; a_,b_=int(u['s']/H),int(u['e']/H); CR[q_,a_:b_]|=V[u['p'],a_:b_]; IM[q_,a_]+=1; IB[a_]+=u['tumpuk']<.25; f_=fr_before(a_,prev_end(a_)); HP.setdefault(f_,a_*H)
SP={}
for x,y in zip(W,W[1:]):
    c=int((x['e']+y['s'])/2/H); lo,hi=max(0,int(x['e']/H)-60),min(N-1,int(y['s']/H)+60)
    q=np.flatnonzero(np.diff(np.r_[0,(~ANY[lo:hi]).astype(int),0]))
    if not len(q): continue
    a,b=max(zip(q[::2],q[1::2]),key=lambda r:r[1]-r[0]); a+=lo;b+=lo; L=(b-a)*H
    if L<P['minpause'] or b>=hi: continue
    nx,pv=norm(y['w']),norm(x['w'])
    if x['w'][-1:] in '.?!' or (L>=.45 and pv not in STOP-{'gitu','kan','ya','ini','itu','lagi','juga'}): SP[fr_before(b,a)]=b*H
TOTAL=int(END*F); HP={k:v for k,v in HP.items() if 0<k<TOTAL}; SP={k:v for k,v in SP.items() if 0<k<TOTAL}; ALL=sorted(set(HP)|set(SP)); PT={**SP,**HP}
# every real silence >=0.18 s that does not follow a connector word (insert edges only)
SIL={}
q_=np.flatnonzero(np.diff(np.r_[0,(~V.any(0)).astype(int),0]))
for a_,b_ in zip(q_[::2],q_[1::2]):
    if (b_-a_)*H<.18 or b_>=N: continue
    pw=[w for w in W if w['s']<a_*H+.02 and w['e']>a_*H-1.2]
    if pw and norm(pw[-1]['w']) in STOP-{'gitu','kan','ya','ini','itu','lagi','juga'}: continue
    SIL[fr_before(b_,a_)]=b_*H
SIL.update(PT)
salam=salam_pertama(W); op=next((c for c in ALL if c/F>=salam+P['open_s']),ALL[0])
ls=tutup_akhir(W,END); cl=max([c for c in ALL if c/F<=min(ls+.1,END-P['wmin']-1) and c>op] or [ALL[-1]])
lab=[[0,0,0,0]]
WD=[[0,op,'wide: pembukaan'],[cl,TOTAL,'wide: penutup']]
wm=int(P['wmin']*F)
for a,b,r in Z:
    fa,fb=int(a*F),int(b*F)+1
    s=max([c for c in ALL if c<=fa+2] or [0]); e=min([c for c in ALL if c>=fb-2 and c>s] or [TOTAL])
    # prefer handoff end; if zone starts late in a long sentence the previous point may be far: max 12 s back
    if fa-s>12*F: s=max([c for c in SIL if c<=fa+2] or [s])
    while e-s<wm:
        nx=[c for c in ALL if c>e]
        if not nx: break
        e=nx[0]
    WD.append([s,e,'wide: '+r])
# ---- INSERT sections: one held camera, no cut inside, snapped to allowed points
m=lambda s:int(s.split(':')[0])*60+float(s.split(':')[1])
INS=[]
PT.update(SIL)
IZ=[]
for a,b,n in INS:
    a,b=m(a)*F,m(b)*F
    s=min([c for c in SIL if abs(c-a)<8*F],key=lambda c:abs(c-a)); e=min([c for c in SIL if abs(c-b)<9*F and c>s+5*F],key=lambda c:abs(c-b))
    if IZ and s<IZ[-1][1]: s=IZ[-1][1]
    i,j=int(s/F/H),int(e/F/H); d_,u_=CON[0][i:j].sum()*H,CON[1][i:j].sum()*H
    c=1 if min(d_,u_)>max(.8,.12*(d_+u_)) else (2 if d_>u_ else 3)
    IZ.append([s,e,c,n,round(float(d_),1),round(float(u_),1),s in PT and e in PT])

# ================= global optimum over allowed cut points =================
G=dict(cut=Y['cut'],off=1.5,wide=Y['wide'],wlong=.25,wl0=11,culong=Y['culong'],cu0=Y['cu0'],short=.5,sil=.6,wrong=1.2)
cD=np.r_[0,np.cumsum(CR[0])]*H; cU=np.r_[0,np.cumsum(CR[1])]*H; cI=np.cumsum(IM,1); cB=np.cumsum(IB)
hf=lambda f:min(N,int(f/F/H))
cl=max([cl]+[z[1] for z in IZ]); SOFT=set(SIL)-set(ALL)
NODE=sorted({0,TOTAL,op,cl}|set(ALL)|{f for f in SOFT if op<f<cl}|{z[0] for z in IZ}|{z[1] for z in IZ})
NODE=[f for f in NODE if not any(z[0]<f<z[1] for z in IZ) and not 0<f<op and not cl<f<TOTAL]
idx={f:i for i,f in enumerate(NODE)}; ZB={z[0]:z for z in IZ}; ZE={z[1] for z in IZ}
# which side starts speaking at a node
def starts(f):
    i=hf(f); a=CR[0][i:i+160].argmax() if CR[0][i:i+160].any() else 999; b=CR[1][i:i+160].argmax() if CR[1][i:i+160].any() else 999
    return 0 if a==b else (2 if a<b else 3)
ST={f:starts(f) for f in NODE}; INF=1e18
def seg(a,b,c):
    L=(b-a)/F; i,j=hf(a),hf(b)
    if c==1: return Y['jernih']*(cB[j]-cB[i])+G['wide']*L+G['wlong']*max(0,L-G['wl0'])
    off=(cD if c==3 else cU); o=off[j]-off[i]; own_=(cU if c==3 else cD); w=own_[j]-own_[i]
    ms=cI[0 if c==3 else 1]; m=ms[j]-ms[i]
    return G['off']*o+Y['miss']*m+G['culong']*max(0,L-G['cu0'])+(Y['pendek'] if L<3 else 0)+(2.0 if w<.5 else 0)
best={(0,0):(0.,None)}   # (node idx, camera of the segment that ends here)
for n_,a in enumerate(NODE[:-1]):
    for pc in (0,1,2,3):
        if (n_,pc) not in best: continue
        cost=best[(n_,pc)][0]; z=ZB.get(a)
        for c in ((z[2],) if z else (1,) if a in(0,cl) else (1,2,3)):
            edge=a in ZE or z is not None
            if c==pc and not edge: continue
            cc=0 if c==pc or a==0 else G['cut']+(G['sil'] if a in SOFT else 0)+(G['wrong'] if c!=1 and ST[a] not in(0,c) else 0)
            for m_ in range(n_+1,len(NODE)):
                b=NODE[m_]; L=(b-a)/F
                if z and b!=z[1]: 
                    if b>z[1]: break
                    continue
                if not z and any(a<q<b for q in ZB): break
                if a not in(0,cl) and b>cl: break
                if L>75 and not z: break
                touch=(b in ZB and ZB[b][2]==c) or (a in ZE and pc==c)
                if not z and L<(P['wmin'] if c==1 else Y['cumin']) and not touch and b!=TOTAL: continue
                if a==0 and b!=op: continue
                v=cost+cc+(0 if z or a==0 else seg(a,b,c)+(.3*L if touch and c==1 else 0))
                if v<best.get((m_,c),(INF,))[0]: best[(m_,c)]=(v,(n_,pc,c))
k=(len(NODE)-1,1)
if k not in best: k=min((q for q in best if q[0]==len(NODE)-1),key=lambda q:best[q][0])
R=[]
while best[k][1]:
    n_,pc,c=best[k][1]; R.append([NODE[n_],NODE[k[0]],c,'']); k=(n_,pc)
R=R[::-1]
for x in R:
    s,e,c,_=x; z=ZB.get(s); i,j=hf(s),hf(e)
    if z: x[3]='INSERT '+z[3]
    elif s==0: x[3]='wide: pembukaan'
    elif e==TOTAL: x[3]='wide: penutup'
    elif c==1:
        zs=list(dict.fromkeys(r for a,b,r in Z if a<e/F and b>s/F)); x[3]='wide: '+('; '.join(zs[:3]) if zs else 'napas, ganti kalimat')
    else: x[3]=CN[c]+' bicara'
    x[3]+=' [cut: %s]'%('oper giliran' if s in HP else 'akhir kalimat/jeda') if s else ''
for k in range(1,len(R)-1):
    if R[k][2]!=1 and R[k-1][2]==1 and R[k+1][2]==1 and (R[k][1]-R[k][0])/F<=4 and 'INSERT' not in R[k][3]: R[k][2]=1
for x in R:
    if x[2]==1 and 'napas' in x[3]:
        i,j=hf(x[0]),hf(x[1])
        if min(cD[j]-cD[i],cU[j]-cU[i])>.6: x[3]=x[3].replace('napas, ganti kalimat','saling sahut cepat')
Q=[]
for x in R:
    if Q and Q[-1][2]==x[2]: Q[-1][1]=x[1]; Q[-1][3]+=(' | '+x[3]) if 'INSERT' in x[3] else ''
    else: Q.append(x)
R=Q
for k in range(1,len(R)):
    f=R[k][0]; sd=R[k][2]
    if sd==1 or R[k-1][2]==1 or any(f in(z[0],z[1]) for z in IZ): continue
    o=V[[q for q in range(NP) if SIDE[q]==sd]].any(0); i=int(f/F/H)
    if o[i-30:i].any():
        j=i-1
        while j>i-200 and o[max(0,j-30):j].any(): j-=1
        g=fr_before(j,prev_end(j)); 
        if i-j<200 and g>R[k-1][0]+F: R[k][0]=R[k-1][1]=g; PT[g]=j*H
json.dump(dict(ins=IZ,plan=R,total=TOTAL,pts={str(k):v for k,v in PT.items()},ho=sorted(HP),Z=Z),open(S+'/plan.base.json','w'))
L={c:[(x[1]-x[0])/F for x in R if x[2]==c] for c in (1,2,3)}
print('utt',{k:sum(u['k']==k for u in U) for k in('talk','bc','laugh','noise')},'turns',len(T),'zones',len(Z),'pts',len(HP),len(SP))
print('shots',len(R),'%.1f/min'%(len(R)/(END/60)))
for c in L: print(CN[c],len(L[c]),'%d%%'%(100*sum(L[c])*F/TOTAL),'min/med/max',np.round([min(L[c]),np.median(L[c]),max(L[c])],1))
print('cuts not on allowed pts',[round(x[0]/F,1) for x in R[1:] if x[0] not in PT])
# QC
J=[];C=[];O=[]
for a,b in zip(R,R[1:]):
    f=b[0]; t=f/F; i=int(t/H)
    if ANY[i-2:i+1].any(): C.append(round(t,2))
    sd=b[2]
    if sd!=1 and a[2]!=1:
        o=V[[k for k in range(NP) if SIDE[k]==sd]].any(0); 
        if o[i-30:i].any(): J.append(round(t,2))
for s,e,c,w in R:
    if c==1: continue
    off=CON[0 if c==3 else 1][int(s/F/H):int(e/F/H)]
    m=uniform_filter1d(off.astype(float),200).max() if len(off) else 0
    if off.sum()*H>.6: O.append((round(s/F,1),round(e/F,1),CN[c],round(float(off.sum()*H),2)))
hp=set(HP); print('in-voice cuts at sentence/silence points (must be 0):',[c for c in C if not any(abs(h/F-c)<.02 for h in hp)])
print('J-cut',len(J),J[:20]);print('cut inside voice',len(C),C[:30]);print('CU with >0.6s offcam content',len(O),O[:40])
print('wide<7',[(round(x[0]/F,1),round((x[1]-x[0])/F,1)) for x in R if x[2]==1 and x[1]-x[0]<wm],'CU<1.2',sum(x[2]!=1 and (x[1]-x[0])/F<1.2 for x in R))
