"""Local microphone listener restricted to the stopwatch. Never creates clips."""
import json,queue,threading,time,tempfile,os,wave
from pathlib import Path
from timer_commands import normalize

KEYS={'timer':'start','timers':'start','taimer':'start','pausa':'pause','pause':'pause','reseta':'delete','reset':'delete','resetar':'delete','reseta o timer':'delete','reset timer':'delete','reset the timer':'delete'}
RESET_WORDS={'reset','reseta','resetar','resset','resseta','rezet','rezeta','resete','ressete','rezete','reseti','resseti','rezeti'}
for word in RESET_WORDS:
    for suffix in ('',' timer',' o timer',' taimer'):KEYS[word+suffix]='delete'
for phrase in ('re set','re zet','re seta','re zeta'):KEYS[phrase]='delete'
def action_for(text):
    phrase=normalize(text)
    if phrase in KEYS:return KEYS[phrase]
    words=phrase.split()
    # Repeated reset requests are still one command, not arbitrary conversation.
    if words and len(words)<=8 and all(w in RESET_WORDS|{'timer','taimer','o','the'} for w in words) and any(w in RESET_WORDS for w in words):return 'delete'
    return None

def needs_fallback(text):
    # Only known short ASR confusions; ordinary conversation must not run Whisper.
    return normalize(text) in {'receita','receita o timer','resseta','resete','reset','reseta','resetar','re set','re seta','reze ta','r seta','seta','pausa','pause','taimer','timer'}

def should_retry_short(texts, command_already_handled=False):
    if command_already_handled:return False
    words=[text for text in texts if normalize(text)]
    return not words or any(needs_fallback(text) for text in words)

