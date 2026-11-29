"""Small executable entry point; editing engine stays in the Creator environment."""
from pathlib import Path
import sys,os,subprocess,ctypes

def main():
    start=Path(sys.executable).parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent
    workspace=next((p for p in [start,*start.parents] if (p/'sites/spankatvclips-web/desktop.py').is_file() and (p/'studio/.venv-studio/Scripts/python.exe').exists()),None)
    if workspace is None:raise RuntimeError('Coloque o SPANKATVclips dentro da pasta do Creator instalado.')
    root=workspace/'sites/spankatvclips-web';env=os.environ.copy();env['PYINSTALLER_RESET_ENVIRONMENT']='1'
    with (root/'desktop.log').open('ab') as log:
        subprocess.Popen([str(workspace/'studio/.venv-studio/Scripts/python.exe'),str(root/'desktop.py')],cwd=str(workspace),env=env,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
if __name__=='__main__':
    try:main()
    except Exception as exc:ctypes.windll.user32.MessageBoxW(None,str(exc),'SPANKATVclips',16)
