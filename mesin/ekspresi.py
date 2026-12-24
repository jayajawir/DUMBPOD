"""Seberapa ekspresif wajah orang saat menggumam/mengulang/ketawa (dari close-up-nya sendiri, dibanding wajahnya sehari-hari). pakai: ekspresi.py WD"""
import sys,json,numpy as np
from concurrent.futures import ThreadPoolExecutor as TP
from alat import *
import kenali
KUNCI=('mouthSmileLeft','mouthSmileRight','jawOpen','browInnerUp','browOuterUpLeft','browOuterUpRight','eyeWideLeft','eyeWideRight','cheekSquintLeft','cheekSquintRight')
def skor_wajah():
    import mediapipe as mp; V=mp.tasks.vision
    L=V.FaceLandmarker.create_from_options(V.FaceLandmarkerOptions(base_options=mp.tasks.BaseOptions(model_asset_buffer=open(MODEL+'/face_landmarker.task','rb').read()),num_faces=1,min_face_detection_confidence=.4,output_face_blendshapes=True))
    def f(im):
        r=L.detect(mp.Image(image_format=mp.ImageFormat.SRGB,data=np.ascontiguousarray(im))).face_blendshapes
        if not r: return None
        d={c.category_name:c.score for c in r[0]}; return [d.get(k,0) for k in KUNCI]
    return f
def utama(WD,simpan_ke='ekspresi.json'):
    R=baca(WD+'/peran.json'); U=baca(WD+'/utt.json'); NP=len(R['urut']); kam=R.get('kam_orang') or [i+1 for i in range(NP)]      # indeks kamera close-up tiap orang (None = tidak punya)
    J=[(n,u['p'],u['s']+(u['e']-u['s'])*q) for n,u in enumerate(U) if u['k'] in('bc','laugh') and u['isi']==0 and u['v']>=.3 and kam[u['p']] for q in (.6,)]
    tepi=min(60,R['rec']*.1); rng=np.random.default_rng(1); D=[(-1,p,t) for p in range(NP) if kam[p] for t in np.sort(rng.uniform(tepi,R['rec']-tepi,24))]; f=skor_wajah(); H={}; semua=J+D
    def ambil(j): k=R['kam'][kam[j[1]]]; return kenali.bingkai(k['path'],j[2]+k['d0']+k['k']*j[2],640,360)
    with TP(6) as p:
        for i,(j,im) in enumerate(zip(semua,p.map(ambil,semua))):
            if i%40==0: kabar(sub=i/len(semua))
            x=None if im is None else f(im)
            if x: H.setdefault((j[0],j[1]),[]).append(x)
    O={}
    for (n,p),x in H.items():
        if n<0: continue
        d=np.array(H.get((-1,p),x)); z=(np.array(x)-np.median(d,0))/(np.percentile(d,90,0)-np.median(d,0)+.06); g=lambda *i:z[:,list(i)].mean(1)
        m={'senyum':g(0,1),'mulut':g(2),'alis':g(3,4,5),'mata':g(6,7)}; k=max(m,key=lambda k:m[k].max()); O['%d_%.2f'%(p,U[n]['s'])]=[round(float(np.array(x)[:,:2].mean(1).max()),2),round(float(m[k].max()),2),k]      # senyum mutlak 0-1, lalu nilai relatif
    simpan(WD+'/'+simpan_ke,O); return O
if __name__=='__main__': utama(sys.argv[1])
