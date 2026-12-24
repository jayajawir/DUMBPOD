"""Aturan dari koreksi editor atas dua podcast, Desember 2026."""
import json,re,sys,numpy as np
from scipy.ndimage import uniform_filter1d
from alat import *
import gaya
S=sys.argv[1]; K_=baca(S+'/peran.json'); F=K_['fps']; H=.005; ORD=K_['urut']; NM=K_['nama']; NP=len(ORD)
TUTUP=re.compile(r"assalam|wassalam|bye|dadah|sampai jumpa|sampai ketemu")
def kata(i): return baca(f'{S}/g{ORD[i]+1}.words.json')
def salam_pertama(W): return K_['salam'] if K_.get('salam') is not None else (W[0]['s'] if W else 0)
def tutup_akhir(W,END):
    q=[w for w in W if w['s']>END-300 and TUTUP.search(w['w'].lower())]; return q[-1]['s'] if q else W[-1]['s']
import os
HOST=NP-1; DUO=NP>2
Y=gaya.ambil(K_); P=dict(host_v=Y['sela'], guest_v=1.2, laugh_sum=3.3, laugh_lg=.05, wide_min=2.5, wide_max=30, solo=5.0, cu_min=Y['cumin'], tail=.8)
base=S+'/plan.base.json'
J=json.load(open(base)); U=json.load(open(S+'/utt.json')); V=np.load(S+'/V.npy'); TOTAL=J['total']
HW=kata(HOST)
FILL=set("iya ya yaa iyah he'eh heeh hem hmm hm mm em oke ok okay betul bener benar oh o oo wah haha hehe eh nggih mantap siap ah loh lho nah aduh gitu tuh kan sip masya allah masyaallah alhamdulillah subhanallah insya insyaallah amin aamiin he huh yes yup yoi banget sih dong lah deh tat mas ustadz ustaz beneran itu dia luar biasa".split())
norm=lambda w:re.sub(r"[^a-z0-9']","",w.lower())
con=lambda u:[t for t in re.split(r'[\s-]+',u['txt'].lower()) if norm(t) and norm(t) not in FILL]
cam=np.zeros(TOTAL,int); why={}
for s,e,c,w in J['plan']: cam[s:e]=c; why[s]=w
orig=cam.copy()
tc=lambda f:'%02d:%05.2f'%divmod(f/F,60)
fon=lambda t:max(0,int(np.floor((t-.03)*F)))            # 1 frame sebelum suara
def put(s,e,c,r):
    s=max(0,s); e=min(TOTAL,e)
    if e>s: cam[s:e]=c; why[s]=r
hits=[]; check=[]
# A. host menyela cerita tamu dengan kalimat berisi -> close-up host, balik lagi (juga di dalam bagian INSERT)
for u in U:
    if not u['txt'] or u['k']=='laugh' or not con(u) or u['ulang'] and not u['ekspresi']: continue
    f0=fon(u['s']); f1=int(u['e']*F)
    if f1<=f0 or f1>=TOTAL: continue
    if u['p']==HOST and u['v']>=P['host_v'] and np.mean(orig[f0:f1]==2)>=.6:
        e=max(f1,f0+int(P['cu_min']*F)); put(f0,e,3,NM[HOST]+' menyela: '+u['txt'][:50]); hits.append(('A',f0,e,u['txt'][:50]))
    # selaan tamu: user biasanya membiarkan -> hanya ditandai
    elif u['p']!=HOST and u['v']>=P['guest_v'] and np.mean(orig[f0:f1]==3)>=.6 and len(con(u))>=2: check.append((f0,'selaan tamu: '+u['txt'][:50]))
# B. host close-up, DUA tamu ketawa/nyahut bareng -> wide pendek
cs=np.r_[0,np.cumsum(V[:HOST].sum(0))]*H; w3=int(3/H); L=[(u['s'],u['e'],u['lg'],u['p']) for u in U if u['p']!=HOST and u['lg']>=P['laugh_lg'] and (DUO or u['k']=='laugh' or not con(u))]
f=0
while f<TOTAL-72:
    i=int(f/F/H); t=f/F; near=[x for x in L if x[0]<t+3 and x[1]>t]
    if cam[f:f+72].min()==3==cam[f:f+72].max() and cs[min(len(cs)-1,i+w3)]-cs[i]>=(P['laugh_sum'] if DUO else 1.5) and near and (not DUO or len({x[3] for x in near})>1):
        s=fon(max(t,min(x[0] for x in near))); e=max(int(max(x[1] for x in near)*F),s+int(P['wide_min']*F)); e=min(e,s+int(7*F))
        put(s,e,1,'wide: tamu ketawa/nyahut'); hits.append(('B',s,e,'')); f=e+48
    else: f+=2
