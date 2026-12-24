"""Gaya penyutradaraan. Tiap gaya = harga yang dibayar perencana kamera.
sahut : jawaban pendek mana yang dianggap giliran (detik suara minimal; isi = ada kata berisi, bukan cuma iya/hmm)
miss  : harga tiap jawaban yang orangnya tidak kelihatan di layar (tinggi = rajin berpindah)
cut   : harga tiap pindah kamera (tinggi = tenang) | cu0/culong: sesudah berapa detik close-up mulai terasa kelamaan
wmin  : wide minimal (detik) | wide: harga wide per detik (tinggi = lebih suka close-up)

DASAR PENELITIAN (naskahnya dibaca langsung):
- Gumaman ("iya", "hmm") bukan giliran bicara; 73% suara yang bertumpuk memang gumaman. Levinson & Torreira 2015, Frontiers in Psychology. -> jawaban()
- Tumpang tindih di bawah 120 md tidak terdengar sebagai tumpang tindih. Heldner 2011, dikutip di naskah yang sama. -> tandai()
- Penonton obrolan 2 orang: 74% waktu melihat yang bicara, pindah orang rata-rata tiap 3 dtk, mata pindah 0,3-0,5 dtk SESUDAH orang mulai bicara. Hirvenkari dkk. 2013, PLoS ONE. -> miss
- Dua orang numpuk/cepat bergantian = wide, tapi kebanyakan wide dinilai monoton oleh sutradara TV; tiap gambar 3-15 dtk, lewat itu tampilkan reaksi. Ranjan dkk. 2008, CHI. -> jernih, rame.cu0
- Jangan tinggalkan tokoh utama untuk baris pendek orang lain; gaya = bobot tiap kebiasaan. Leake dkk. 2017, SIGGRAPH. -> serius, dan bentuk GAYA ini
CONTOH DI PANEL, pindah kamera per menit, diukur dari YouTube 24 Des 2026 (1 episode per podcast, 2-4 menit cuplikan mulai menit 25 dan 40):
  Deddy Corbuzier 9,0 | Vindes 7,5-11,6 | PWK 11 | Raditya Dika 9-17 | Endgame Gita Wirjawan 0-1. DUMBPOD di episode uji: calm 4,8, serius 3,2, rame 7,3.

SELEBIHNYA (angka cut, wide, wmin, cumin, calm.cu0) disetel dari XML editan user, bukan dari penelitian."""
import os,json
GAYA=dict(
 calm  =dict(sahut=.5,gumam=9.,miss=1.0,jernih=.8,pendek=.3,sela=1.2,cut=.8,cu0=32,culong=.25,wmin=7.,wide=.2,cumin=1.2),     # PutBal: ditahan, tapi sahut-sahutan tetap hidup
 serius=dict(sahut=1.2,gumam=9.,miss=.3,jernih=.3,pendek=1.,sela=2.2,cut=1.6,cu0=50,culong=.12,wmin=8.,wide=.3,cumin=2.5),    # cerita dalam: jarang pindah
 rame  =dict(sahut=.35,gumam=.6,miss=1.4,jernih=1.,pendek=.2,sela=.9,cut=.45,cu0=15,culong=.4,wmin=4.,wide=.22,cumin=1.),    # seru: cepat, reaksi pendengar ikut kelihatan
)
def ambil(K): return {**GAYA[K.get('gaya') or 'calm'],**json.loads(os.environ.get('DUMBPOD_COBA','{}'))}
SENYUM=.45
def tandai(U,W,norm,FILL,V,H,EK={}):
    """u['ekspresi'] = wajahnya jelas senyum/ketawa atau kaget (dari ekspresi.json); u['isi'] = banyak kata baru (bukan gumaman, bukan mengulang ucapan lawan bicara 8 dtk terakhir); u['tumpuk'] = bagian yang bersamaan dengan suara orang lain"""
    import re,numpy as np
    pk=lambda s:[norm(x) for x in re.split(r'[\s-]+',s) if norm(x)]
    akar=lambda x:re.sub(r'(nya|lah|kah|an)$','',x) if len(x)>5 else x
    for u in U:
        x=EK.get('%d_%.2f'%(u['p'],u['s'])); u['ekspresi']=bool(x and (x[0]>=SENYUM or x[1]>=5))
        lawan={akar(k) for w in W if w['p']!=u['p'] and u['s']-8<w['s']<u['s']+.4 for k in pk(w['w'])}
        k=[x for x in pk(u['txt']) if x not in FILL]; u['isi']=sum(akar(x) not in lawan for x in k); u['ulang']=bool(k) and u['isi']==0
        a,b=int(u['s']/H),int(u['e']/H)+1; o=np.delete(V,u['p'],0)[:,a:b].any(0); u['tumpuk']=0. if o.sum()*H<.12 else float(o.mean())      # numpuk <120 md tidak terdengar numpuk (Heldner 2011)
def jawaban(U,Y):
    """ucapan yang layak dianggap giliran: ada isi baru, atau gumaman/ulangan yang wajahnya ekspresif"""
    return [u for u in U if (u['k'] in('talk','bc') and ((u['isi']>0 and u['v']>=Y['sahut']) or u['v']>=Y['gumam'])) or (u.get('ekspresi') and u['v']>=.3)]