class TimerVoice:
    def __init__(self,on_timer,transcribe=None):
        self.transcribe=transcribe;self.last_heard='';self.last_confidence=0.;self.fallback_status=''
        self.on_timer=on_timer;self.stop=threading.Event();self.sequence=0;self.events=[]
        self.status='Preparando microfone do timer…';self.input_name='';self.level=0.;self.peak=0.;self.last=0.;self.last_action=None;self.lock=threading.Lock()
    def start(self):threading.Thread(target=self.run,daemon=True).start()
    def snapshot(self,after):
        with self.lock:return {'status':self.status,'microphone':self.input_name,'level':self.level,'peak':self.peak,'lastHeard':self.last_heard,'lastConfidence':self.last_confidence,'fallback':self.fallback_status,'events':[e for e in self.events if e['id']>after]}
    def accept(self,text,confidence=1.):
        self.last_heard=text;self.last_confidence=confidence
        action=action_for(text);now=time.monotonic()
        if not action or confidence<.72 or (action==self.last_action and now-self.last<1):return False
        self.on_timer(action);self.last=now;self.last_action=action
        with self.lock:
            self.sequence+=1;self.events.append({'id':self.sequence,'text':text,'timerHandled':True,'detectedAt':time.time()*1000});self.events=self.events[-50:]
        return True
    def run(self):
        try:
            import sounddevice as sd,numpy as np,vosk
            vosk.SetLogLevel(-1)
            devices=sd.query_devices();apis=sd.query_hostapis()
            candidates=[(i,d) for i,d in enumerate(devices) if d['max_input_channels']>0 and 'microfone' in d['name'].lower() and 'usb audio device' in d['name'].lower() and not any(w in d['name'].lower() for w in ('mixagem','stereo','virtual','cable'))]
            candidates.sort(key=lambda pair:0 if apis[pair[1]['hostapi']]['name']=='MME' else 1)
            device=None
            for i,d in candidates:
                try:sd.check_input_settings(device=i,channels=1,dtype='int16',samplerate=16000);device=i;self.input_name=d['name'];break
                except Exception:continue
            if device is None:raise ValueError('Microfone USB não encontrado; não foi usado áudio do sistema.')
            models=Path(__file__).resolve().parents[2]/'studio/processor/data/models'
            # Unrestricted decoding avoids forcing ordinary conversation into a command.
            recognizers=[]
            for name in ('vosk-model-small-pt-0.3','vosk-model-small-en-us-0.15'):
                model=vosk.Model(str(models/name));rec=vosk.KaldiRecognizer(model,16000);rec.SetWords(True);recognizers.append(rec)
            # A separate reset recognizer supplies the English word absent in PT.
            reset_rec=vosk.KaldiRecognizer(model,16000,json.dumps(['reset','reset timer','reset the timer','[unk]']));reset_rec.SetWords(True)
            recognizers.append(reset_rec)
            chunks=queue.Queue(maxsize=40)
            retries=queue.Queue(maxsize=1)
            def fallback():
                while not self.stop.is_set():
                    try:audio,sequence=retries.get(timeout=.5)
                    except queue.Empty:continue
                    path=None
                    try:
                        self.fallback_status='Conferindo comando curto…'
                        fd,path=tempfile.mkstemp(prefix='spanka-timer-',suffix='.wav');os.close(fd)
                        with wave.open(path,'wb') as wav:
                            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(16000);wav.writeframes(audio)
                        words=self.transcribe(Path(path));text=' '.join(w['text'] for w in words)
                        # Ignore delayed results if a newer timer command already ran.
                        if self.sequence==sequence:self.accept(text)
                        self.fallback_status='Pronto'
                    except Exception:self.fallback_status='Falha na conferência local'
                    finally:
                        if path:Path(path).unlink(missing_ok=True)
            if self.transcribe:threading.Thread(target=fallback,daemon=True).start()
            def callback(data,frames,timing,status):
                audio=data.astype('float32');peak=float(np.max(np.abs(audio)));self.level=round(float(np.sqrt(np.mean(audio*audio))),1);self.peak=peak
                # Amplify only ASR input. Never changes the Windows or OBS volume.
                gain=min(8.,22000/max(peak,1)) if peak>=20 else 1.
                try:chunks.put_nowait((np.clip(audio*gain,-32768,32767).astype('int16').tobytes(),self.level))
                except queue.Full:pass
            with sd.InputStream(device=device,channels=1,samplerate=16000,dtype='int16',blocksize=1600,callback=callback):
                self.status='Ouvindo timer · pausa · reseta'
                utterance=[];noise=250.;speech=[];silence=0;last_retry=0.;preroll=[];speech_sequence=0
                while not self.stop.is_set():
                    try:data,level=chunks.get(timeout=.5)
                    except queue.Empty:continue
                    # Independently segment short speech: Vosk may return empty for
                    # Portuguese "reseta" because the word is missing in its dictionary.
                    noise=min(noise*1.002+1,level) if level>0 else noise
                    loud=level>max(70,noise*1.7)
                    if loud:
                        if not speech:speech=list(preroll);speech_sequence=self.sequence
                        speech.append(data);silence=0
                    elif speech:
                        speech.append(data);silence+=1
                    preroll=(preroll+[data])[-2:]
                    if speech and silence>=4:
                        length=len(speech)-silence
                        partials=[json.loads(rec.PartialResult()).get('partial','') for rec in recognizers[:2]]
                        if 2<=length<=26 and self.transcribe and time.monotonic()-last_retry>=3 and should_retry_short(partials,self.sequence!=speech_sequence):
                            try:retries.put_nowait((b''.join(speech),self.sequence));last_retry=time.monotonic()
                            except queue.Full:pass
                        speech=[];silence=0
                    if len(speech)>40:speech=speech[-40:]
                    utterance.append(data);utterance=utterance[-50:]
                    for index,rec in enumerate(recognizers):
                        if rec.AcceptWaveform(data):
                            doc=json.loads(rec.Result());words=doc.get('result',[])
                            text=doc.get('text','');confidence=min((w.get('conf',0) for w in words),default=0)
                            accepted=self.accept(text,confidence) if index<2 or (action_for(text)=='delete' and confidence>=.85) else False
                            if index==0:
                                if not accepted and self.transcribe and needs_fallback(text):
                                    try:retries.put_nowait((b''.join(utterance),self.sequence))
                                    except queue.Full:pass
                                utterance=[]
        except Exception as exc:self.status='Timer por voz indisponível: '+str(exc)[:180]
