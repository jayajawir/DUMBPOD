"""Bagian kedua pemasang Windows, dipanggil PASANG.bat sesudah Python siap. Aman diulang: yang sudah ada dilewati."""
import hashlib,os,shutil,subprocess,sys,time
SINI=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ID='com.masjaya.dumbpod'
W='https://huggingface.co/deepdml/faster-whisper-large-v3-turbo-ct2/resolve/4df90f75321148c3a29a9e2351b7ddf8f5b115a8/'
A='https://huggingface.co/MIT/ast-finetuned-audioset-10-10-0.4593/resolve/f826b80d28226b62986cc218e5cec390b1096902/'
MODEL=[('whisper/config.json',W+'config.json',''),('whisper/preprocessor_config.json',W+'preprocessor_config.json',''),('whisper/tokenizer.json',W+'tokenizer.json',''),('whisper/vocabulary.json',W+'vocabulary.json',''),
 ('whisper/model.bin',W+'model.bin','e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da'),
 ('ast/config.json',A+'config.json',''),('ast/preprocessor_config.json',A+'preprocessor_config.json',''),('ast/model.safetensors',A+'model.safetensors','ae0c1e2ad4e1381d851fa9bf298ba13ebc9c5a914cdee2dbe427a6583869924d')]
NVIDIA=['nvidia-cublas-cu12==12.9.2.10','nvidia-cudnn-cu12==9.29.0.40']
class Gagal(Exception): pass
def lapor(a,r,t):
    if os.environ.get('DUMBPOD_JENDELA'): print('@@lapor',a,r,t,flush=True)      # dibaca jendela pemasang
def curl(url,ke,lanjut=True):
    if subprocess.run(['curl','-L','--fail','--retry','3',*(['-C','-'] if lanjut else []),'--progress-bar','-o',ke,url]).returncode: raise Gagal('unduhannya terputus. Cek internet, lalu buka PASANG.bat lagi. Yang sudah terunduh tidak diulang.')
def sha(p):
    h=hashlib.sha256()
    with open(p,'rb') as f:
        for b in iter(lambda:f.read(1<<22),b''): h.update(b)
    return h.hexdigest()
def ambil(url,ke,cek):
    if os.path.exists(ke) and os.path.getsize(ke): return
    os.makedirs(os.path.dirname(ke),exist_ok=True); t=ke+'.unduh'
    if not (cek and os.path.exists(t) and sha(t)==cek): curl(url,t,bool(cek))
    if cek and sha(t)!=cek: os.remove(t); raise Gagal('unduhannya rusak. Buka PASANG.bat sekali lagi.')
    os.replace(t,ke)
def nvidia(DATA):
    """kartu NVIDIA >= 4 GB: transkrip jauh lebih cepat. Gagal di sini tidak apa-apa, tetap jalan di CPU."""
    try: gb=max(int(x) for x in subprocess.run(['nvidia-smi','--query-gpu=memory.total','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=20).stdout.split())/1024
    except Exception: print('  Kartu NVIDIA tidak ada, AI jalan di prosesor (lebih lama, hasil sama)'); return
    if gb<3.9: print('  Kartu NVIDIA terlalu kecil, AI jalan di prosesor'); return
    if os.path.isdir(os.path.join(sys.prefix,'Lib','site-packages','nvidia','cudnn')): return
    lapor(25,10,'Mengunduh pemercepat NVIDIA'); print('  Ada kartu NVIDIA. Mengunduh pemercepat, sekitar 1,3 GB')
    if subprocess.run([os.path.join(DATA,'bin','uv.exe'),'pip','install','--python',sys.executable,*NVIDIA]).returncode: print('  Pemercepat gagal diunduh, dilewati. AI tetap jalan di prosesor.')
def vcredist(DATA):
    d=os.path.join(os.environ.get('SystemRoot',r'C:\Windows'),'System32')
    if all(os.path.exists(os.path.join(d,x)) for x in ('msvcp140.dll','vcruntime140_1.dll')): return
    print('  Memasang komponen Microsoft. Kalau Windows bertanya, klik Yes'); p=os.path.join(DATA,'vc_redist.x64.exe')
    curl('https://aka.ms/vs/17/release/vc_redist.x64.exe',p,False); subprocess.run([p,'/install','/passive','/norestart']); os.remove(p)
def panel(APP):
    import winreg
    ke=os.path.join(APP,'Adobe','CEP','extensions',ID)
    for n in range(3):
        try:
            if os.path.exists(ke): shutil.rmtree(ke)
            shutil.copytree(os.path.join(SINI,'extension'),ke); shutil.copytree(os.path.join(SINI,'mesin'),os.path.join(ke,'mesin'),ignore=shutil.ignore_patterns('__pycache__')); break
        except PermissionError:
            if n==2: raise Gagal('panel lama masih dipakai. Tutup Premiere, lalu buka PASANG.bat lagi.')
            time.sleep(1)
    for v in (11,12,13):                                # izinkan panel buatan sendiri (tanpa tanda tangan Adobe)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER,rf'Software\Adobe\CSXS.{v}') as k: winreg.SetValueEx(k,'PlayerDebugMode',0,winreg.REG_SZ,'1')
def utama():
    DATA=os.path.join(os.environ['LOCALAPPDATA'],'DUMBPOD'); os.makedirs(DATA,exist_ok=True); M=os.path.join(DATA,'model')
    kurang=any(not os.path.exists(os.path.join(M,f)) for f,_,_ in MODEL)
    if kurang and shutil.disk_usage(DATA).free<8e9: raise Gagal('ruang kosong di drive C kurang. Sediakan minimal 8 GB.')
    print('\n 3/4 AI lokal, sekitar 2 GB, sekali saja'); lapor(25,5,'Memeriksa laptop'); vcredist(DATA); nvidia(DATA)
    for f,u,s in MODEL:
        if f.endswith('model.bin'): lapor(36,44,'Mengunduh telinga (transkrip), 1,6 GB')
        if f.endswith('.safetensors'): lapor(80,10,'Mengunduh pendeteksi ketawa, 350 MB')
        ambil(u,os.path.join(M,*f.split('/')),s)
    shutil.copy(os.path.join(SINI,'bekal','model','face_landmarker.task'),M); shutil.rmtree(os.path.join(DATA,'uv-cache'),ignore_errors=True)
    lapor(90,2,'Memasang panel di Premiere'); print('\n 4/4 Memasang panel di Premiere'); panel(os.environ['APPDATA'])
    lapor(92,8,'Mengetes semua AI'); print('\n Mengetes AI lokal, tunggu sebentar:',flush=True)
    if subprocess.run([sys.executable,'-W','ignore',os.path.join(SINI,'mesin','cek.py')]).returncode: raise Gagal('ada AI lokal yang tidak jalan, lihat tanda [GAGAL].')
    print('\n SELESAI. Tutup lalu buka lagi Premiere, kemudian Window > Extensions > DUMBPOD.\n')
if __name__=='__main__':
    try: utama()
    except Gagal as e: print('\n BELUM BERHASIL:',e); sys.exit(1)
    except Exception as e: import traceback; traceback.print_exc(); print('\n BELUM BERHASIL:',e); sys.exit(1)
