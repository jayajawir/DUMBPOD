"""Rencana 3+ orang, tiap orang punya close-up: WIDE=1, orang p = kamera p+2; orang TERAKHIR = pembicara utama. Dari putbal-edit 4kamera/plan5.py."""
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
CN={1:'WIDE',**{i+2:n.upper() for i,n in enumerate(NM)}}; PU=NP-1; CAMS=range(1,NP+2); HOST=K_['host']
Y=gaya.ambil(K_); G=dict(cut=Y['cut'],off=1.5,wide=Y['wide'],wlong=.3,wl0=11,culong=Y['culong'],cu0=Y['cu0'],short=.2,sil=.6,wrong=1.5,wmin=Y['wmin'],cumin=Y['cumin'])
own=np.load(S+'/own5.npy')[ORD];E=np.load(S+'/E5.npy')[ORD];N=own.shape[1];END=N*H
def clean(x):
    x=x.copy()
    for val,L in ((False,24),(True,8)):
        d=np.flatnonzero(np.diff(np.r_[0,(x==val).astype(int),0]))
        for a,b in zip(d[::2],d[1::2]):
            if b-a<L and a>0 and b<N: x[a:b]=not val
    return x
V=np.array([clean(o) for o in own])
FILL=set("iya ya yaa iyah he'eh heeh hem hmm hm mm em oke ok okay betul bener benar oh o oo wow wah haha hehe eh nggih mantap siap ah loh lho nah aduh gitu tuh kan sip masya allah masyaallah mashaallah mashallah alhamdulillah subhanallah subhanaallah insya insyaallah inshallah inshaallah amin aamiin ameen he huh yes yep yeah yup uh um uhhuh mhm mmhmm right exactly sure true really of course i see correct good great absolutely definitely terima kasih makasih beneran banget sih dong lah deh prof professor ustadz ustaz so and but well no".split())
STOP=set("dan yang kita itu ini untuk karena kemudian terus atau tapi tetapi juga di ke dari dengan apa aku saya kalau kalo jadi nah sama buat bahwa agar supaya ketika saat pada lebih sangat ada akan bisa harus mau udah sudah eh em the a an and or but of to in on at for from with that this which who is are was were be been i you he she we they it my your his her our their so because if when as by not very have has had will would can could should do did does about into than then what how um uh like just also".split())
norm=lambda w:re.sub(r"[^a-z0-9']","",w.lower())
W=[]
for i in range(NP):
    for w in kata(i):
        a,b=int(w['start']/H),min(N,max(int(w['end']/H),int(w['start']/H)+10))
        if a<N and V[i,a:b].mean()>=.35: W.append(dict(s=w['start'],e=w['end'],w=w['word'].strip(),p=i))
W.sort(key=lambda w:w['s'])
z=np.load(S+'/laugh.npz');LT,LP=z['t'],z['p'];U=[]
for i in range(NP):
    d=np.flatnonzero(np.diff(np.r_[0,V[i].astype(int),0]));R=[]
    for a,b in zip(d[::2],d[1::2]):
        if R and (a-R[-1][1])*H<=.5: R[-1][1]=b
        else: R.append([a,b])
    ws=[w for w in W if w['p']==i];mid=np.array([(w['s']+w['e'])/2 for w in ws])
    for a,b in R:
        t=[ws[k] for k in np.flatnonzero((mid>=a*H-.15)&(mid<=b*H+.15))];v=V[i,a:b].sum()*H
        tok=[norm(w['w']) for w in t if norm(w['w'])];q=LP[(LT>=a*H-.7)&(LT<=b*H)];lg=float(q.max()) if len(q) else 0
        if not tok: k='laugh' if v>=.5 and lg>=.04 else 'noise'
        elif all(x in FILL for x in tok) or (len(tok)<=2 and v<.9): k='bc'
        else: k='talk'
        U.append(dict(s=float(a*H),e=float(b*H),v=float(v),p=i,txt=' '.join(w['w'] for w in t),k=k,lg=lg,n=len(tok)))
for u in U:
    if u['k']=='noise':
        a,b=int(u['s']/H),int(u['e']/H)
        if u['v']<.3 or np.percentile(E[u['p']][a:b+1],80)<-32: V[u['p'],a:b+1]=False
for u in U:
    if u['k']=='bc' and u['v']>=1.:
        a,b=int(u['s']/H),int(u['e']/H)
        if not np.delete(V,u['p'],0).any(0)[max(0,a-60):b+60].any(): u['k']='talk'
U.sort(key=lambda u:u['s']);json.dump(U,open(S+'/utt.json','w'));np.save(S+'/V.npy',V)
T=[]
for u in U:
    if u['k']!='talk': continue
    if T and T[-1]['p']==u['p']: T[-1]['e']=max(T[-1]['e'],u['e']);continue
    if T and u['e']<=T[-1]['e']: continue
    T.append(dict(s=u['s'],e=u['e'],p=u['p']))
