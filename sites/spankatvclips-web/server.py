"""SPANKATVclips web + Creator segment renderer. No continuous recorder or uploads."""
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor
import json,secrets,sys,re,os,math
from urllib.parse import urlparse,parse_qs
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'spankatvclips'))
from clip_core import Engine,concat_list
ENGINE=Engine(recover=True)
POOL=ThreadPoolExecutor(max_workers=1)
TOKEN=secrets.token_urlsafe(32)
from secret_store import save as save_secret,load as load_secret
SESSION_FILE=ENGINE.home/'twitch-session.credential'
from native_voice import VoiceListener
from timer_commands import COMMANDS as TIMER_COMMANDS


from timer_overlay import RemoteTimerOverlay as TimerOverlay
OVERLAY=TimerOverlay()
VOICE=VoiceListener(ENGINE,on_timer=OVERLAY.send)
PORT=int(os.getenv('SPANKACLIPS_PORT','8878'))
from creator_bridge import Bridge
BRIDGE=Bridge(ENGINE,POOL,ROOT.parents[1]/'studio/processor/data/creator')
def produce(identifier,body):
    folder=ENGINE.clips/identifier;folder.mkdir(exist_ok=True)
    try:
        import yt_dlp,media,vod_import
        ENGINE.journal.update(identifier,'rendering',message='Obtendo somente o trecho solicitado do VOD.')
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
class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*a,**kw):super().__init__(*a,directory=str(ROOT/'dist'),**kw)
    def log_message(self,*a):pass
    def json(self,value,status=200):
        data=json.dumps(value).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(data)
    def valid(self):return self.headers.get('Host') in (f'127.0.0.1:{PORT}',f'localhost:{PORT}')
    def do_GET(self):
        if not self.valid():return self.json({'error':'Host inválido'},403)
        if self.path=='/api/engine':return self.json({'token':TOKEN,'ready':True,'nativeVoice':os.getenv('SPANKACLIPS_NATIVE')=='1','voiceCursor':VOICE.sequence,'timerCommands':TIMER_COMMANDS})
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
            return self.json([{'id':c['id'],'requestId':c.get('requestId'),'state':c['state'],'message':c.get('message'),'creatorId':c.get('creator_id'),'hasPreview':bool(c.get('output') and Path(c['output']).is_file()),'vodUrl':c.get('vodUrl'),'start':c.get('start'),'end':c.get('end'),'edited':bool(c.get('edited')),**BRIDGE.describe(c)} for c in ENGINE.journal.list()])
        m=re.fullmatch(r'/api/preview/([a-f0-9]{16})',urlparse(self.path).path)
        if m:
            job=next((c for c in ENGINE.journal.list() if c['id']==m[1] and c.get('output')),None)
            if not job:return self.json({'error':'Prévia indisponível'},404)
            p=Path(job['output'])
            if not p.is_file():return self.json({'error':'O arquivo do corte não está disponível.'},404)
            self.send_response(200);self.send_header('Content-Type','video/mp4');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(p.stat().st_size));self.end_headers()
            with p.open('rb') as f:
                while chunk:=f.read(1024*1024):self.wfile.write(chunk)
            return
        super().do_GET()
    def do_POST(self):
        if not self.valid() or self.headers.get('X-Spanka-Token')!=TOKEN or self.headers.get('Origin') not in (f'http://127.0.0.1:{PORT}',f'http://localhost:{PORT}'):return self.json({'error':'Sessão inválida'},403)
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
                if action not in ('start','pause','reset','hide','delete'):raise ValueError()
                OVERLAY.send(action);return self.json({'ok':True})
            except (ValueError,TypeError):return self.json({'error':'Comando inválido'},400)
        if self.path!='/api/gameplay':return self.json({'error':'Rota inexistente'},404)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<8192:raise ValueError('Pedido inválido.')
            body=json.loads(self.rfile.read(size))
            if not re.fullmatch(r'https://(?:www\.)?twitch\.tv/videos/\d+',body.get('vodUrl','')):raise ValueError('VOD Twitch inválido.')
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
    if os.getenv('SPANKACLIPS_NATIVE')=='1':VOICE.start()
    print(f'SPANKATVclips: http://127.0.0.1:{PORT}',flush=True)
    server.serve_forever()
