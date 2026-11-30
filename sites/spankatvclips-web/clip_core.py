from publication_text import description_with_promotion
"""Rolling Twitch recording, local voice markers and the Creator private uploader."""
from pathlib import Path
import csv, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, threading, time, uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1] if HERE.parent.name=="sites" else HERE.parent
CREATOR=WORKSPACE/'studio/creator'
PROCESSOR=WORKSPACE/'studio/processor'
sys.path[:0]=[str(CREATOR),str(PROCESSOR),str(WORKSPACE/'spankatvclips')]
from voice_commands import commands

def interval(cue,seconds,available_start,available_end):
    end=cue-1.5
    start=end-seconds
    if start<available_start-.1 or end>available_end or seconds<10:
        raise ValueError('Ainda não há gravação suficiente para esse comando. Nenhum trecho incompleto será enviado.')
    return start,end

def rows(path):
    if not path.exists():return []
    result=[]
    with path.open(newline='',encoding='utf-8') as f:
        for row in csv.reader(f):
            try:
                name,a,b=row
                p=path.parent/Path(name).name
                if p.exists() and float(b)>float(a):result.append((p,float(a),float(b)))
            except (ValueError,TypeError):continue
    return result

def concat_list(path,parts):
    # All names are application-generated, with no external path interpolation.
    path.write_text(''.join("file '"+p.resolve().as_posix().replace("'","'\\''")+"'\n" for p in parts),encoding='utf-8')

class Journal:
    def __init__(self,path,recover=True):
        self.path=path
        with self.connect() as c:
            c.execute('CREATE TABLE IF NOT EXISTS clips(id TEXT PRIMARY KEY, session TEXT, cue REAL, state TEXT, doc TEXT)')
            # Interrupted uploads are ambiguous: never automatically resend them.
            if recover:c.execute("UPDATE clips SET state='conferir_envio' WHERE state='sending'")
            if recover:c.execute("UPDATE clips SET state='interrompido' WHERE state IN ('queued','rendering')")
    @contextmanager
    def connect(self):
        connection=sqlite3.connect(self.path,timeout=30)
        try:
            with connection:yield connection
        finally:connection.close()
    def reserve(self,session,cue,doc):
        with self.connect() as c:
            if c.execute('SELECT 1 FROM clips WHERE session=? AND ABS(cue-?)<8',(session,cue)).fetchone():return None
            ident=uuid.uuid4().hex[:16]
            c.execute('INSERT INTO clips VALUES(?,?,?,?,?)',(ident,session,cue,'queued',json.dumps(doc)))
            return ident
    def update(self,ident,state,**values):
        with self.connect() as c:
            doc=json.loads(c.execute('SELECT doc FROM clips WHERE id=?',(ident,)).fetchone()[0]);doc.update(values)
            c.execute('UPDATE clips SET state=?,doc=? WHERE id=?',(state,json.dumps(doc),ident))
    def list(self):
        with self.connect() as c:return [{'id':r[0],'state':r[1],**json.loads(r[2])} for r in c.execute('SELECT id,state,doc FROM clips ORDER BY rowid DESC')]

