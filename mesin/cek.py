"""Tes cepat sesudah pemasangan: semua AI lokal benar-benar bisa jalan, tanpa internet."""
import os,sys; os.environ['HF_HUB_OFFLINE']='1'; os.environ['TRANSFORMERS_OFFLINE']='1'; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import subprocess,numpy as np
from alat import *
YA,TIDAK=('[OK]','[GAGAL]') if WIN else ('✓','✕')
def ok(n,f):
    try: f(); print('  '+YA,n,flush=True); return True
    except Exception as e: print('  '+TIDAK,n,'->',str(e)[:300],flush=True); return False
def ff(): assert b'ffmpeg version' in subprocess.run([FF,'-version'],capture_output=True).stdout
def wajah(): import kenali; kenali.wajah(np.zeros((540,960,3),np.uint8))
def teks(): import dengar; dengar.pendengar()(np.random.default_rng(0).normal(0,.01,48000).astype(np.float32))
def ketawa():
    from transformers import ASTFeatureExtractor,ASTForAudioClassification
    fe=ASTFeatureExtractor.from_pretrained(MODEL+'/ast'); m=ASTForAudioClassification.from_pretrained(MODEL+'/ast'); m(fe(np.zeros(16000,np.float32),sampling_rate=16000,return_tensors='pt')['input_values'])
R=[ok('Pembaca video',ff),ok('Pengenal wajah',wajah),ok('Transkrip',teks),ok('Pendeteksi ketawa',ketawa)]
sys.exit(0 if all(R) else 1)
