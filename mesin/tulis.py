"""plan.json + peran.json -> XML Premiere (gaya putbal-edit: track ditumpuk, satu enabled per potongan, marker alasan)."""
import uuid,os,urllib.parse,xml.etree.ElementTree as ET,numpy as np
from xml.sax.saxutils import escape as esc
from alat import *
def url(p): return ke_url(p).replace('%26','&amp;').replace('%3C','&lt;').replace('%3E','&gt;')      # %26 di pathurl: Premiere menolak seluruh XML tanpa pesan; harus &amp;
def rate(tb,nt): return f'<rate><timebase>{tb}</timebase><ntsc>{"TRUE" if nt else "FALSE"}</ntsc></rate>'
def tc(r): return f'<timecode>{r}<string>00:00:00:00</string><frame>0</frame><displayformat>NDF</displayformat></timecode>'
def lvl(v): return f'<filter><effect><name>Audio Levels</name><effectid>audiolevels</effectid><effectcategory>audiolevels</effectcategory><effecttype>audiolevels</effecttype><mediatype>audio</mediatype><pproBypass>false</pproBypass><parameter authoringApp="PremierePro"><parameterid>level</parameterid><name>Level</name><valuemin>0</valuemin><valuemax>3.98109</valuemax><value>{v}</value></parameter></effect></filter>'
def motion(sc,v): return f'<filter><effect><name>Basic Motion</name><effectid>basic</effectid><effectcategory>motion</effectcategory><effecttype>motion</effecttype><mediatype>video</mediatype><parameter authoringApp="PremierePro"><parameterid>scale</parameterid><name>Scale</name><valuemin>0</valuemin><valuemax>1000</valuemax><value>{sc:g}</value></parameter><parameter authoringApp="PremierePro"><parameterid>center</parameterid><name>Center</name><value><horiz>0</horiz><vert>{v}</vert></value></parameter></effect></filter>'
def kamera_ada(cam,s,K,F):
    """frame timeline [s..] kamera c tersedia? -> batas frame recorder (lo,hi) per kamera"""
    return [(int(np.ceil(-(c['d0'])*F))+1,int((c['dur']-c['d0'])*F)-2) for c in K]
def rapikan(plan,K,F,T0,T1):
    """potong ke batas timeline; bagian yang kameranya mati diganti wide (atau kamera lain yang hidup)"""
    n=T1-T0; a=np.zeros(n,int); why={}; B=kamera_ada(None,0,K,F); ganti=[]
    for s,e,c,w in plan:
        s2,e2=max(s,T0)-T0,min(e,T1)-T0
        if e2>s2: a[s2:e2]=c; why[s2]=w
    fr=np.arange(T0,T1); ada=np.array([(fr>=lo)&(fr<hi) for lo,hi in B]); hidup=ada[a-1,np.arange(n)]
    for f in np.flatnonzero(~hidup):
        x=[c for c in range(len(K)) if ada[c,f]]
        if x: a[f]=x[0]+1
    if (~hidup).any(): f=int(np.flatnonzero(~hidup)[0]); ganti.append((f+T0,'kamera di sini nggak merekam, diganti kamera lain (total %.0f dtk)'%((~hidup).sum()/F)))
    c=np.r_[0,np.flatnonzero(np.diff(a))+1,n]; return [(int(s),int(e),int(a[s]),why.get(int(s),'kamera pengganti')) for s,e in zip(c,c[1:])],B,ganti
