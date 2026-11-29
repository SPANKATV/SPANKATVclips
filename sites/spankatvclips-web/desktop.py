"""SPANKATVclips desktop launcher for the installed Creator workspace."""
from pathlib import Path
import sys,os,json,threading,subprocess,time,urllib.request,webbrowser
VERSION='0.3.0'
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
    def browser(self,url):
        if url.startswith('https://id.twitch.tv/') or url.startswith('https://dev.twitch.tv/'):webbrowser.open(url)
def main():
    import webview
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.ProxyHandler({})))
    workspace=locate();root=workspace/'sites/spankatvclips-web'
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
    webview.create_window('SPANKATVclips · Estúdio',BASE+'/?desktop=1',js_api=Api(workspace),width=1180,height=820,min_size=(800,600),background_color='#11160f')
    try:
        webview.start(func=lambda:(root/'desktop-ready.txt').write_text('Janela desktop iniciada',encoding='utf-8'),gui='edgechromium',private_mode=False,storage_path=str(Path.home()/'AppData/Local/SPANKATVclips/WebView'))
    finally:
        try:
            request=urllib.request.Request(BASE+'/api/shutdown',data=b'{}',headers={'X-Spanka-Token':health['token'],'Origin':BASE,'Content-Type':'application/json'})
            urllib.request.urlopen(request,timeout=3).close()
        except Exception:pass
if __name__=='__main__':
    try:main()
    except Exception as exc:
        import ctypes,traceback
        (Path(__file__).parent/'desktop-error.log').write_text(traceback.format_exc(),encoding='utf-8')
        ctypes.windll.user32.MessageBoxW(None,str(exc),'SPANKATVclips',16)