# C. wide > 30 dtk: kalau host bicara sendirian >=5 dtk di dalamnya -> close-up host
def segs(a):
    c=np.r_[0,np.flatnonzero(np.diff(a))+1,len(a)]; return [(int(s),int(e),int(a[s])) for s,e in zip(c,c[1:])]
for s,e,c in segs(cam):
    if c!=1 or (e-s)/F<=P['wide_max'] or s==0: continue
    a,b=int(s/F/H),int(e/F/H); o=V[:HOST,a:b].any(0); d=np.flatnonzero(np.diff(np.r_[0,o.astype(int),0]))
    iv=[(x,y) for x,y in zip(d[::2],d[1::2]) if (y-x)*H>.95]; q=[0]+[z for v in iv for z in v]+[b-a]
    for x,y in zip(q[::2],q[1::2]):
        on=np.flatnonzero(V[HOST,a+x:a+y])
        if len(on)*H>=P['solo']:
            fs,fe=fon((a+x+on[0])*H),int((a+x+on[-1])*H*F)+2
            if fs-s<5*F: continue
            put(fs,fe,3,NM[HOST]+' bicara sendiri, wide sudah lama'); hits.append(('C',fs,fe,''))
# D. pembuka: salam = close-up host -> sebut tamu = DUO ±3 dtk -> wide
sal=[K_['salam']] if K_.get('salam') is not None else []
AW=sorted(w['start'] for i in range(NP) for w in kata(i) if V[i,int(w['start']/H):int(w['end']/H)+10].mean()>=.35); t0=max(0,fon(sal[0] if sal else (AW[0] if AW else 0))-3)
g=next((w['start'] for w in HW if sal and sal[0]<w['start']<sal[0]+15 and re.search(r'kedatangan|tamu|bersama|bareng|dengan',w['word'].lower())),None)
if g: g=next((y['start'] for x,y in zip(HW,HW[1:]) if g<=x['start']<g+16 and x['word'].strip()[-1:] in '.?!'),g)   # pindah di akhir kalimatnya
if g: put(0,fon(g),3,'pembuka: salam '+NM[HOST]); put(fon(g),fon(g)+int(2.9*F),2,'pembuka: tamu disapa'); hits.append(('D',t0,fon(g)+int(2.9*F),'')); why[fon(g)+int(2.9*F)]='wide: pembukaan'
# E. penutup: wide cuma salam akhir ±6 dtk; potong ekor ±0,8 dtk sesudah kata terakhir
TT=[u['e'] for u in U if u['txt'] and u['e']>max(TOTAL/F-300,TOTAL/F/2) and TUTUP.search(u['txt'].lower())]
sisa=sum(u['e']-u['s'] for u in U if u['txt'] and u['s']>max(TT)+1) if TT else 0      # masih banyak obrolan sesudah salam = jangan dipotong
if sisa>20: check.append((int(max(TT)*F),'salam penutup di sini, tapi sesudahnya masih ada obrolan; potong sendiri kalau memang di luar acara')); TT=[]
elif not TT: check.append((max(0,int((max(u['e'] for u in U if u['txt'])-5)*F)),'salam penutup tidak ketemu, cek akhir video'))
end=min(TOTAL,int((max(TT or [u['e'] for u in U if u['txt']])+P['tail'])*F))
if not sal: check.append((t0,'salam pembuka tidak ketemu, cek awal video'))
s,e,c=segs(cam)[-1]
if c==1 and True:
    i=int((end/F-6.5)/H); z=np.flatnonzero(~V[HOST][max(0,i-200):i+400]); k=i if not len(z) else i-200+z[np.argmin(abs(z-200))]
    ws=int(k*H*F)
    if ws>s+int(1.2*F) and not V[:HOST,int(s/F/H):k].any(0).mean()>.3: put(s,ws,3,NM[HOST]+' menutup'); why[ws]='wide: penutup'; hits.append(('E',s,ws,''))
