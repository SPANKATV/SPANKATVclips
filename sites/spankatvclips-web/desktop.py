"""SPANKATVclips desktop launcher for the installed Creator workspace."""
from pathlib import Path
import sys,os,json,threading,subprocess,time,urllib.request,webbrowser
VERSION='0.3.8'
REPO='SPANKATV/SPANKATVclips'
BASE='http://localhost:8878'
def locate():
    start=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    for candidate in [start,*start.parents]:
        if (candidate/'sites/spankatvclips-web/server.py').is_file() and (candidate/'studio/.venv-studio/Scripts/python.exe').exists():return candidate
    raise RuntimeError('Instale o SPANKATVclips dentro da pasta do projeto Creator. O motor de edição existente é necessário.')
class Api:
    def __init__(self,workspace):self.workspace=workspace;self.lock=threading.Lock()
    def update(self):
        import hashlib,zipfile,io,shutil
        if not self.lock.acquire(blocking=False):return {'message':'Atualização já em andamento.'}
        try:
            req=urllib.request.Request(f'https://api.github.com/repos/{REPO}/releases/latest',headers={'User-Agent':'SPANKATVclips'})
            with urllib.request.urlopen(req,timeout=25) as r:release=json.load(r)
            tag=release['tag_name'];parse=lambda x:tuple(map(int,x.lstrip('v').split('.')))
            if parse(tag)<=parse(VERSION):return {'message':'Você está na versão '+VERSION+'.'}
            asset=next(a for a in release['assets'] if a['name']=='SPANKATVclips-update.zip')
            prefix=f'https://github.com/{REPO}/releases/download/{tag}/'
            if not asset['browser_download_url'].startswith(prefix) or not 0<asset['size']<20*1024**2:raise ValueError('Pacote inválido')
            digest=asset.get('digest','')
            if not digest.startswith('sha256:'):raise ValueError('GitHub não informou a verificação de integridade.')
            with urllib.request.urlopen(asset['browser_download_url'],timeout=60) as r:raw=r.read(20*1024**2+1)
            if hashlib.sha256(raw).hexdigest()!=digest[7:]:raise ValueError('Verificação de integridade falhou')
            staging=self.workspace/'sites/spankatvclips-web/update-staged';staging.mkdir(exist_ok=True)
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                for f in z.infolist():
                    name=Path(f.filename)
                    if name.is_absolute() or '..' in name.parts or f.file_size>5*1024**2:raise ValueError('Caminho de atualização inválido')
                    if not (f.filename.startswith('dist/') or (len(name.parts)==1 and name.suffix=='.py')):continue
                    if f.is_dir():continue
                    target=staging/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(z.read(f))
            return {'message':'Atualização verificada e salva. Feche e abra o aplicativo para aplicar.'}
        except Exception as exc:return {'message':'Não foi possível atualizar: '+str(exc)[:180]}
        finally:self.lock.release()
    def kick(self):
        if getattr(self,'tabs',None):self.tabs.show_kick();return {'opened':True}
        subprocess.Popen([str(self.workspace/'studio/.venv-studio/Scripts/python.exe'),str(self.workspace/'sites/spankatvclips-web/desktop.py'),'--kick-login'],cwd=str(self.workspace),creationflags=subprocess.CREATE_NO_WINDOW)
        return {'opened':True}
    def browser(self,url):
        if url.startswith('https://id.twitch.tv/') or url.startswith('https://dev.twitch.tv/'):webbrowser.open(url)
def main():
    # Separate named locks allow one Studio and one KICK view, never duplicates.
    import ctypes
    lock_name='Local\\SPANKATVclips-KICK' if '--kick-login' in sys.argv else 'Local\\SPANKATVclips-Studio'
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.restype=ctypes.c_void_p
    mutex=kernel.CreateMutexW(None,False,lock_name)
    if ctypes.get_last_error()==183:return
    import webview
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
    workspace=locate();root=workspace/'sites/spankatvclips-web'
    if '--kick-login' in sys.argv:
        webview.create_window('SPANKATVclips · KICK · Login e clipes','https://kick.com/spanka-tv',width=1100,height=800,focus=True,easy_drag=False,text_select=True)
        webview.start(gui='edgechromium',private_mode=False,storage_path=str(Path.home()/'AppData/Local/SPANKATVclips/KickWebView'))
        return
    staged=root/'update-staged'
    if staged.exists():
        import shutil
        for p in staged.rglob('*'):
            if p.is_file():
                target=root/p.relative_to(staged);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target);p.unlink()
    try:
        with urllib.request.urlopen(BASE+'/api/engine',timeout=3) as r:health=json.load(r)
    except Exception:
        env=os.environ.copy();env['SPANKACLIPS_NATIVE']='1'
        subprocess.Popen([str(workspace/'studio/.venv-studio/Scripts/python.exe'),str(root/'server.py')],cwd=str(workspace),env=env,creationflags=subprocess.CREATE_NO_WINDOW)
        for i in range(40):
            try:
                with urllib.request.urlopen(BASE+'/api/engine',timeout=1) as r:health=json.load(r)
                break
            except Exception:time.sleep(.5)
        else:raise RuntimeError('O motor não iniciou. Confira a instalação do Creator.')
    api=Api(workspace)
    window=webview.create_window('SPANKATVclips · Estúdio + KICK',BASE+'/?desktop=1&ui=20261205',js_api=api,width=1180,height=820,min_size=(800,600),background_color='#11160f',focus=False)
    def ready():
        (root/'desktop-ready.txt').write_text('Interface estável iniciada; abas nativas desativadas',encoding='utf-8')
    try:
        # Keep the recovered UI profile outside the served dist directory.
        # The original profile is preserved; queue and OAuth live in the motor.
        profile=root/'data/webview'
        profile.mkdir(parents=True,exist_ok=True)
        webview.start(func=ready,gui='edgechromium',private_mode=False,storage_path=str(profile))
    finally:
        # Closing the view must not stop pending captures, banners or uploads.
        # The local engine owns its durable queue and keeps running independently.
        pass

if __name__=='__main__':
    try:main()
    except Exception as exc:
        import ctypes,traceback
        (Path(__file__).parent/'desktop-error.log').write_text(traceback.format_exc(),encoding='utf-8')
        ctypes.windll.user32.MessageBoxW(None,str(exc),'SPANKATVclips',16)


