"""DUMBPOD: satu folder podcast -> timeline. pakai: dumbpod.py FOLDER [--gaya calm|serius|rame] [--jawab jawab.json] [--catatan file.txt]
Kabar ke panel lewat baris '@@{json}' di stdout. Tiap langkah disimpan, jadi kalau terhenti bisa lanjut."""
import sys,os,hashlib,subprocess,threading,shutil,time,re,signal,traceback
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from alat import *
SINI=os.path.dirname(os.path.abspath(__file__)); PY=re.sub(r'pythonw\.exe$','python.exe',sys.executable,flags=re.I)
LANGKAH=[('kenali','Mengenali kamera dan mic',6),('suara','Merapikan suara',7),('bersih','Membersihkan suara yang bocor',0),('teks','Mendengarkan obrolan',56),('ketawa','Mencari ketawa',10),('kamera','Memilih kamera',12),('timeline','Menyusun timeline',9)]
class Maju:
    def __init__(s): s.sel=0; s.now=None
    def mulai(s,k): s.now=k; s.lapor(0)
    def lapor(s,x):
        b=0
        for k,t,w in LANGKAH:
            if k==s.now: kabar(langkah=k,teks=t,persen=round(min(99,b+w*x))); return
            b+=w
M=Maju(); ANAK=[]
def jalan(args,sub=True):
    p=subprocess.Popen([PY,*args],stdout=subprocess.PIPE,stderr=subprocess.PIPE,encoding='utf-8',errors='replace',env=dict(os.environ,PYTHONUTF8='1',PYTHONWARNINGS='ignore',TQDM_DISABLE='1')); ANAK.append(p); E=[]; pesan=None
    th=threading.Thread(target=lambda:E.extend(p.stderr.read().splitlines()[-25:])); th.start()
    for l in p.stdout:
        if l.startswith('@@'):
            j=json.loads(l[2:])
            if sub and 'sub' in j: M.lapor(j['sub'])
            pesan=j.get('masalah',pesan)
        else: catat('  ',l.rstrip())
    p.wait(); th.join()
    if p.returncode and pesan: raise Masalah(pesan)
    if p.returncode: raise RuntimeError(f'{os.path.basename(args[0])} berhenti ({p.returncode})\n'+'\n'.join(E))
def jejak(folder):
    s=hashlib.sha1(folder.encode()).hexdigest()[:12]; return CACHE+re.sub(r'[^\w-]+','_',os.path.basename(folder))[:40]+'_'+s
def cari_salam(K):
    """(mic, waktu) sapaan pembuka. kuat = assalamualaikum / selamat datang / welcome; lemah = halo"""
    kuat,lemah=[],[]
    for i,W in enumerate(K):
        for a,w in enumerate(W):
            if w['start']>360: break
            t=w['word'].lower(); n=' '.join(x['word'].lower() for x in W[a:a+3])
            if re.search(r'^\W*assalam|^\W*bismillah|^\W*selamat (datang|pagi|siang|sore|malam|kembali)|^\W*welcome',n): kuat.append((w['start'],i))
            elif re.match(r'\W*(halo|hallo|hello|hai)\b',t): lemah.append((w['start'],i))
    q=sorted(kuat) or sorted(lemah); return (q[0][1],q[0][0],[x for x,i in q if i==q[0][1] and x>q[0][0]+20]) if q else (None,None,[])