# F. DUA ORANG AKTIF BERSAMAAN di close-up tamu -> WIDE.
#    Kata editor: "kalo ketawa dan tamunya lanjut ngomong ya wide, karena ada aktivitas di kedua orang itu". Reaksi host saja BUKAN alasan.
#    syarat: host ketawa/nyahut SAMBIL tamu tetap bicara (suara numpuk >=0,5 dtk dan reaksi >=1,2 dtk, atau ketawa lg>=.08 numpuk >=0,2 dtk).
#    data: reaksi tanpa numpuk (<0,3 dtk) user biarkan close-up 37/40.
#    wide mulai di titik jeda tamu terakhir <=6 dtk sebelum reaksi (median editor ±1 dtk sebelum), tahan sampai titik jeda >=1 dtk sesudah reaksi, min 3 dtk.
PTS=sorted(int(k) for k in J.get('pts',{}))
for u in U:
    if DUO or u['p']!=0 or u['k']=='noise': continue
    i0,i1=int(u['s']/H),int(u['e']/H); ov=(V[0,i0:i1]&V[1,i0:i1]).sum()*H
    if not ((u['v']>=1.2 and ov>=.5) or (u['lg']>=.08 and ov>=.2)): continue
    f0,f1=fon(u['s']),int(u['e']*F)
    if f1>=TOTAL or np.mean(orig[f0:f1]==3)<.9: continue
    pre=[p for p in PTS if f0-6*F<=p<=f0 and orig[p]==3]; s=pre[-1] if pre else f0
    post=[p for p in PTS if p>=f1+int(1.0*F)]; e=post[0] if post else f1+int(2*F)
    e=max(e,s+int(3*F)); e=min(e,s+int(20*F))
    put(s,e,1,'wide: tamu ketawa/nyahut (%s) sambil host tetap bicara'%(u['txt'][:30] or 'ketawa')); hits.append(('F',s,e,u['txt'][:40]))
# G. pembicara baru mulai dengan potongan pendek ("soalnya Ustadz", "jadi mereka") lalu langsung lanjut -> cut di potongan itu, bukan di kalimat berikutnya
def segs_(a):
    c=np.r_[0,np.flatnonzero(np.diff(a))+1,len(a)]; return [(int(s),int(e),int(a[s])) for s,e in zip(c,c[1:])]
for s_,e_,c_ in segs_(cam)[1:]:
    if c_==1 or DUO: continue
    p=0 if c_==2 else 1; t=s_/F
    lead=[u for u in U if u['p']==p and u['k']!='noise' and t-2.5<=u['s']<t-.3 and u['e']>=t-.6]
    if not lead: continue
    a=lead[0]['s']; i0,i1=int(a/H),int(t/H)
    if V[1-p,i0:i1].mean()<.15 and cam[fon(a)-1]!=c_:
        put(fon(a),s_,c_,why.get(s_,'')+' [mulai di sahutan pembuka]'); hits.append(('G',fon(a),s_,lead[0]['txt'][:30]))
# buang sisa CU <1 dtk akibat tumpang tindih
R=segs(cam[:end]); 
for k in range(1,len(R)-1):
    a,b,c=R[k]
    if (b-a)/F<1: cam[a:b]=cam[a-1]
R=[[a,b,c,why.get(a,{1:'WIDE',2:'TAMU',3:'HOST'}[c]+' lanjut')] for a,b,c in segs(cam[:end])]; R[0][0]=0
J.update(plan=R,total=end,trim0=int(t0),check=check,hits=hits); J['ins']=[z for z in J['ins'] if z[0]<end]
json.dump(J,open(S+'/plan.json','w'),default=int)
for h in sorted(hits,key=lambda h:h[1]): print(h[0],tc(h[1]),'%.1fs'%((h[2]-h[1])/F),h[3])
print('potongan',len(R),'trim awal',t0,'akhir',end,'| perlu dicek user:',len(check))
for f,t in check: print('  CEK',tc(f),t)
