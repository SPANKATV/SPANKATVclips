"""SPANKATVclips web + Creator segment renderer. No continuous recorder or uploads."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
import json,secrets,sys,re,os,math,html,time
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'spankatvclips'))
from clip_core import Engine,concat_list
ENGINE=Engine(recover=True)
POOL=ThreadPoolExecutor(max_workers=1)
# A controlled local upgrade can retain the current session so open windows
# don't lose authorization while the idle renderer reloads. No disk token.
TOKEN=os.environ.pop('SPANKACLIPS_SESSION_TOKEN',None) or secrets.token_urlsafe(32)
from secret_store import save as save_secret,load as load_secret
SESSION_FILE=ENGINE.home/'twitch-session.credential'
from native_voice import VoiceListener
from timer_commands import COMMANDS as TIMER_COMMANDS


from timer_overlay import RemoteTimerOverlay as TimerOverlay
class DisabledOverlay:
    process=None
    def send(self,action):pass
OVERLAY=TimerOverlay()
from timer_voice import TimerVoice
VOICE=TimerVoice(on_timer=OVERLAY.send,transcribe=ENGINE.transcribe)
PORT=int(os.getenv('SPANKACLIPS_PORT','8878'))
ENGINE.auth.base=f'http://127.0.0.1:{PORT}'
from creator_bridge import Bridge
BRIDGE=Bridge(ENGINE,POOL,ROOT.parents[1]/'studio/processor/data/creator')
def produce(identifier,body):
    folder=ENGINE.clips/identifier;folder.mkdir(exist_ok=True)
    try:
        import yt_dlp,media,vod_import
        ENGINE.journal.update(identifier,'rendering',message='Obtendo somente o trecho solicitado do VOD.')
        if body['vodUrl'].startswith('https://kick.com/'):
            import kick_vod
            info=kick_vod.info(body['vodUrl'])
        else:
            with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'socket_timeout':20,'retries':1}) as y:
                info=y.extract_info(body['vodUrl'],download=False)
        raw=folder/'trecho.mp4'
        import hls_segment
        source_offset=hls_segment.fetch(info,raw,body['start'],body['end']-body['start'],media,lambda text:ENGINE.journal.update(identifier,'rendering',message=text))
        import cut_only
        cut_only.ready_cut(ENGINE,identifier,raw,source_offset,body['end']-body['start'],BRIDGE.data)
        OVERLAY.send('clip_ready')
    except Exception as exc:
        OVERLAY.send('clip_failed')
        ENGINE.journal.update(identifier,'error',message=str(exc) if isinstance(exc,ValueError) else 'Não foi possível preparar o trecho. Confira acesso ao VOD e dependências do Creator.')
def import_kick_clip(identifier,url):
    folder=ENGINE.clips/identifier;folder.mkdir(exist_ok=True)
    try:
        import yt_dlp,media,editor_settings
        ENGINE.journal.update(identifier,'rendering',message='Obtendo clipe KICK na melhor qualidade disponível…')
        with yt_dlp.YoutubeDL({'quiet':True,'no_warnings':True,'noprogress':True,'format':'bestvideo+bestaudio/best','outtmpl':str(folder/'original.%(ext)s'),'merge_output_format':'mp4','socket_timeout':20,'retries':1,'max_filesize':512*1024**2}) as y:
            info=y.extract_info(url,download=True)
        candidates=list(folder.glob('original.*'));source=next((p for p in candidates if p.suffix in ('.mp4','.mkv','.webm')),None)
        if source is None:raise ValueError('A KICK não entregou o arquivo do clipe.')
        probe=media.probe(source)
        if not 5<=probe['duration']<=185:raise ValueError('Duração do clipe fora do limite KICK.')
        settings=editor_settings.load(ENGINE.home,BRIDGE.db);settings['captions']=True
        ENGINE.process(identifier,folder,0,probe['duration'],None,False,preset=settings,prepared_source=source)
        fresh=next(j for j in ENGINE.journal.list() if j['id']==identifier)
        if fresh['state']=='ready':OVERLAY.send('clip_ready')
    except Exception as exc:
        ENGINE.journal.update(identifier,'error',message=str(exc) if isinstance(exc,ValueError) else 'Falha ao importar clipe KICK. Link preservado para nova tentativa.')
        OVERLAY.send('clip_failed')

def produce_kick_live(identifier,info,start,duration):
    folder=ENGINE.clips/identifier;folder.mkdir(exist_ok=True)
    try:
        import hls_segment,media,editor_settings
        ENGINE.journal.update(identifier,'rendering',message='Obtendo somente o trecho da live KICK…',progress=5)
        source=folder/'original.mp4'
        offset=hls_segment.fetch(info,source,start,duration,media,lambda msg:ENGINE.journal.update(identifier,'rendering',message=msg))
        settings=editor_settings.load(ENGINE.home,BRIDGE.db);settings['captions']=True
        ENGINE.process(identifier,folder,0,duration,None,False,preset=settings,prepared_source=source,source_start=offset)
        fresh=next(j for j in ENGINE.journal.list() if j['id']==identifier)
        OVERLAY.send('clip_ready' if fresh['state']=='ready' else 'clip_failed')
    except Exception as exc:
        ENGINE.journal.update(identifier,'error',message=str(exc) if isinstance(exc,ValueError) else 'Falha ao obter trecho da live KICK. Nenhum envio realizado.',failure_type=type(exc).__name__,failure_http_status=getattr(getattr(exc,'response',None),'status_code',None))
        OVERLAY.send('clip_failed')

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'dist'),**kw)
    def log_message(self,*a):pass
    def json(self,value,status=200):
        data=json.dumps(value).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def valid(self):return self.headers.get('Host') in (f'127.0.0.1:{PORT}',f'localhost:{PORT}')
    def do_GET(self):
        if not self.valid():return self.json({'error':'Host inválido'},403)
        if self.path=='/api/youtube-connect':
            self.send_response(302);self.send_header('Location','/accounts.html');self.send_header('Content-Length','0');self.end_headers();return
        if urlparse(self.path).path=='/oauth/callback/youtube':
            try:
                info=ENGINE.auth.callback('youtube',parse_qs(urlparse(self.path).query))
                message='YouTube conectado: '+str(info.get('name',info.get('id','')))+'. Pode voltar ao SPANKATVclips.'
                status=200
            except ValueError as exc:message=str(exc);status=400
            except Exception:message='Não foi possível concluir a conexão. Volte ao programa e tente novamente.';status=502
            payload=('<!doctype html><meta charset="utf-8"><title>Conexão YouTube</title><h1>'+html.escape(message)+'</h1><a href="/accounts.html">Voltar às contas</a>').encode()
            self.send_response(status);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload);return
        if self.path=='/api/youtube/status':
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            return self.json(ENGINE.auth.status()['youtube'])
        if self.path=='/api/engine':
            from asr_runtime import status as asr_status
            return self.json({'token':TOKEN,'ready':True,'nativeVoice':False,'voiceCursor':VOICE.sequence,'timerCommands':TIMER_COMMANDS,'asrMemory':asr_status()})
        if self.path.startswith('/api/voice?'):
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            try:after=int(parse_qs(urlparse(self.path).query).get('after',['0'])[0])
            except ValueError:after=0
            return self.json(VOICE.snapshot(after))
        if self.path=='/api/session':
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            return self.json(load_secret(SESSION_FILE))
        if self.path=='/api/accounts':
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            return self.json(ENGINE.accounts())
        if self.path=='/api/editor':
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            import editor_settings
            from store import Store
            return self.json(editor_settings.load(ENGINE.home,Store(ROOT.parents[1]/'studio/processor/data/creator/creator.sqlite3')))
        if self.path=='/api/jobs':
            if self.headers.get('X-Spanka-Token')!=TOKEN:return self.json({'error':'Sessão inválida'},403)
            return self.json([{'id':c['id'],'requestId':c.get('requestId'),'title':c.get('title') or ('KICK · '+str(c.get('seconds',''))+' segundos'),'clickedAt':c.get('clicked_at'),'platform':c.get('platform'),'seconds':c.get('seconds'),'state':c['state'],'message':c.get('message'),'progress':c.get('progress'),'creatorId':c.get('creator_id'),'hasPreview':bool(c.get('output') and Path(c['output']).is_file()),'vodUrl':c.get('vodUrl'),'start':c.get('start'),'end':c.get('end'),'edited':bool(c.get('edited')),'deleted':c.get('state')=='recovered',**BRIDGE.describe(c)} for c in ENGINE.journal.list()])
        cover=re.fullmatch(r'/api/thumbnail/([a-f0-9]{24})/([0-2])',urlparse(self.path).path)
        if cover:
            try:
                item=BRIDGE.db.get(cover[1]);choices=item.get('thumbnail_options',[]);p=(BRIDGE.data/choices[int(cover[2])]).resolve()
                if BRIDGE.data.resolve() not in p.parents or not p.is_file():raise ValueError()
                payload=p.read_bytes();self.send_response(200);self.send_header('Content-Type','image/jpeg');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(payload)));self.end_headers();self.wfile.write(payload);return
            except (ValueError,IndexError):return self.json({'error':'Capa indisponível'},404)
        m=re.fullmatch(r'/api/preview/([a-f0-9]{16})',urlparse(self.path).path)
        if m:
            job=next((c for c in ENGINE.journal.list() if c['id']==m[1] and c.get('output')),None)
            if not job:return self.json({'error':'Prévia indisponível'},404)
            p=BRIDGE.preview_path(job)
            if not p.is_file():return self.json({'error':'O arquivo do corte não está disponível.'},404)
            size=p.stat().st_size;start=0;end=size-1;range_header=self.headers.get('Range')
            if range_header:
                match=re.fullmatch(r'bytes=(\d*)-(\d*)',range_header.strip())
                try:
                    if not match or not any(match.groups()):raise ValueError()
                    if match[1]:
                        start=int(match[1]);end=min(int(match[2]),end) if match[2] else end
                    else:
                        suffix=int(match[2])
                        if suffix<=0:raise ValueError()
                        start=max(0,size-suffix)
                    if start>=size or end<start:raise ValueError()
                except ValueError:
                    self.send_response(416);self.send_header('Content-Range',f'bytes */{size}');self.send_header('Content-Length','0');self.end_headers();return
            remaining=end-start+1
            self.send_response(206 if range_header else 200);self.send_header('Content-Type','video/mp4');self.send_header('Accept-Ranges','bytes');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(remaining))
            if range_header:self.send_header('Content-Range',f'bytes {start}-{end}/{size}')
            self.end_headers()
            try:
                with p.open('rb') as f:
                    f.seek(start)
                    while remaining:
                        chunk=f.read(min(1024*1024,remaining))
                        if not chunk:break
                        self.wfile.write(chunk);remaining-=len(chunk)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError):pass
            return
        super().do_GET()
    def do_POST(self):
        if not self.valid() or self.headers.get('X-Spanka-Token')!=TOKEN or self.headers.get('Origin') not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'):return self.json({'error':'Sessão inválida'},403)
        if self.path=='/api/offline/cuts':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<8192:raise ValueError('Pedido inválido.')
                body=json.loads(self.rfile.read(size))
                import offline_cuts,media
                source,parts=offline_cuts.plan(body.get('path',''),body.get('start',0),body.get('duration',300),body.get('count',1),media.probe)
                jobs=[]
                for start,duration in parts:
                    session='offline:'+str(source)+':'+str(source.stat().st_mtime_ns)+':'+str(duration)
                    ident=ENGINE.journal.reserve(session,start+duration,{'platform':'local','seconds':duration,'start':start,'end':start+duration,'title':'Gravação local · '+source.stem})
                    if ident:
                        POOL.submit(offline_cuts.run,ENGINE,ident,source,start,duration,BRIDGE.data)
                        jobs.append(ident)
                return self.json({'ids':jobs,'message':'Cortes na fila. Gravação original preservada.' if jobs else 'Esse intervalo já está na fila.'},202)
            except (ValueError,TypeError,KeyError,OSError) as exc:return self.json({'error':str(exc)},400)
        if self.path in ('/api/youtube/begin','/api/youtube/verify'):
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<1024:raise ValueError('Pedido inválido.')
                body=json.loads(self.rfile.read(size))
                if self.path.endswith('/begin'):return self.json({'url':ENGINE.auth.begin('youtube')})
                return self.json(ENGINE.auth.verify('youtube',body.get('account_id')))
            except (ValueError,TypeError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/kick/retry':
            identifier=None
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<256:raise ValueError('Pedido inválido.')
                identifier=json.loads(self.rfile.read(size))['id']
                job=next((j for j in ENGINE.journal.list() if j['id']==identifier),None)
                if not job or job.get('platform')!='kick' or job.get('creator_id') or job['state'] not in ('error','interrompido'):
                    raise ValueError('Este pedido não pode ser recuperado por aqui.')
                import requests,kick_dvr,kick_live
                if job.get('seconds') not in kick_live.ALLOWED or not isinstance(job.get('clicked_at'),(float,int)):
                    raise ValueError('O pedido antigo não tem horário e duração suficientes para recuperação segura.')
                response=requests.get('https://kick.com/api/v2/channels/spanka-tv/info',timeout=20);response.raise_for_status()
                live=response.json().get('livestream') or {}
                if not live.get('id'):raise ValueError('A live original não está disponível para recuperação pelo DVR.')
                info,start,metadata=kick_dvr.snapshot(job['seconds'],job['clicked_at'],live['id'])
                ENGINE.journal.update(identifier,'queued',start=start,end=start+job['seconds'],live_id=metadata['live_id'],source_height=metadata['height'],edited=True,message='Recuperando o trecho no horário do pedido original…',progress=1)
                POOL.submit(produce_kick_live,identifier,info,start,job['seconds'])
                return self.json({'id':identifier,'platform':'kick'},202)
            except (ValueError,TypeError,KeyError) as exc:return self.json({'error':str(exc),'id':identifier},400)
            except Exception:return self.json({'error':'Não foi possível recuperar o DVR KICK agora. O horário original continua salvo.','id':identifier},502)
        if self.path=='/api/kick/live':
            ident=None
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<4096:raise ValueError('Pedido inválido.')
                body=json.loads(self.rfile.read(size));request_id=body.get('requestId','')
                if not re.fullmatch(r'[a-f0-9-]{36}',request_id):raise ValueError('Identificador inválido.')
                old=next((j for j in ENGINE.journal.list() if j.get('requestId')=='kick-live-'+request_id),None)
                if old:return self.json({'id':old['id']})
                import kick_live
                if body.get('seconds') not in kick_live.ALLOWED:raise ValueError('Escolha uma duração dos botões.')
                clicked=time.time()
                ident=ENGINE.journal.reserve('kick-request-'+request_id,clicked,{'requestId':'kick-live-'+request_id,'platform':'kick','seconds':body['seconds'],'clicked_at':clicked,'title':'KICK · '+str(body['seconds'])+' segundos','message':'Consultando a disponibilidade do trecho KICK…'})
                info,start,metadata=kick_live.snapshot(body.get('seconds'))
                ENGINE.journal.update(ident,'queued',start=start,end=start+body['seconds'],live_id=metadata['live_id'],source_height=metadata['height'],edited=True)
                if not ident:raise ValueError('Já existe um pedido nesse instante. Aguarde alguns segundos.')
                OVERLAY.send('clip_pending');POOL.submit(produce_kick_live,ident,info,start,body['seconds']);return self.json({'id':ident,'platform':'kick'},202)
            except (ValueError,TypeError,KeyError) as exc:
                if ident:ENGINE.journal.update(ident,'error',message=str(exc),progress=0)
                return self.json({'error':str(exc),'id':ident},400)
            except Exception as exc:
                message='Não foi possível acessar a live KICK agora. Nenhum pedido foi enviado à Twitch.'
                if ident:ENGINE.journal.update(ident,'error',message=message,progress=0,failure_type=type(exc).__name__,failure_http_status=getattr(getattr(exc,'response',None),'status_code',None))
                return self.json({'error':message,'id':ident},502)
        if self.path=='/api/discard-request':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<256:raise ValueError('Pedido inválido.')
                ident=json.loads(self.rfile.read(size))['id']
                job=next((j for j in ENGINE.journal.list() if j['id']==ident),None)
                if not job or job.get('creator_id') or job['state'] not in ('error','interrompido'):raise ValueError('Este pedido não pode ser removido por aqui.')
                ENGINE.journal.update(ident,'recovered',message='Pedido sem arquivo removido da fila; histórico preservado.')
                return self.json({'ok':True})
            except (ValueError,TypeError,KeyError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/kick/import':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<4096:raise ValueError('Pedido inválido.')
                body=json.loads(self.rfile.read(size));url=body.get('url','')
                if not re.fullmatch(r'https://kick\.com/spanka-tv/clips/clip_[A-Za-z0-9]+',url):raise ValueError('Use um link de clipe do canal spanka-tv na KICK.')
                old=next((j for j in ENGINE.journal.list() if j.get('clipUrl')==url),None)
                if old:return self.json({'id':old['id']})
                ident=ENGINE.journal.reserve(url,0,{'requestId':'kick-'+url.rsplit('/',1)[-1],'platform':'kick','clipUrl':url,'edited':True})
                if not ident:raise ValueError('Clipe já recebido.')
                POOL.submit(import_kick_clip,ident,url);return self.json({'id':ident},202)
            except (ValueError,KeyError,TypeError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/trim-clip':
            try:
                import trim_clip
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<512:raise ValueError('Pedido inválido.')
                body=json.loads(self.rfile.read(size));identifier=body['id']
                prepared=trim_clip.prepare(BRIDGE,ENGINE,identifier,body['start'],body['end'])
                ENGINE.journal.update(identifier,'rendering',message='Ajustando início e fim…',progress=5)
                POOL.submit(trim_clip.render,BRIDGE,ENGINE,identifier,prepared)
                return self.json({'ok':True},202)
            except (ValueError,TypeError,KeyError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/edit-clip':
            try:
                import editor_settings
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<256:raise ValueError('Pedido inválido')
                identifier=json.loads(self.rfile.read(size)).get('id')
                job=next((j for j in ENGINE.journal.list() if j['id']==identifier),None)
                if not job or job['state']!='ready':raise ValueError('Aguarde o corte ficar pronto.')
                item=BRIDGE.item(identifier)
                if BRIDGE.db.receipt(item['id'],'youtube') or BRIDGE.db.receipt(item['id'],'tiktok'):raise ValueError('Este corte já tem envio registrado. A versão não será substituída.')
                settings=editor_settings.load(ENGINE.home,BRIDGE.db)
                source=BRIDGE.data/item['source_file']
                ENGINE.journal.update(identifier,'rendering',message='Aplicando edição opcional do Creator…')
                def edit():
                    ENGINE.process(identifier,ENGINE.clips/identifier,0,float(item['end'])-float(item.get('start',0)),None,False,settings,prepared_source=source,source_start=0,creator_item_id=item['id'])
                    fresh=next((j for j in ENGINE.journal.list() if j['id']==identifier),{})
                    if fresh.get('state')=='ready':ENGINE.journal.update(identifier,'ready',edited=True)
                    else:
                        import media
                        probe=media.probe(source)
                        BRIDGE.db.update(item['id'],{'output':item['source_file'],'output_digest':media.digest(source),'caption_file':None,'captions':False,'format':'short' if probe['height']>probe['width'] else 'long','state':'review','approved_revision':None,'title':item['title']})
                        ENGINE.journal.update(identifier,'ready',output=str(source.resolve()),title=item['title'],edited=False,message='A edição não terminou. O corte original foi preservado para assistir ou tentar Editar novamente.')
                POOL.submit(edit);return self.json({'ok':True})
            except (ValueError,TypeError,KeyError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/review':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<8192:raise ValueError('Pedido inválido')
                return self.json(BRIDGE.action(json.loads(self.rfile.read(size))))
            except (ValueError,TypeError,KeyError) as exc:return self.json({'error':str(exc)},400)
        if self.path=='/api/editor':
            try:
                import editor_settings
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<4096:raise ValueError('Opções inválidas')
                settings=editor_settings.validate(json.loads(self.rfile.read(size)))
                (ENGINE.home/'editor-settings.json').write_text(json.dumps(settings),encoding='utf-8')
                return self.json(settings)
            except (ValueError,TypeError):return self.json({'error':'Opções de edição inválidas'},400)
        if self.path=='/api/shutdown':
            import threading
            VOICE.stop.set()
            if OVERLAY.process is not None and OVERLAY.process.poll() is None:
                OVERLAY.process.stdin.close()
            self.json({'ok':True});threading.Thread(target=self.server.shutdown,daemon=True).start();return
        if self.path=='/api/session':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<8192:raise ValueError('Sessão inválida')
                body=json.loads(self.rfile.read(size));token=body.get('token','')
                if not isinstance(token,str) or len(token)>2048:raise ValueError('Token inválido')
                save_secret(SESSION_FILE,{'token':token});return self.json({'ok':True})
            except (ValueError,TypeError):return self.json({'error':'Sessão inválida'},400)
        if self.path=='/api/timer':
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<256:raise ValueError()
                action=json.loads(self.rfile.read(size)).get('action')
                if action not in ('start','pause','reset','hide','delete','clip_pending','clip_ready','clip_failed'):raise ValueError()
                OVERLAY.send(action);return self.json({'ok':True})
            except (ValueError,TypeError):return self.json({'error':'Comando inválido'},400)
        if self.path!='/api/gameplay':return self.json({'error':'Rota inexistente'},404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<8192:raise ValueError('Pedido inválido.')
            body=json.loads(self.rfile.read(size))
            if not re.fullmatch(r'https://(?:(?:www\.)?twitch\.tv/videos/\d+|kick\.com/spanka-tv/videos/[a-f0-9-]{36})',body.get('vodUrl','')):raise ValueError('VOD inválido.')
            start=float(body['start']);end=float(body['end'])
            if not all(map(math.isfinite,[start,end])) or start<0 or not 5<=end-start<=3600:raise ValueError('Intervalo inválido; permitido entre 5 segundos e uma hora por pedido.')
            body.update(start=start,end=end)
            import editor_settings
            from store import Store
            body['preset']=editor_settings.load(ENGINE.home,Store(ROOT.parents[1]/'studio/processor/data/creator/creator.sqlite3'))
            old=next((c for c in ENGINE.journal.list() if c.get('requestId')==body.get('slug')),None)
            if old:
                if body.get('retry') is True and old['state'] in ('error','interrompido'):
                    ENGINE.journal.update(old['id'],'queued',message='Retomando leitura do trecho…',**{k:body[k] for k in ('vodUrl','start','end','preset')})
                    POOL.submit(produce,old['id'],body)
                return self.json({'id':old['id']})
            ident=ENGINE.journal.reserve(body['vodUrl'],end,{'requestId':body['slug'],'seconds':end-start,'vodUrl':body['vodUrl'],'start':start,'end':end,'preset':body['preset']})
            if not ident:raise ValueError('Este instante já está na fila.')
            OVERLAY.send('clip_pending')
            POOL.submit(produce,ident,body)
            self.json({'id':ident},202)
        except (ValueError,KeyError,TypeError) as exc:self.json({'error':str(exc)},400)
if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',PORT),Handler)
    VOICE.start()  # Voice controls the stopwatch only. Clips remain manual.
    print(f'SPANKATVclips: http://127.0.0.1:{PORT}',flush=True)
    server.serve_forever()