def utama(folder,jawab,gaya='calm'):
    folder=os.path.abspath(folder)
    if not os.path.isdir(folder): raise Masalah('Foldernya nggak ketemu. Kalau di hardisk luar, pastikan sudah tersambung.')
    if WIN: ke_url(folder.rstrip('\\')+'\\')                       # folder jaringan tanpa huruf drive: tolak sekarang, bukan sesudah 20 menit
    OUT=os.path.join(folder,'DUMBPOD')
    try: os.makedirs(OUT,exist_ok=True); open(OUT+'/.tes','w').close(); os.remove(OUT+'/.tes')
    except OSError: raise Masalah('Aku nggak bisa menyimpan ke folder ini. Pindahkan foldernya ke hardisk yang bisa ditulis, lalu coba lagi.')
    WD=jejak(folder); os.makedirs(WD,exist_ok=True); import kenali,audio; ada=lambda f:os.path.exists(WD+'/'+f)
    # 1. kamera & mic
    M.mulai('kenali'); V,A=kenali.cari(folder); sidik=hashlib.sha1(json.dumps([(x['path'],round(x['dur'],1),os.path.getsize(x['path'])) for x in V+A]).encode()).hexdigest()
    if ada('sidik') and open(WD+'/sidik').read()!=sidik: shutil.rmtree(WD); os.makedirs(WD)
    open(WD+'/sidik','w').write(sidik)
    if not V: raise Masalah('Aku nggak nemu video di folder ini. Pilih folder yang isinya file kamera dan rekaman mic.')
    if ada('folder.json'): J=baca(WD+'/folder.json')
    else:
        S,Y,sy=kenali.pilih_mic(V,A); lewat=[os.path.basename(v['path']) for v,s in zip(V,sy) if not s]
        cam=[dict(path=v['path'],w=v['v']['w'],h=v['v']['h'],tb=v['v']['tb'],ntsc=v['v']['ntsc'],ch=sum(a['ch'] for a in v['a']),v=v['v'],a=v['a'],**s) for v,s in zip(V,sy) if s]
        if not cam or len(cam)<2 and len(V)>1: raise Masalah('Video yang suaranya cocok dengan rekaman mic cuma %d. Pastikan semua file di folder ini dari episode yang sama.'%len(cam))
        need=sum(3*48000*a['dur']*2.4 for _,_,a in S)
        for d in (OUT,WD):
            if shutil.disk_usage(d).free<need: raise Masalah('Ruang kosong kurang. Butuh sekitar %.0f GB di %s.'%(need/1e9,'hardisk folder ini' if d==OUT else 'laptop ini'))
        J=dict(mic=[[p,c,a] for p,c,a in S],kam=cam,lewat=lewat); simpan(WD+'/folder.json',J)
    M.lapor(1); K=J['kam']
    # 2. suara
    M.mulai('suara'); RAW=audio.siapkan([(p,c,a) for p,c,a in J['mic']],WD)
    beres_b=ada('bersih.ok') and ada('gain.json') and all(os.path.exists(f'{OUT}/MIC {i+1}_bersih.wav') for i in range(len(baca(WD+'/gain.json')['g'])))
    if ada('gain.json') and (beres_b or all(ada(f'T{i+1}_gain.wav') for i in range(len(baca(WD+'/gain.json')['g'])))): G=baca(WD+'/gain.json')
    else:
        g,N,q=audio.gain(RAW,WD); hid=list(range(len(g))); aktif=[i for i in hid if q[i]>=3]
        if len(aktif)<2: raise Masalah('Yang kedengaran bicara cuma satu orang. Aku butuh rekaman mic terpisah untuk tiap orang.')
        if len(aktif)<len(g) and len(K)-1<len(g):                   # kanal recorder yang tidak dipakai siapa-siapa
            catat('mic kosong dibuang:',[i+1 for i in hid if i not in aktif]); hid=aktif
            for a,i in enumerate(hid): geser_file(f'{WD}/T{i+1}_gain.wav',f'{WD}/T{a+1}_gain.wav')
        G=dict(raw=[RAW[i] for i in hid],g=[g[i] for i in hid],N=N); simpan(WD+'/gain.json',G)
    NM=len(G['g']); own=np.load(WD+'/own5.npy') if ada('own5.npy') and (ada('mix.wav') or (ada('laugh.npz') and ada('kamera.json') and all(ada(f'g{i+1}.words.json') for i in range(NM)))) else audio.siapa(WD,NM); M.lapor(.8)
    if len(K)==1: return satu_kamera(folder,OUT,WD,J,K[0],NM,own,beres_b)
    # 3. siapa di kamera mana
    if jawab: simpan(WD+'/kamera.json',jawab)
    if ada('kamera.json'): R=baca(WD+'/kamera.json')
    else:
        solo=audio.saat_sendiri(own); R=kenali.peran_kamera(K,[dict(d0=k['d0'],k=k['k']) for k in K],solo); R['punya']={str(k):v for k,v in R['punya'].items()}
        if R['yakin']<.3:
            T=tanya(WD,K,R,solo); simpan(WD+'/ragu.json',R); kabar(tanya=T); return
        simpan(WD+'/kamera.json',R)
    punya={int(k):v for k,v in R['punya'].items()}; M.lapor(1); catat('wide',os.path.basename(K[R['wide']]['path']),'| dekat',{os.path.basename(K[k]['path']):[os.path.basename(G['raw'][m]) for m in v] for k,v in punya.items()})
    if len(punya)==1 and len(next(iter(punya.values())))==NM: return satu_kamera(folder,OUT,WD,J,K[R['wide']],NM,own,beres_b)      # dua sudut, tapi dua-duanya isinya semua orang
    # 4. bersih bocoran (CPU) + teks (GPU) barengan, lalu ketawa
    NAMA=[f'MIC {i+1}_bersih.wav' for i in range(NM)]; gagal=[]
    def bersih():
        try: jalan([SINI+'/dumbpod.py','--bersih',WD,OUT],sub=False)
        except Exception as e: gagal.append(e)
    th=None
    if not beres_b: th=threading.Thread(target=bersih); th.start()
    M.mulai('teks')
    if not all(ada(f'g{i+1}.words.json') for i in range(NM)): jalan([SINI+'/dengar.py','teks',WD,str(NM)])
    M.mulai('ketawa')
    if not ada('laugh.npz'): jalan([SINI+'/dengar.py','ketawa',WD])
    if th:
        if th.is_alive(): M.mulai('bersih')
        th.join()
        if gagal: raise gagal[0]
    # 5. peran orang + rencana kamera
    M.mulai('kamera'); W=[[w for w in baca(f'{WD}/g{i+1}.words.json') if own[i,int(w['start']*200):int(w['end']*200)+10].mean()>.35] for i in range(NM)]
    if sum(map(len,W))<50: raise Masalah('Obrolannya hampir nggak kedengaran di rekaman mic. Cek file mic-nya.')
    buka,salam,ulang=cari_salam(W); bicara=own.sum(1); wide=K[R['wide']]; f=wide['tb']*(1000/1001 if wide['ntsc'] else 1); satu=all(len(v)==1 for v in punya.values()) and len(punya)==NM
    milik={m:k for k,v in punya.items() for m in v}
    if satu and NM==2: host=buka if buka is not None else int(np.argmin(bicara)); urut=[1-host,host]; label=['tamu','host']; kam=[milik[urut[0]],milik[host]]
    elif satu:
        host=buka if buka is not None else int(np.argsort(bicara)[-2]); x=[i for i in range(NM) if i!=host]; u=max(x,key=lambda i:bicara[i]); u=u if bicara[u]>.6*bicara[host] else host    # pembicara utama
        urut=[i for i in range(NM) if i!=u]+[u]; nm={host:'host',u:'tamu' if u!=host else 'host'}; z=2; label=[]
        for i in urut:
            if i in nm: label.append(nm[i])
            else: label.append(f'orang {z}'); z+=1
        kam=[milik[i] for i in urut]
    elif NM>2 and len(punya)==2 and sorted(map(len,punya.values()))==[1,NM-1]:
        duo=max(punya,key=lambda k:len(punya[k])); sol=min(punya,key=lambda k:len(punya[k])); host=punya[sol][0]; urut=punya[duo]+[host]; label=['tamu','host']; kam=[duo,sol]
    elif punya and all(len(v)==1 for v in punya.values()):          # sebagian orang cuma kelihatan di wide
        host=buka if buka is not None else int(np.argmin(bicara)); u=max((i for i in range(NM) if i!=host),key=lambda i:bicara[i]); urut=[i for i in range(NM) if i not in (u,host)]+([u,host] if NM==2 else [host,u]); z=2; label=[]
        for i in urut:
            if i==host: label.append('host')
            elif i==u: label.append('tamu')
            else: label.append(f'orang {z}'); z+=1
        kam=[milik.get(i) for i in urut]
    else: raise Masalah('Susunan kameranya belum bisa aku baca: %d orang bicara, kamera dekatnya %d. Kirim folder ini ke Mas Jaya supaya ditambahkan.'%(NM,len(punya)))
    # sapaan bukan dari host (mis. tamu menjawab salam): tetap dipakai sebagai awal video
    ped=dict(fps=f,tb=wide['tb'],ntsc=wide['ntsc'],urut=urut,host=urut.index(host),nama=[x.capitalize() for x in (label if len(label)==NM else [f'tamu {i+1}' for i in range(NM-1)]+['host'])],label=label,salam=salam,rec=own.shape[1]*.005,kam=[wide]+[K[i] for i in kam if i is not None])
    ped['gaya']=gaya; ada_kam=[i for i in kam if i is not None]; per=[i for q,i in enumerate(kam) for _ in range(1 if len(label)==NM else ([NM-1,1][q]))]      # kamera dekat tiap orang
    ped['kam_orang']=[None if i is None or len(punya[i])>1 else 1+ada_kam.index(i) for i in per]
    simpan(WD+'/peran.json',ped); rencana=[SINI+('/rencana3.py' if len(label)==NM and NM>=3 else '/rencana2.py'),WD]; jalan(rencana)
    if not ada('ekspresi.json'):                                    # gumaman yang wajahnya ekspresif tetap dianggap giliran
        try: M.lapor(.1); jalan([SINI+'/ekspresi.py',WD]); jalan(rencana)
        except Exception as e: catat('ekspresi dilewati:',e)
    if rencana[0].endswith('rencana2.py'): jalan([SINI+'/aturan2.py',WD])
    P=baca(WD+'/plan.json')
    if ulang: P.setdefault('check',[]).append((int(ulang[-1]*f),'salam diulang di sini, mungkin pembukaannya diambil ulang'))
    if None in kam:                                                 # kamera 2.. dirapatkan; orang tanpa kamera dekat -> wide
        peta={1:1}; no=2; kosong=[]
        for q,i in enumerate(kam):
            if i is None: peta[q+2]=1; kosong.append(label[q])
            else: peta[q+2]=no; no+=1
        L=[]
        for s,e,c,w in P['plan']:
            w=w if kam[c-2] is not None or c==1 else w+' (tidak punya kamera dekat, jadi wide)'
            if L and L[-1][2]==peta[c]: L[-1][1]=e
            else: L.append([s,e,peta[c],w])
        P['plan']=L; ped['label_kam']=[l for l,i in zip(label,kam) if i is not None]
    akhir(folder,OUT,WD,J,ped,P,[NAMA[i] for i in urut],{'WIDE':os.path.basename(wide['path']),**{l.upper():os.path.basename(K[k]['path']) for l,k in zip(label,kam) if k is not None}},R.get('yakin',1))