def tulis(P,R,OUT,SEQ,AUD):
    F=R['fps']; K=R['kam']; RT=rate(R['tb'],R['ntsc']); TPF=254016000000*(1001 if R['ntsc'] else 1000)//(1000*R['tb']); T0,T1=P['trim0'],P['total']
    B=kamera_ada(None,0,K,F); T0=max(T0,min(b[0] for b in B)); T1=min(T1,max(b[1] for b in B),int(R['rec']*F)-1)
    plan,B,ganti=rapikan(P['plan'],K,F,T0,T1); TOTAL=T1-T0; LAB=['WIDE']+[n.upper() for n in R.get('label_kam',R['label'])]; W,Hh=K[0]['w'],K[0]['h']; CH=Hh
    def mot(i):
        sc=100*W/K[i]['w']; return '' if abs(sc-100)<.1 else motion(round(sc,3),0)      # kamera beda resolusi disamakan lebarnya
    seen=set(); n=[0]
    def vfile(i):
        if i in seen: return f'<file id="file-{i+1}"/>'
        seen.add(i); k=K[i]; r=rate(k['tb'],k['ntsc']); f=k['tb']*(1000/1001 if k['ntsc'] else 1); au=f'<audio><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>{k["ch"]}</channelcount></audio>' if k['ch'] else ''
        return f'<file id="file-{i+1}"><name>{esc(os.path.basename(k["path"]))}</name><pathurl>{url(k["path"])}</pathurl>{r}<duration>{int(round(k["dur"]*f))}</duration>{tc(r)}<media><video><samplecharacteristics>{r}<width>{k["w"]}</width><height>{k["h"]}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance></samplecharacteristics></video>{au}</media></file>'
    def item(mc,name,en,dur,s,e,a,fl,tail,attr=''):
        n[0]+=1; b=a+e-s
        return f'<clipitem id="clipitem-{n[0]}"{attr}><masterclipid>masterclip-{mc}</masterclipid><name>{esc(name)}</name><enabled>{"TRUE" if en else "FALSE"}</enabled><duration>{dur}</duration>{RT}<start>{s}</start><end>{e}</end><in>{a}</in><out>{b}</out><pproTicksIn>{a*TPF}</pproTicksIn><pproTicksOut>{b*TPF}</pproTicksOut>{"" if attr else "<alphatype>none</alphatype><pixelaspectratio>square</pixelaspectratio><anamorphic>FALSE</anamorphic>"}{fl}{tail}</clipitem>'
    vt=''; err=[]
    for i,k in enumerate(K):
        x=''
        for q,(s,e,c,w) in enumerate(plan):
            if not (B[i][0]<=s+T0 and e+T0<=B[i][1]): 
                if c==i+1: raise Masalah('Ada potongan yang kameranya tidak punya gambar. Laporkan ke Mas Jaya.')
                continue
            t=(s+T0)/F; o=t+k['d0']+k['k']*t; a=max(0,round(o*F)); err.append(abs(a/F-o)); x+=item(i+1,os.path.basename(k['path']),c==i+1,int(k['dur']*F),s,e,a,vfile(i),mot(i))
        vt+=f'<track TL.SQTrackShy="0" TL.SQTrackExpandedHeight="25" TL.SQTrackExpanded="0" MZ.TrackTargeted="{int(i==0)}">{x}<enabled>TRUE</enabled><locked>FALSE</locked></track>'
    LC,LM=(3.98109,None) if len(AUD)==2 else (1.99526,1.4092); at=''; RD=int(R['rec']*F)
    for i,p in enumerate(AUD):
        fl=f'<file id="file-{len(K)+i+1}"><name>{esc(os.path.basename(p))}</name><pathurl>{url(p)}</pathurl>{RT}<duration>{RD}</duration>{tc(RT)}<media><audio><samplecharacteristics><depth>24</depth><samplerate>48000</samplerate></samplecharacteristics><channelcount>1</channelcount></audio></media></file>'
        at+=f'<track TL.SQTrackAudioKeyframeStyle="0" TL.SQTrackShy="0" TL.SQTrackExpandedHeight="25" TL.SQTrackExpanded="0" MZ.TrackTargeted="1" PannerCurrentValue="0.5" PannerName="Balance" currentExplodedTrackIndex="0" totalExplodedTrackCount="1" premiereTrackType="Mono">'+item(len(K)+i+1,os.path.basename(p),True,RD,0,TOTAL,T0,fl,'<sourcetrack><mediatype>audio</mediatype><trackindex>1</trackindex></sourcetrack>'+lvl(LC),' premiereChannelType="mono"')+f'<enabled>TRUE</enabled><locked>FALSE</locked><outputchannelindex>{i%2+1}</outputchannelindex></track>'
    cek=[(max(0,int(f)-T0),w) for f,w in list(P.get('check',[]))+ganti if int(f)<T1]
    mk=''.join(f'<marker><name>{LAB[c-1]}</name><comment>{esc(w)}</comment><in>{s}</in><out>-1</out></marker>' for s,e,c,w in plan)+''.join(f'<marker><name>CEK</name><comment>{esc(w)}</comment><in>{f}</in><out>-1</out></marker>' for f,w in cek)
    grp=lambda i:f'<group><index>{i}</index><numchannels>1</numchannels><downmix>0</downmix><channel><index>{i}</index></channel></group>'
    x=(f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n<xmeml version="4"><sequence id="sequence-1" explodedTracks="true"><uuid>{uuid.uuid4()}</uuid><duration>{TOTAL}</duration>{RT}<name>{esc(SEQ)}</name><media><video><format><samplecharacteristics>{RT}<width>{W}</width><height>{CH}</height><anamorphic>FALSE</anamorphic><pixelaspectratio>square</pixelaspectratio><fielddominance>none</fielddominance><colordepth>24</colordepth></samplecharacteristics></format>{vt}</video>'
       f'<audio><numOutputChannels>2</numOutputChannels><format><samplecharacteristics><depth>16</depth><samplerate>48000</samplerate></samplecharacteristics></format><outputs>{grp(1)}{grp(2)}</outputs>{at}</audio></media>{tc(RT)}{mk}{lvl(LM) if LM else ""}</sequence></xmeml>')
    with open(OUT+'.tmp','w',encoding='utf-8') as f: f.write(x)
    q=ET.parse(OUT+'.tmp').getroot().find('sequence'); cnt=np.zeros(TOTAL,int)
    for i,t in enumerate(q.find('media/video').findall('track')):
        pv=0
        for c in t.findall('clipitem'):
            s,e=int(c.findtext('start')),int(c.findtext('end')); assert s>=pv and e>s and int(c.findtext('in'))>=0 and int(c.findtext('out'))<=int(K[i]['dur']*F)+1,(i,s,e); pv=e
            if c.findtext('enabled')=='TRUE': cnt[s:e]+=1
    assert (cnt==1).all(),'ada frame tanpa kamera atau dua kamera'
    for f in q.iter('pathurl'): assert os.path.exists(dari_url(f.text)),f.text
    geser_file(OUT+'.tmp',OUT); D=TOTAL/F
    return dict(potongan=len(plan),per_menit=round(len(plan)/(D/60),1),menit=round(D/60,1),cek=[[round(f/F,1),w] for f,w in cek],persen={LAB[c-1]:round(100*sum(e-s for s,e,x,_ in plan if x==c)/TOTAL) for c in range(1,len(K)+1)},err_ms=round(1000*max(err),1))
