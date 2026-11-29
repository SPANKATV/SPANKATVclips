"""Short rolling microphone audio, local ASR. Never records live video."""
from pathlib import Path
import queue,threading,time,tempfile,wave,os
class VoiceListener:
    def __init__(self,engine):self.engine=engine;self.events=[];self.lock=threading.Lock();self.status='Iniciando microfone…';self.sequence=0;self.last={};self.stop=threading.Event()
    def start(self):threading.Thread(target=self.run,daemon=True).start()
    def push(self,text,stamp):
        text=text.strip()
        if not text:return
        import unicodedata,re
        n=unicodedata.normalize('NFD',text.lower());n=''.join(c for c in n if not unicodedata.combining(c));n=re.sub(r'[^a-z0-9 ]',' ',n).strip()
        if not ('chat' in n or n in ('timer','taimer','pausa','pause','play','deleta','parar timer','zerar timer','continuar timer','esconder timer')):return
        now=time.time()
        if now-self.last.get(n,0)<8:return
        self.last[n]=now
        with self.lock:
            self.sequence+=1;self.events.append({'id':self.sequence,'text':text,'timestamp':stamp*1000});self.events=self.events[-100:]
    def snapshot(self,after):
        with self.lock:return {'status':self.status,'events':[e for e in self.events if e['id']>after]}
    def run(self):
        import sounddevice as sd,numpy as np
        chunks=queue.Queue(maxsize=100);rate=16000
        def callback(data,frames,timing,status):
            try:chunks.put_nowait((data.copy(),time.time()-frames/rate))
            except queue.Full:pass
        try:
            self.status='Carregando reconhecimento local…'
            # Load once; only one local ASR model is used for voice and editing.
            with sd.InputStream(samplerate=rate,channels=1,dtype='int16',blocksize=rate//5,callback=callback):
                pending=[];begin=None;silent=0
                while not self.stop.is_set():
                    try:part,stamp=chunks.get(timeout=1)
                    except queue.Empty:continue
                    if begin is None:begin=stamp
                    pending.append(part)
                    silent=silent+1 if np.abs(part.astype('float32')).mean()<90 else 0
                    if len(pending)<6 or (silent<3 and len(pending)<60):continue
                    samples=np.concatenate(pending);pending=pending[-2:]
                    if np.abs(samples.astype('float32')).mean()<90:begin=stamp-.2;self.status='Ouvindo pelo microfone padrão';continue
                    path=None
                    try:
                        fd,path=tempfile.mkstemp(prefix='spanka-voz-',suffix='.wav');os.close(fd)
                        with wave.open(path,'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(rate);wav.writeframes(samples.tobytes())
                        words=self.engine.transcribe(Path(path))
                        command_index=next((i for i,w in enumerate(words) if 'chat' in w['text'].lower()),None)
                        if command_index is not None:
                            if command_index and 'clip' in words[command_index-1]['text'].lower():command_index-=1
                            words=words[command_index:]
                        self.push(' '.join(w['text'] for w in words),begin+(words[0]['start'] if words else 0))
                        self.status='Ouvindo pelo microfone padrão'
                    finally:
                        if path:Path(path).unlink(missing_ok=True)
                    begin=stamp-.2
        except Exception as exc:self.status='Microfone/voz indisponível: '+str(exc)[:200]