def akhir(folder,OUT,WD,J,ped,P,AUD,siapa_kam,yakin):
    # 6. XML
    M.mulai('timeline'); import tulis; n=1; nm=re.sub(r'[/:]','-',os.path.basename(folder)) or 'Podcast'; gy=f" {ped['gaya']}" if ped.get('gaya') else ''
    while any(x.startswith(f'{nm} - DUMBPOD v{n}') and not x[len(f'{nm} - DUMBPOD v{n}')].isdigit() for x in os.listdir(OUT)): n+=1
    import tulis as T_; _k=T_.kabar; T_.kabar=lambda **k:M.lapor(k['sub']) if 'sub' in k else _k(**k)
    X=os.path.join(OUT,f'{nm} - DUMBPOD v{n}{gy}.xml'); r=tulis.tulis(P,ped,X,f'{nm} - DUMBPOD v{n}{gy}',[OUT+'/'+x for x in AUD])
    r.update(xml=X,sequence=f'{nm} - DUMBPOD v{n}{gy}',lewat=J['lewat'],kamera=siapa_kam,yakin=yakin); simpan(WD+'/hasil.json',r)
    for z in os.listdir(WD):                                   # audio sementara (±1 GB) dibuang, hasil dengar & rencana disimpan
        if z.endswith('.wav'): os.remove(WD+'/'+z)
    kabar(selesai=r,persen=100)
