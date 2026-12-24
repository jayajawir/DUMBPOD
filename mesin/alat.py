"""Alat bersama: lokasi, ffmpeg, kabar progres, error berbahasa biasa."""
import json,os,re,subprocess,sys,time,urllib.parse
WIN=os.name=='nt'
if WIN:                                                 # ffmpeg dkk jangan memunculkan jendela hitam
    class _Diam(subprocess.Popen):
        def __init__(s,*a,**k): k['creationflags']=k.get('creationflags',0)|0x08000000; super().__init__(*a,**k)
    subprocess.Popen=_Diam
DATA=os.environ.get('DUMBPOD_DATA') or (os.path.join(os.environ['LOCALAPPDATA'],'DUMBPOD') if WIN else os.path.expanduser('~/Library/Application Support/DUMBPOD'))
CACHE=DATA+'/cache/' if WIN else os.path.expanduser('~/Library/Caches/DUMBPOD/')
MODEL=DATA+'/model'
def _ff():
    if WIN: import imageio_ffmpeg; return imageio_ffmpeg.get_ffmpeg_exe()
    for p in (DATA+'/bin/ffmpeg',os.path.expanduser('~/.local/bin/ffmpeg'),'/opt/homebrew/bin/ffmpeg','/usr/local/bin/ffmpeg'):
        if os.path.exists(p): return p
    return 'ffmpeg'
FF=_ff()
class Masalah(Exception): """error yang teksnya langsung ditampilkan ke pemakai"""
def kabar(**k): print('@@'+json.dumps(k,ensure_ascii=False),flush=True)
def catat(*a): print(*a,flush=True)
def simpan(p,o):
    t=p+'.tmp'
    with open(t,'w',encoding='utf-8') as f: json.dump(o,f,ensure_ascii=False,default=lambda x:x.item())
    geser_file(t,p)
def baca(p):
    with open(p,encoding='utf-8') as f: return json.load(f)
def geser_file(a,b):
    """os.replace; di Windows file yang sedang dipegang program lain (antivirus sebentar, Premiere lama) menolak diganti"""
    for n in range(20):
        try: return os.replace(a,b)
        except PermissionError:
            if not WIN: raise
            time.sleep(.3)
    raise Masalah('File "%s" sedang dipakai program lain. Tutup project Premiere yang memakainya, lalu klik Coba lagi.'%os.path.basename(b))
def ke_url(p,win=WIN):
    """path -> pathurl Premiere. Windows: D:\\a b\\c.mp4 -> file://localhost/D%3a/a%20b/c.mp4"""
    if not win: return 'file://localhost'+urllib.parse.quote(p)
    p=p.replace('\\','/')
    if not re.match(r'[A-Za-z]:/',p): raise Masalah('Folder jaringannya belum punya huruf drive. Klik kanan foldernya di File Explorer > Map network drive, lalu pilih lagi lewat huruf itu.')
    return 'file://localhost/'+p[0]+'%3a'+urllib.parse.quote(p[2:])
def dari_url(u,win=WIN): p=urllib.parse.unquote(u[16:]); return p[1:] if win else p
def info(p):
    """durasi, video (w,h,fps num/den), audio (kanal, sr) dari 'ffmpeg -i' (tanpa ffprobe)"""
    e=subprocess.run([FF,'-nostdin','-hide_banner','-i',p],capture_output=True).stderr.decode('utf8','replace')
    r=dict(path=p,dur=0,v=None,a=[],rot=0)
    m=re.search(r'Duration: (\d+):(\d+):([\d.]+)',e)
    if m: r['dur']=int(m[1])*3600+int(m[2])*60+float(m[3])
    for l in e.splitlines():
        if re.search(r'Stream #.*Video:',l) and 'attached pic' not in l and not r['v']:
            s=re.search(r'\b(\d{3,5})x(\d{3,5})\b',l); f=re.search(r'([\d.]+) fps',l) or re.search(r'([\d.]+) tbr',l)
            if s and f:
                fps=float(f[1]); R=round(fps); ntsc=abs(fps-R*1000/1001)<.006
                r['v']=dict(w=int(s[1]),h=int(s[2]),tb=R,ntsc=ntsc)
        if re.search(r'Stream #.*Audio:',l):
            sr=re.search(r'(\d+) Hz',l); c=re.search(r'Hz, ([^,]+)',l); c=c[1].strip() if c else 'mono'
            n={'mono':1,'stereo':2,'quad':4,'5.1':6}.get(c.split('(')[0]) or (int(re.match(r'(\d+)',c)[1]) if re.match(r'(\d+) ch',c) else 2)
            r['a'].append(dict(sr=int(sr[1]) if sr else 48000,ch=n))
    return r
def fps(v): return v['tb']*(1000/1001 if v['ntsc'] else 1)
def pcm(p,sr,ss=None,t=None,af=None,amap='0:a:0'):
    import numpy as np
    c=[FF,'-nostdin','-v','error']+(['-ss','%.3f'%ss] if ss else [])+(['-t','%.3f'%t] if t else [])+['-i',p,'-map',amap]+(['-af',af] if af else [])+['-ac','1','-ar',str(sr),'-f','f32le','-']
    return np.frombuffer(subprocess.run(c,capture_output=True).stdout,'<f4')