CON=np.zeros((NP,N),bool)
for u in U:
    if u['k'] in('talk','laugh'): a,b=int(u['s']/H),int(u['e']/H);CON[u['p'],a:b]|=V[u['p'],a:b]
ANY=V.any(0)
def pe(i):
    j=i-1
    while j>0 and not ANY[j]: j-=1
    return j+1
def fb(on,p):
    f=int(np.floor((on*H-.02)*F));g=int(np.floor((on*H-.05)*F));return g if g>=int(np.ceil(p*H*F)) else f
HP={};SP={};SIL={}
for u in T[1:]: on=int(round(u['s']/H));HP[fb(on,pe(on))]=on*H
# onset of every content utterance (interjections) may also be a hard cut
for u in U:
    if u['k']=='talk' and u['v']>=1.: on=int(round(u['s']/H));HP.setdefault(fb(on,pe(on)),on*H)
gaya.tandai(U,W,norm,FILL,V,H,baca(S+'/ekspresi.json') if os.path.exists(S+'/ekspresi.json') else {});json.dump(U,open(S+'/utt.json','w'));JW=gaya.jawaban(U,Y); IM=np.zeros((NP,N+1));IB=np.zeros(N+1)
for u in JW:      # jawaban pendek yang berisi juga giliran
    a,b=int(u['s']/H),int(u['e']/H);CON[u['p'],a:b]|=V[u['p'],a:b];IM[u['p'],a]+=1;IB[a]+=u['tumpuk']<.25;HP.setdefault(fb(a,pe(a)),a*H)
cI=np.cumsum(IM,1);cB=np.cumsum(IB)
wp=0;we=np.array([w['e'] for w in W]);wsS=np.array([w['s'] for w in W])
q=np.flatnonzero(np.diff(np.r_[0,(~ANY).astype(int),0]))
for a,b in zip(q[::2],q[1::2]):
    L=(b-a)*H
    if L<.18 or b>=N or a==0: continue
    k=np.flatnonzero((wsS<a*H+.02)&(we>a*H-1.2));x=W[k[-1]] if len(k) else None
    if x is None: SIL[fb(b,a)]=b*H;continue
    pv=norm(x['w'])
    if pv in STOP: continue
    (SP if L>=.28 and (x['w'][-1:] in '.?!' or L>=.6) else SIL)[fb(b,a)]=b*H
TOTAL=int(END*F);HP,SP,SIL=[{k:v for k,v in d.items() if 0<k<TOTAL} for d in (HP,SP,SIL)];PT={**SIL,**SP,**HP};HARD=set(HP)|set(SP)
C=np.c_[np.zeros(NP),np.cumsum(CON,1)]*H;hf=lambda f:min(N,int(f/F/H))
# overlap (two people with content/laughter at once) -> CU is bad there
OV=np.r_[0,np.cumsum(CON.sum(0)>=2)]*H
HC=np.zeros(N)
for u in U:
    if u['p']<PU and u['k']=='talk' and 1.1<=u['v']<=8:
        a,b=int(u['s']/H),int(u['e']/H)
        if (CON[PU][a:b]&CON[u['p']][a:b]).sum()*H<.45*u['v'] and any(norm(x) not in FILL for x in u['txt'].split()): HC[a:b]=CON[u['p']][a:b]&~np.delete(CON,u['p'],0)[:,a:b].any(0)
HC=np.r_[0,np.cumsum(HC)]*H
# ---- opening/closing hand-set anchors via argv json (frames)
salam=salam_pertama(W); PTS=sorted(PT); A=[]; end=TOTAL; NOTE=[]
near=lambda t,lo,hi:min((p for p in PTS if lo<=p/F<=hi),key=lambda p:abs(p/F-t),default=None)
AWAL=max(0,int(np.floor((salam-.03)*F))-3)
sp=next((w['p'] for w in W if w['s']>=salam),0); a1=near(salam+6,salam+3,salam+12)
if a1 and K_.get('salam') is not None:
    a2=near(a1/F+7,a1/F+5,a1/F+12) or a1+int(7*F); A=[dict(s=0,e=a1,c=sp+2,why='pembuka: salam '+NM[sp]),dict(s=a1,e=a2,c=1,why='wide: pembukaan')]