def satu_kamera(folder,OUT,WD,J,w,NM,own,beres_b):
    """semua orang di satu kamera: tidak ada ganti kamera, cuma audio bersih yang sudah sinkron"""
    M.mulai('teks'); NAMA=[f'MIC {i+1}_bersih.wav' for i in range(NM)]
    if not beres_b: jalan([SINI+'/dumbpod.py','--bersih',WD,OUT])
    f=w['tb']*(1000/1001 if w['ntsc'] else 1); rec=own.shape[1]*.005; urut=list(range(NM))
    ped=dict(fps=f,tb=w['tb'],ntsc=w['ntsc'],urut=urut,host=0,label=[],nama=[],salam=None,rec=rec,kam=[w]); simpan(WD+'/peran.json',ped)
    return akhir(folder,OUT,WD,J,ped,dict(plan=[[0,int(rec*f),1,'satu kamera, tidak ada ganti kamera']],total=int(rec*f),trim0=0,check=[]),NAMA,{'WIDE':os.path.basename(w['path'])},1)
def tanya(WD,K,R,solo):
    """hanya kalau tidak yakin: gambar tiap kamera dekat + contoh suara tiap mic"""
    import soundfile as sf; T=dict(kamera=[],mic=[],wide=R['wide'])
    t0=next((s[0][0] for s in solo if s),60)
    for i,k in enumerate(K):
        p=f'{WD}/kam{i}.jpg'; t=t0+1; subprocess.run([FF,'-nostdin','-y','-v','error','-ss','%.2f'%(t+k['d0']+k['k']*t),'-i',k['path'],'-frames:v','1','-vf','scale=480:-2',p]); T['kamera'].append(dict(id=i,gambar=p,wide=i==R['wide']))
    for m,s in enumerate(solo):
        t=s[0][0] if s else 60; y,sr=sf.read(f'{WD}/T{m+1}_gain.wav',start=int(t*48000),stop=int((t+5)*48000)); sf.write(f'{WD}/mic{m}.wav',y,sr,subtype='PCM_16'); T['mic'].append(dict(id=m,suara=f'{WD}/mic{m}.wav',tebakan=next((int(k) for k,v in R['punya'].items() if m in v),None)))
    return T
