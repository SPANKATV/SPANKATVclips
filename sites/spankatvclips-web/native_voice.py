"""Short rolling microphone audio, local ASR. Never records live video."""
from pathlib import Path
import queue,threading,time,tempfile,wave,os
def timer_action(text):
    import unicodedata,re
    n=unicodedata.normalize('NFD',text.lower());n=''.join(c for c in n if not unicodedata.combining(c));n=re.sub(r'[^a-z ]',' ',n);n=' '.join(n.split())
    return {'timer':'start','taimer':'start','start timer':'start','pause timer':'pause','stop timer':'pause','reset timer':'reset','delete':'delete','delete a':'delete','contador':'start','cronometro':'start','iniciar contador':'start','inicia contador':'start','iniciar cronometro':'start','comecar contador':'start','parar contador':'pause','pausar contador':'pause','continuar contador':'start','zerar contador':'reset','apagar contador':'delete','excluir contador':'delete','iniciar timer':'start','inicia timer':'start','pausa':'pause','pause':'pause','parar timer':'pause','pausar timer':'pause','play':'start','continuar timer':'start','deleta':'delete','zerar timer':'reset','zera timer':'reset','esconder timer':'hide'}.get(n)
class VoiceListener:
    def __init__(self,engine,on_timer=None):self.engine=engine;self.on_timer=on_timer;self.events=[];self.lock=threading.Lock();self.status='Iniciando microfone…';self.sequence=0;self.last={};self.fast_timer=False;self.fast_status='';self.stop=threading.Event()
    def start(self):threading.Thread(target=self.run,daemon=True).start()
    def push(self,text,stamp,fast=False):
        text=text.strip()
        if not text:return
        import unicodedata,re
        n=unicodedata.normalize('NFD',text.lower());n=''.join(c for c in n if not unicodedata.combining(c));n=re.sub(r'[^a-z0-9 ]',' ',n).strip()
        if not ('chat' in n or timer_action(text)):return
        now=time.time();action=timer_action(text)
        if now-self.last.get(n,0)<(.7 if action else 8):return
        self.last[n]=now
        handled=False
        if action and self.on_timer:
            try:self.on_timer(action);handled=True
            except Exception as exc:self.status='Erro ao abrir Timer: '+str(exc)[:140]
        with self.lock:
            self.sequence+=1;self.events.append({'id':self.sequence,'text':text,'timestamp':stamp*1000,'timerHandled':handled,'detectedAt':now*1000});self.events=self.events[-100:]
    def snapshot(self,after):
        with self.lock:return {'status':self.status,'fastTimer':self.fast_status,'events':[e for e in self.events if e['id']>after]}
    def run(self):
        import sounddevice as sd,numpy as np
        chunks=queue.Queue(maxsize=100);fast_chunks=queue.Queue(maxsize=30);rate=16000
        def fast_worker():
            try:
                import vosk,json
                vosk.SetLogLevel(-1)
                model_path=Path(__file__).resolve().parents[2]/'studio/processor/data/models/vosk-model-small-pt-0.3'
                model=vosk.Model(str(model_path))
                grammar=['timer','taimer','contador','cronômetro','iniciar contador','iniciar cronômetro','começar contador','pausa','pause','play','deleta','parar contador','pausar contador','continuar contador','zerar contador','apagar contador','excluir contador','parar timer','zerar timer','continuar timer','[unk]']
                recognizer=vosk.KaldiRecognizer(model,rate,json.dumps(grammar,ensure_ascii=False))
                english=vosk.Model(str(model_path.parent/'vosk-model-small-en-us-0.15'))
                en_recognizer=vosk.KaldiRecognizer(english,rate,json.dumps(['timer','start timer','pause','play','delete','stop timer','reset timer','[unk]']))
                self.fast_timer=True;self.fast_status='Reconhecimento rápido PT/EN ativo'
                states=[{'rec':recognizer,'previous':'','stable':0,'fired':False},{'rec':en_recognizer,'previous':'','stable':0,'fired':False}]
                while not self.stop.is_set():
                    try:data,stamp=fast_chunks.get(timeout=1)
                    except queue.Empty:continue
                    for state in states:
                        recognizer=state['rec']
                        if recognizer.AcceptWaveform(data):
                            text=json.loads(recognizer.Result()).get('text','')
                            if not state['fired'] and timer_action(text):self.push(text,stamp,fast=True)
                            state.update(previous='',stable=0,fired=False)
                        else:
                            text=json.loads(recognizer.PartialResult()).get('partial','')
                            state['stable']=state['stable']+1 if text==state['previous'] else 0;state['previous']=text
                            if not state['fired'] and state['stable']>=2 and timer_action(text)=='start':self.push(text,stamp,fast=True);state['fired']=True
            except Exception as exc:self.fast_timer=False;self.fast_status='Reconhecimento rápido indisponível; usando transcrição: '+str(exc)[:80]
        threading.Thread(target=fast_worker,daemon=True).start()
        def callback(data,frames,timing,status):
            stamp=time.time()-frames/rate
            try:chunks.put_nowait((data.copy(),stamp))
            except queue.Full:pass
            try:fast_chunks.put_nowait((data.tobytes(),stamp))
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
