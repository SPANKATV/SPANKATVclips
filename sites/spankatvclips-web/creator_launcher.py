"""Open the existing account manager without requiring Creator to stay open."""
from pathlib import Path
import subprocess,time,urllib.request,json,threading

_lock=threading.Lock()
URL='http://127.0.0.1:8768'

def ensure_running(workspace):
    def healthy():
        try:
            with urllib.request.urlopen(URL+'/api/health',timeout=1) as response:
                return json.load(response).get('application')=='fog-creator'
        except (OSError,ValueError):return False
    with _lock:
        if healthy():return URL+'/#connections'
        workspace=Path(workspace)
        subprocess.Popen([str(workspace/'studio/.venv-studio/Scripts/python.exe'),str(workspace/'studio/creator/server.py')],cwd=str(workspace),creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        for _ in range(40):
            if healthy():return URL+'/#connections'
            time.sleep(.25)
        raise ValueError('O gerenciador de contas não iniciou. Tente novamente.')