if __name__=='__main__':
    a=sys.argv[1:]
    if '--catatan' in a: sys.stdout=sys.stderr=open(a[a.index('--catatan')+1],'w',encoding='utf-8',buffering=1)      # Windows: pythonw tidak punya layar
    elif WIN: sys.stdout.reconfigure(encoding='utf-8')
    if a[0]=='--bersih':
        import audio; WD,OUT=a[1:3]; G=baca(WD+'/gain.json')
        try: audio.bersih(G['raw'],G['g'],G['N'],WD,OUT,[f'MIC {i+1}_bersih.wav' for i in range(len(G['g']))])
        except Masalah as e: kabar(masalah=str(e)); sys.exit(2)
        open(WD+'/bersih.ok','w').close(); sys.exit()
    def berhenti(*_):
        for p in ANAK:
            if p.poll() is None: p.terminate()
        os._exit(1)
    signal.signal(signal.SIGTERM,berhenti)
    subprocess.Popen(['/usr/bin/caffeinate','-i','-w',str(os.getpid())]) if os.path.exists('/usr/bin/caffeinate') else None
    if WIN: import ctypes; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)      # jangan tidur selama jalan
    try: utama(a[0],baca(a[a.index('--jawab')+1]) if '--jawab' in a else None,a[a.index('--gaya')+1] if '--gaya' in a else 'calm')
    except Masalah as e: kabar(masalah=str(e)); sys.exit(2)
    except Exception as e: catat(traceback.format_exc()); kabar(masalah='Ada yang macet di tengah jalan. Coba klik sekali lagi, nanti lanjut dari langkah terakhir. Kalau masih macet, kirim catatannya ke Mas Jaya.',detail=str(e)[-600:]); sys.exit(3)