else: NOTE.append((AWAL,'salam pembuka tidak ketemu, cek awal video'))
TT=[u['e'] for u in U if u['txt'] and u['e']>max(END-300,END/2) and TUTUP.search(u['txt'].lower())]
sisa=sum(u['e']-u['s'] for u in U if u['txt'] and u['s']>max(TT)+1) if TT else 0      # masih banyak obrolan sesudah salam = jangan dipotong
if sisa>20: NOTE.append((int(max(TT)*F),'salam penutup di sini, tapi sesudahnya masih ada obrolan; potong sendiri kalau memang di luar acara')); TT=[]
elif not TT: NOTE.append((max(0,int((max(u['e'] for u in U if u['txt'])-5)*F)),'salam penutup tidak ketemu, cek akhir video'))
end=min(TOTAL,int((max(TT or [u['e'] for u in U if u['txt']])+.8)*F))
z1=near(end/F-6.5,end/F-10,end/F-4)
if z1 and (not A or z1>A[-1]['e']+30*F): A.append(dict(s=z1,e=TOTAL,c=1,why='wide: penutup'))
fixed={a['s']:a for a in A}
NODE=sorted({0,TOTAL}|set(PT)|{a['s'] for a in A}|{a['e'] for a in A});NODE=[f for f in NODE if not any(a['s']<f<a['e'] for a in A)]
def st(f):
    i=hf(f);r=[(CON[p][i:i+160].argmax() if CON[p][i:i+160].any() else 999) for p in range(NP)];m=min(r);return 0 if m==999 else r.index(m)+2
ST={f:st(f) for f in NODE}
def seg(a,b,c):
    L=(b-a)/F;i,j=hf(a),hf(b);d=C[:,j]-C[:,i]
    if c==1: return Y['jernih']*(cB[j]-cB[i])+1.5*(HC[j]-HC[i])+G['wide']*L+G['wlong']*max(0,L-G['wl0'])
    ms=cI[:,j]-cI[:,i];w=d[c-2];return Y['miss']*(ms.sum()-ms[c-2])+G['off']*(d.sum()-w)+1.*(OV[j]-OV[i])+G['culong']*max(0,L-G['cu0'])+(Y['pendek'] if L<3 else 0)+(2. if w<.5 else 0)
best={(0,0):(0.,None)}
for n,a in enumerate(NODE[:-1]):
    for pc in range(NP+2):
        if (n,pc) not in best: continue
        cost=best[(n,pc)][0];fx=fixed.get(a)
        for c in ((fx['c'],) if fx else CAMS):
            edge=fx or any(x['e']==a for x in A)
            if c==pc and not edge: continue
            cc=0 if c==pc or a==0 else G['cut']+(0 if a in HARD else G['sil'])+(G['wrong'] if c!=1 and ST[a] not in(0,c) else 0)
            for m in range(n+1,len(NODE)):
                b=NODE[m];L=(b-a)/F
                if fx:
                    if b!=fx['e']: continue
                elif L>80 and b!=TOTAL: break
                elif L<(G['wmin'] if c==1 else G['cumin']) and b!=TOTAL: continue
                v=cost+cc+(0 if fx else seg(a,b,c))
                if v<best.get((m,c),(1e18,))[0]: best[(m,c)]=(v,(n,pc,c))
                if fx: break
k=min(((len(NODE)-1,c) for c in CAMS if (len(NODE)-1,c) in best),key=lambda k:best[k][0]);R=[]
while best[k][1]: n,pc,c=best[k][1];R.append([NODE[n],NODE[k[0]],c]);k=(n,pc)
R=R[::-1];cam=np.zeros(TOTAL,int);why={}
for s,e,c in R:
    cam[s:e]=c;i,j=hf(s),hf(e)
    if s in fixed: why[s]=fixed[s]['why'];continue
    if c==1:
        o=OV[j]-OV[i];d=sorted(C[:,j]-C[:,i])
        r='numpuk/ketawa bareng' if o>.8 else 'saling sahut' if d[1]>1 else 'napas, ganti kalimat'
        why[s]='wide: '+r
    else: why[s]=CN[c]+' bicara'
    why[s]+=' [cut: %s]'%('oper giliran' if s in HP else 'akhir kalimat/jeda')
# ---- refine (aturan XML user)
con=lambda u:[t for t in re.split(r'[\s-]+',u['txt'].lower()) if norm(t) and norm(t) not in FILL]
fon=lambda t:max(0,int(np.floor((t-.03)*F)));hits=[];check=list(NOTE);orig=cam.copy()
infix=lambda f:any(a['s']<=f<a['e'] for a in A)
def put(s,e,c,r): e=min(TOTAL,e);cam[s:e]=c;why[s]=r
def segs(a):
    c=np.r_[0,np.flatnonzero(np.diff(a))+1,len(a)];return [(int(s),int(e),int(a[s])) for s,e in zip(c,c[1:])]
