"""Floating gameplay timer. Can be tested without microphone or Twitch."""
import time,queue,threading,os
from pathlib import Path
tcl=Path.home()/"AppData/Local/Programs/Python/Python312/tcl"
if (tcl/"tcl8.6/init.tcl").exists():
    os.environ.setdefault("TCL_LIBRARY",str(tcl/"tcl8.6"))
    os.environ.setdefault("TK_LIBRARY",str(tcl/"tk8.6"))
class Stopwatch:
    def __init__(self,clock=time.monotonic):self.clock=clock;self.elapsed=0.;self.since=None
    def start(self):
        if self.since is None:self.since=self.clock()
    def pause(self):
        if self.since is not None:self.elapsed+=self.clock()-self.since;self.since=None
    def reset(self):self.elapsed=0.;self.since=self.clock()
    def text(self):
        seconds=int(self.elapsed+(0 if self.since is None else self.clock()-self.since));h,seconds=divmod(seconds,3600);m,s=divmod(seconds,60)
        return (f'{h:02d}:' if h else '')+f'{m:02d}:{s:02d}'
class TimerOverlay:
    def __init__(self):self.commands=queue.Queue();self.thread=None
    def send(self,action):
        if not self.thread:
            self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
        self.commands.put(action)
    def run(self):
        import tkinter as tk
        self.root=tk.Tk();self.root.title('SPANKATVclips · Timer');self.root.overrideredirect(True);self.root.attributes('-topmost',True)
        transparent='#010203';self.root.configure(bg=transparent);self.root.attributes('-transparentcolor',transparent);self.root.geometry('280x85+40+80')
        canvas=tk.Canvas(self.root,width=280,height=85,bg=transparent,highlightthickness=0);canvas.pack()
        shadows=[canvas.create_text(140+x,38+y,text='00:00',fill='#101010',font=('Consolas',38,'bold')) for x,y in [(-2,0),(2,0),(0,-2),(0,2)]]
        digits=canvas.create_text(140,38,text='00:00',fill='#d3ff88',font=('Consolas',38,'bold'))
        watch=Stopwatch();drag={}
        def begin(e):drag.update(x=e.x_root-self.root.winfo_x(),y=e.y_root-self.root.winfo_y())
        def move(e):self.root.geometry(f'+{max(0,e.x_root-drag.get("x",0))}+{max(0,e.y_root-drag.get("y",0))}')
        for widget in [self.root,*self.root.winfo_children()]:
            widget.bind('<Button-1>',begin);widget.bind('<B1-Motion>',move);widget.bind('<Double-Button-1>',lambda e:self.root.withdraw())
        def tick():
            try:
                while True:
                    action=self.commands.get_nowait()
                    if action=='hide':self.root.withdraw()
                    elif action=='delete':watch.pause();watch.elapsed=0.;self.root.withdraw()
                    elif action=='close':self.root.destroy();return
                    else:
                        self.root.deiconify();self.root.attributes('-topmost',True)
                        if action=='pause':watch.pause()
                        elif action=='reset':watch.reset()
                        else:watch.start()
            except queue.Empty:pass
            for item in [*shadows,digits]:canvas.itemconfigure(item,text=watch.text())
            self.root.after(100,tick)
        tick();self.root.mainloop()
class RemoteTimerOverlay:
    def __init__(self):self.process=None
    def send(self,action):
        import subprocess,sys
        if self.process is None or self.process.poll() is not None:
            runtime=Path.home()/'AppData/Local/Programs/Python/Python312/python.exe'
            if not runtime.exists():runtime=Path(sys.executable)
            self.process=subprocess.Popen([str(runtime),str(Path(__file__).resolve()),'--pipe'],stdin=subprocess.PIPE,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        self.process.stdin.write((action+'\n').encode());self.process.stdin.flush()
if __name__=='__main__':
    import sys
    overlay=TimerOverlay()
    if '--pipe' in sys.argv:
        def reader():
            for line in sys.stdin:
                action=line.strip()
                if action in ('start','pause','reset','hide','delete'):overlay.send(action)
            overlay.send('close')
        reader_thread=threading.Thread(target=reader,daemon=True);reader_thread.start()
        reader_thread.join()
        if overlay.thread:overlay.thread.join(timeout=3)
    else:
        overlay.send('start');overlay.thread.join()
