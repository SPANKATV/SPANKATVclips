"""Short rolling microphone audio, local ASR. Never records live video."""
from pathlib import Path
import queue,threading,time,tempfile,wave,os
from timer_commands import timer_action,grammar as timer_grammar
def boost_speech(samples):
    import numpy as np
    audio=samples.astype('float32')
    peak=float(np.max(np.abs(audio))) if audio.size else 0.
    gain=min(2.0,24000.0/max(peak,1.0)) if peak>40 else 1.0
    return np.clip(audio*gain,-32768,32767).astype('int16')

class VoiceListener:
    def __init__(self,engine,on_timer=None):self.engine=engine;self.on_timer=on_timer;self.events=[];self.lock=threading.Lock();self.status='Iniciando microfone…';self.sequence=0;self.last={};self.fast_timer=False;self.fast_status='';self.input_name='';self.await_duration_until=0.;self.stop=threading.Event()
    def start(self):threading.Thread(target=self.run,daemon=True).start()
    def push(self,text,stamp,fast=False):
        text=text.strip()
        if not text:return
        import unicodedata,re
        n=unicodedata.normalize('NFD',text.lower());n=''.join(c for c in n if not unicodedata.combining(c));n=re.sub(r'[^a-z0-9 ]',' ',n).strip()
        wake=bool('chat' in n or re.search(r'\b(?:gpt|g p t|g pt|chepete|gepete|jepete|ge pe te|rept|ipt)\b',n))
        if wake:self.await_duration_until=time.time()+15
        if not (wake or timer_action(text) or (time.time()<self.await_duration_until and re.search(r'\b(?:segundos?|minutos?|minutus?|segunds?|segun|segundu)\b',n))):return
        now=time.time();action=timer_action(text)
        if now-self.last.get(n,0)<(.7 if action else 8):return
        self.last[n]=now
        handled=False
        if not action and re.search(r'\b(?:clip[a-z]*\s+chat\s*gpt|chat\s*gpt\s+clip[a-z]*|chat\s*gpt\s+gameplay)\b',n) and self.on_timer:
            try:self.on_timer('pause')
            except Exception:pass
        if action and self.on_timer:
            try:self.on_timer(action);handled=True
            except Exception as exc:self.status='Erro ao abrir Timer: '+str(exc)[:140]
        with self.lock:
            self.sequence+=1;self.events.append({'id':self.sequence,'text':text,'timestamp':stamp*1000,'timerHandled':handled,'detectedAt':now*1000});self.events=self.events[-100:]
    def snapshot(self,after):
        with self.lock:return {'status':self.status,'fastTimer':self.fast_status,'microphone':self.input_name,'events':[e for e in self.events if e['id']>after]}
    def run(self):
        import sounddevice as sd,numpy as np
        devices=sd.query_devices();apis=sd.query_hostapis()
        candidates=[(i,d) for i,d in enumerate(devices) if d['max_input_channels']>0 and 'microfone' in d['name'].lower() and 'usb audio device' in d['name'].lower() and not any(x in d['name'].lower() for x in ('stereo','mixagem','cable','virtual'))]
        candidates.sort(key=lambda pair:0 if apis[pair[1]['hostapi']]['name']=='MME' else 1)
        device=None
        for index,info in candidates:
            try:sd.check_input_settings(device=index,channels=1,dtype='int16',samplerate=16000);device=index;self.input_name=info['name'];break
            except Exception:continue
        if device is None:self.status='Microfone USB não encontrado. Nenhuma entrada de áudio do sistema foi usada.';return
        chunks=queue.Queue(maxsize=100);fast_chunks=queue.Queue(maxsize=30);rate=16000
        def fast_worker():
            try:
                import vosk,json
                vosk.SetLogLevel(-1)
                model_path=Path(__file__).resolve().parents[2]/'studio/processor/data/models/vosk-model-small-pt-0.3'
                model=vosk.Model(str(model_path))
                grammar=[phrase for phrase in timer_grammar() if phrase=='[unk]' or all(model.vosk_model_find_word(word)>=0 for word in phrase.split())]
                recognizer=vosk.KaldiRecognizer(model,rate,json.dumps(grammar,ensure_ascii=False))
                english=vosk.Model(str(model_path.parent/'vosk-model-small-en-us-0.15'))
                english_starts=('start ','resume ','continue ','play ','pause ','stop ','hold ','freeze ','delete ','remove ','clear ','cancel ','close ','hide ','dismiss ','reset ','restart ')
                english_grammar=[phrase for phrase in timer_grammar() if (phrase in ('timer','time','rec','play','pause','stop','delete','reset','[unk]') or phrase.startswith(english_starts)) and (phrase=='[unk]' or all(english.vosk_model_find_word(word)>=0 for word in phrase.split()))]
                en_recognizer=vosk.KaldiRecognizer(english,rate,json.dumps(english_grammar))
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
                            # Wait for a complete utterance; partial words must never activate the timer.
            except Exception as exc:self.fast_timer=False;self.fast_status='Reconhecimento rápido indisponível; usando transcrição: '+str(exc)[:80]
        threading.Thread(target=fast_worker,daemon=True).start()
        def callback(data,frames,timing,status):
            stamp=time.time()-frames/rate
            try:chunks.put_nowait((data.copy(),stamp))
            except queue.Full:pass
            try:fast_chunks.put_nowait((boost_speech(data).tobytes(),stamp))
            except queue.Full:pass
        try:
            self.status='Carregando reconhecimento local…'
            # Load once; only one local ASR model is used for voice and editing.
            with sd.InputStream(device=device,samplerate=rate,channels=1,dtype='int16',blocksize=rate//5,callback=callback):
                pending=[];begin=None;silent=0
                while not self.stop.is_set():
                    try:part,stamp=chunks.get(timeout=1)
                    except queue.Empty:continue
                    if begin is None:begin=stamp
                    pending.append(part)
                    silent=silent+1 if np.abs(part.astype('float32')).mean()<10 else 0
                    if len(pending)<6 or (silent<3 and len(pending)<35):continue
                    samples=np.concatenate(pending);pending=pending[-2:]
                    if np.abs(samples.astype('float32')).mean()<10:begin=stamp-.2;self.status='Ouvindo (limiar baixo): '+self.input_name;continue
                    path=None
                    try:
                        fd,path=tempfile.mkstemp(prefix='spanka-voz-',suffix='.wav');os.close(fd)
                        # High sensitivity only for local ASR, never changes OBS.
                        speech=boost_speech(samples)
                        with wave.open(path,'wb') as wav:wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(rate);wav.writeframes(speech.tobytes())
                        self.status='Transcrevendo sua fala…'
                        if self.on_timer:
                            try:self.on_timer('transcribing')
                            except Exception:pass
                        words=self.engine.transcribe(Path(path))
                        command_index=next((i for i,w in enumerate(words) if 'chat' in w['text'].lower()),None)
                        if command_index is not None:
                            if command_index and 'clip' in words[command_index-1]['text'].lower():command_index-=1
                            words=words[command_index:]
                        self.push(' '.join(w['text'] for w in words),begin+(words[0]['start'] if words else 0))
                        self.status='Ouvindo (limiar baixo): '+self.input_name
                    finally:
                        if self.on_timer:
                            try:self.on_timer('transcribed')
                            except Exception:pass
                        if path:Path(path).unlink(missing_ok=True)
                    begin=stamp-.2
        except Exception as exc:self.status='Microfone/voz indisponível: '+str(exc)[:200]