class Engine:
    def __init__(self,notify=lambda x:None,home=None,recover=False):
        self.home=Path(home) if home else WORKSPACE/'spankatvclips/dados';self.home.mkdir(exist_ok=True)
        self.clips=self.home/'clipes';self.clips.mkdir(exist_ok=True)
        self.journal=Journal(self.home/'fila.sqlite',recover=recover)
        self.notify=notify;self.stop_event=threading.Event();self.thread=None;self.recorder=None
        self.pool=ThreadPoolExecutor(max_workers=1);self.asr_lock=threading.Lock();self.model=None
        from connections import Connections
        self.auth=Connections(PROCESSOR/'data/creator/secrets','http://127.0.0.1:8768')
    def accounts(self):return self.auth.channel_choices('youtube')
    def transcribe(self,path):
        from faster_whisper import WhisperModel
        with self.asr_lock:
            if self.model is None:
                self.notify('Carregando reconhecimento local de voz…')
                self.model=WhisperModel('small',device='cpu',compute_type='int8',cpu_threads=1,
                    download_root=str(PROCESSOR/'data/models'),local_files_only=True)
            segments,_=self.model.transcribe(str(path),language='pt',beam_size=2,word_timestamps=True,vad_filter=True)
            return [{'text':w.word.strip(),'start':w.start,'end':w.end} for s in segments for w in (s.words or [])]
    def run_media(self,args):
        import media
        media.run(args)
    def start(self,url,account_id=None,auto_upload=False):
        if self.thread and self.thread.is_alive():raise ValueError('Monitoramento já está ativo.')
        if not re.fullmatch(r'https://www\.twitch\.tv/[A-Za-z0-9_]+',url):raise ValueError('Use https://www.twitch.tv/seucanal')
        self.stop_event.clear()
        self.thread=threading.Thread(target=self.monitor,args=(url,account_id,False),daemon=True);self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.recorder and self.recorder.poll() is None:self.recorder.terminate()
        self.notify('Parando captura. Cortes já enfileirados terminam de processar.')
    def monitor(self,url,account_id,auto_upload):
        from live_shorts import inspect
        import imageio_ffmpeg
        while not self.stop_event.is_set():
            session=uuid.uuid4().hex
            folder=self.home/'buffer'/session;folder.mkdir(parents=True,exist_ok=True)
            try:
                self.notify('Consultando sua live na Twitch…')
                state,info=inspect(url)
                if state!='live':self.notify('Canal offline; nova consulta em 30 segundos.');self.stop_event.wait(30);continue
                source=info.get('url','')
                if not source.startswith('https://'):raise ValueError('A Twitch não forneceu uma transmissão acessível.')
                cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
                    '-i',source,'-map','0:v:0','-map','0:a:0','-c','copy','-f','segment','-segment_time','6',
                    '-segment_list',str(folder/'partes.csv'),'-segment_list_type','csv','-reset_timestamps','1',str(folder/'parte-%06d.ts')]
                # Stream URLs are not written to logs or exposed in the UI.
                self.recorder=subprocess.Popen(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,
                    creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'BELOW_NORMAL_PRIORITY_CLASS',0))
                last=0
                self.notify('Gravando e ouvindo comandos da live. O histórico começa agora.')
                while not self.stop_event.wait(2) and self.recorder.poll() is None:
                    available=rows(folder/'partes.csv')
                    if not available or available[-1][2]<=last:continue
                    if shutil.disk_usage(folder).free<3*1024**3:raise ValueError('Menos de 3 GB livres; captura parada para preservar o disco.')
                    new=[r for r in available if r[2]>last]
                    until=new[min(1,len(new)-1)][2]
                    recent=[r for r in available if r[2]<=until][-4:]
                    concat_list(folder/'ouvir.txt',[r[0] for r in recent])
                    self.run_media(['-f','concat','-safe','0','-i',folder/'ouvir.txt','-vn','-ac','1','-ar','16000',folder/'ouvir.wav'])
                    words=self.transcribe(folder/'ouvir.wav')
                    for w in words:w['start']+=recent[0][1];w['end']+=recent[0][1]
                    for marker in commands(words):
                        # Wait for the spoken duration to finish, even across segment boundaries.
                        if marker['cue']>recent[-1][2]-6:continue
                        try:a,b=interval(marker['cue'],marker['seconds'],available[0][1],available[-1][2])
                        except ValueError as exc:self.notify(str(exc));continue
                        if sum(r['state'] in ('queued','rendering') for r in self.journal.list())>=3:
                            self.notify('Fila cheia: três cortes em processamento. Comando não aceito.');continue
                        ident=self.journal.reserve(session,marker['cue'],{'seconds':marker['seconds'],'channel':account_id})
                        if not ident:continue
                        dest=self.clips/ident;dest.mkdir()
                        selected=[r for r in available if r[2]>a and r[1]<b]
                        copied=[]
                        for p,_,_ in selected:
                            q=dest/p.name;shutil.copy2(p,q);copied.append(q)
                        concat_list(dest/'partes.txt',copied)
                        self.journal.update(ident,'queued',message='Comando detectado; preparando trecho anterior, sem a fala do pedido.')
                        self.pool.submit(self.process,ident,dest,a-selected[0][1],b-a,account_id,auto_upload)
                    last=recent[-1][2]
                    if available[-1][2]-last>120:raise ValueError('Reconhecimento atrasou mais de dois minutos; captura reiniciada. Confira a carga do PC.')
                    for p,a,b in available:
                        if b<last-1200:p.unlink(missing_ok=True)
                    self.notify(f'Gravando · {last/60:.1f} min disponíveis nesta sessão · diga: ChatGPT clip últimos dois minutos')
            except Exception as exc:
                self.notify(str(exc) if isinstance(exc,ValueError) else 'Falha na captura/reconhecimento. Confira internet, FFmpeg e o modelo local.')
            finally:
                if self.recorder and self.recorder.poll() is None:
                    self.recorder.terminate()
                    try:self.recorder.wait(timeout=10)
                    except subprocess.TimeoutExpired:self.recorder.kill();self.recorder.wait()
                self.recorder=None
                # The folder is a generated session under our own buffer only.
                if folder.resolve().parent == (self.home/'buffer').resolve():shutil.rmtree(folder,ignore_errors=True)
            if not self.stop_event.is_set():self.stop_event.wait(30)
    def process(self,ident,folder,start,duration,account_id,auto_upload,preset=None,prepared_source=None,source_start=0,creator_item_id=None):
        import spanka_media as media
        try:
            self.journal.update(ident,'rendering',message='Transcrevendo somente o trecho escolhido…',progress=25)
            raw=Path(prepared_source) if prepared_source else folder/'corte.mp4'
            if prepared_source:
                speech=folder/'transcrever.wav'
                self.run_media(['-ss',str(source_start),'-i',raw,'-t',str(duration),'-vn','-ac','1','-ar','16000',speech])
                try:words=self.transcribe(speech)
                finally:speech.unlink(missing_ok=True)
            else:
                self.run_media(['-f','concat','-safe','0','-i',folder/'partes.txt','-ss',str(start),'-t',str(duration),
                    '-c:v','libx264','-preset','veryfast','-crf','20','-c:a','aac',raw])
                words=self.transcribe(raw)
            if commands(words):raise ValueError('O comando ainda aparece no corte. Retido para revisão; não foi enviado.')
            captions=[{'text':w['text'],'start':w['start'],'end':w['end']} for w in words]
            title='Meu clipe da live · '+time.strftime('%d/%m %H:%M')+' | SPANKATV'
            from store import Store
            data=PROCESSOR/'data/creator'
            db=Store(data/'creator.sqlite3')
            import editor_settings
            settings=editor_settings.validate(preset) if preset is not None else editor_settings.load(self.home,db)
            # Only promote the calibrated camera when a real face persists there.
            from webcam_layout import select_layout
            settings,camera_check=select_layout(raw,settings)
            import episode_clips
            titles,cover=episode_clips.clip_headlines(captions,'Gameplay',title)
            title=titles[0]
            values=dict(title=title,title_options=titles,description=description_with_promotion('Momento da minha live.'),
                hashtags=['#SPANKATV','#Gameplay'],tags=['SPANKATV','Gameplay'],
                format='short' if duration<=180 else 'long',mode='authorized',source_workflow='local',
                media_rights='user_managed',rights_note='',voice='original',preserve_voice=True,
                **settings,webcam_detection=camera_check,
                translate_captions=False,start=source_start,end=source_start+duration,
                made_for_kids=False,synthetic_media=False,language='pt-BR',
                state='rendering',spankatvclips_id=ident,script='',thumbnail_text=cover)
            if creator_item_id:
                old=db.get(creator_item_id)
                if db.receipt(creator_item_id,'youtube') or db.receipt(creator_item_id,'tiktok'):raise ValueError('Este corte já tem histórico de envio. Não substituí a versão.')
                item=db.update(creator_item_id,values,edit=True,expected=old['revision'])
            else:item=db.add('item',**values)
            dest=data/'items'/item['id'];dest.mkdir(parents=True,exist_ok=True)
            source=dest/'source.mp4'
            if raw.resolve()!=source.resolve():shutil.copy2(raw,source)
            relative=source.relative_to(data).as_posix()
            item=db.update(item['id'],{'source_file':relative,'source_info':media.probe(source),
                'episode_captions':{'start':source_start,'end':source_start+duration,'source_file':relative,'segments':captions}})
            self.journal.update(ident,'rendering',creator_id=item['id'])
            try:
                def report(text,percent):
                    self.journal.update(ident,'rendering',message=text,progress=percent);self.notify(text)
                result=media.render(media.with_background_music(item,data),source,dest,PROCESSOR,report)
                info=media.probe(dest/'output.mp4')
                if abs(info['duration']-duration)>1 or not info['audio']:raise ValueError('Prévia não passou na conferência técnica.')
                for key in ('output','thumbnail','caption_file'):
                    if result.get(key):result[key]=(dest/result[key]).relative_to(data).as_posix()
                db.update(item['id'],{**result,'state':'review','message':'Marcado por voz. Assista, aprove ou reprove; nenhum envio automático.'})
            except Exception:
                db.update(item['id'],{'state':'error','message':'Preparação interrompida; fonte preservada para nova tentativa.'})
                raise
            self.journal.update(ident,'ready',output=str(dest/'output.mp4'),title=title,
                creator_id=item['id'],message='Na fila de revisão do Creator. Nenhum envio automático.')
            for p in folder.glob('parte-*.ts'):p.unlink()
            if raw.resolve()!=source.resolve():raw.unlink(missing_ok=True)
            # Voice commands can only prepare a preview. No upload call exists here.
        except Exception as exc:
            current=next((r for r in self.journal.list() if r['id']==ident),{})
            state='conferir_envio' if current.get('state') in ('sending','uploaded','visibility_review') else 'error'
            self.journal.update(ident,state,message=str(exc) if isinstance(exc,ValueError) else 'Falha na preparação. Arquivos preservados; nenhum reenvio automático.')
