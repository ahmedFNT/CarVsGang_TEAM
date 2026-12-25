# Generates assets/voice/*.mp3 from src/lines.js with Kokoro (Apache-2.0 model, stock synthetic voices).
import re,sys,os,subprocess,numpy as np,soundfile as sf
from kokoro_onnx import Kokoro
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));M=sys.argv[1]
V={'Nader':('am_michael',1.08,1),'Karim':('am_fenrir',1.0,.96),'Idris':('am_onyx',.98,.97),'Chad':('am_puck',1.1,1.03),'Zaki':('bm_lewis',1.12,.93),'Gang':('am_echo',1.15,.97),'Gang2':('am_liam',1.15,1),'Civ1':('am_eric',1.1,1),'Civ2':('am_adam',1.15,1.05),'Civ3':('bm_daniel',1.05,1)}
k=Kokoro(M+'/kokoro-v1.0.int8.onnx',M+'/voices-v1.0.bin');o=R+'/assets/voice';os.makedirs(o,exist_ok=True)
for i,w,t in re.findall(r"(\w+): \['(\w+)', '([^']+)'\]",open(R+'/src/lines.js').read()):
    p=f'{o}/{i}.mp3'
    if os.path.exists(p):continue
    v,s,pt=V[w];a,sr=k.create(t,voice=v,speed=s/pt,lang='en-gb' if v[0]=='b' else 'en-us')
    a=np.trim_zeros(np.where(abs(a)<.002,0,a));sf.write('/tmp/v.wav',a/max(abs(a).max(),.01)*.9,sr)
    drive='volume=2.2,alimiter=limit=0.9,' if w=='Zaki' else ''
    subprocess.run(['ffmpeg','-y','-loglevel','error','-i','/tmp/v.wav','-af',f'asetrate={int(sr*pt)},aresample=24000,{drive}highpass=f=70,loudnorm=I=-17:TP=-1.5','-ac','1','-ar','24000','-b:a','56k',p],check=True)