for u in U:
    if u['k']=='laugh' or not con(u) or u['ulang'] and not u['ekspresi']: continue
    f0,f1=fon(u['s']),int(u['e']*F)+1
    if f1>=TOTAL or infix(f0): continue
    if u['p']<PU and u['v']>=Y['sela'] and np.mean(orig[f0:f1]==PU+2)>=.6:
        i,j=hf(f0),hf(f1);lap=(CON[PU][i:j]&CON[u['p']][i:j]).sum()*H
        if lap>.5*u['v']: check.append((f0,NM[u['p']]+' nyelip, '+NM[PU]+' tetap ngomong: '+u['txt'][:50]));continue
        put(f0,max(f1,f0+int(1.25*F)),u['p']+2,NM[u['p']]+' menyela: '+u['txt'][:50]);hits.append(('A',f0,f1,u['txt'][:60]))
    elif u['p']==PU and u['v']>=1.2 and np.mean((orig[f0:f1]>1)&(orig[f0:f1]<PU+2))>=.6 and len(con(u))>=2: check.append((f0,'selaan '+NM[PU]+': '+u['txt'][:50]))
for s,e,c in segs(cam):      # wide > 30 dtk: orang yang bicara sendiri >=5 dtk -> close-up
    if c!=1 or (e-s)/F<=30 or infix(s): continue
    for p in range(NP):
        a,b=hf(s),hf(e);o=np.delete(CON,p,0)[:,a:b].any(0);d=np.flatnonzero(np.diff(np.r_[0,(~o).astype(int),0]))
        for x,y in zip(d[::2],d[1::2]):
            on=np.flatnonzero(CON[p,a+x:a+y])
            if len(on)*H>=5:
                fs,fe=fon((a+x+on[0])*H),int((a+x+on[-1])*H*F)+2
                if fs-s>=5*F: put(fs,fe,p+2,NM[p]+' bicara sendiri, wide sudah lama');hits.append(('C',fs,fe,''))
for s,e,c in segs(cam)[1:-1]:
    if (e-s)/F<1 and not infix(s): cam[s:e]=cam[s-1]
Q=segs(cam)
for k in range(1,len(Q)-1):      # wide nyempil pendek sisa tumpang tindih
    s,e,c=Q[k]
    if c==1 and (e-s)/F<2.5 and not infix(s): cam[s:e]=cam[s-1]
Q=segs(cam);nj=0
for k in range(1,len(Q)):
    s,e,c=Q[k]
    if c==1 or infix(s): continue
    i=hf(s);o=CON[c-2]
    if not o[max(0,i-40):i].any(): continue
    j=i
    while j>1 and o[max(0,j-30):j].any(): j-=1
    g=fb(j,pe(j))
    if s-g<1.5*F and g-Q[k-1][0]>F and not infix(g): cam[g:s]=c;why[g]=why.get(s,'');nj+=1
print('geser J-cut',nj)
t0=AWAL
P=[[a,b,c,why.get(a,CN[c]+' lanjut')] for a,b,c in segs(cam[:end])]
json.dump(dict(plan=P,total=end,trim0=t0,check=check,hits=hits,ins=[]),open(S+'/plan.json','w'),default=int)
X=[x for x in P if x[1]>t0];D=(end-t0)/F
print('utt',{k:sum(u['k']==k for u in U) for k in('talk','bc','laugh','noise')},'pts',len(HP),len(SP),len(SIL))
print('shots',len(X),'%.1f/min'%(len(X)/(D/60)))
for c in CAMS:
    L=[(b-max(a,t0))/F for a,b,q,_ in X if q==c];print(CN[c],len(L),'%d%%'%(100*sum(L)/D),'min/med/max',np.round([min(L),np.median(L),max(L)],1) if L else '')
J=[];O=[];IN=[]
for a,b in zip(X,X[1:]):
    t=b[0]/F;i=int(t/H)
    if b[2]!=1 and CON[b[2]-2][max(0,i-30):i].any(): J.append((round(t,2),CN[b[2]]))
    if ANY[i-2:i+1].any(): IN.append(round(t,1))
for s,e,c,_ in X:
    if c==1: continue
    i,j=hf(s),hf(e);d=C[:,j]-C[:,i];o=d.sum()-d[c-2]
    if o>1: O.append((round(s/F,1),round(e/F,1),CN[c],round(float(o),1)))
print('J-cut',len(J),J);print('cut saat ada suara',len(IN),IN);print('CU >1 dtk isi orang lain',len(O),O)
print('wide<7',[(round(a/F,1),round((b-a)/F,1)) for a,b,c,_ in X if c==1 and (b-a)/F<7],'CU<1',sum(c!=1 and (b-a)/F<1 for a,b,c,_ in X))
print('hits',len(hits),'check',len(check))
