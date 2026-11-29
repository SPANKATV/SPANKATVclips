"""Single native window with persistent Studio and KICK WebView2 controls."""
from pathlib import Path

class DesktopTabs:
    def __init__(self,window):
        self.window=window;self.refs=[];self.kick_view=None
    def install(self):
        from System import Action,Uri
        from System.Drawing import Color,Font,FontStyle
        from System.Windows.Forms import Panel,Button,Label,DockStyle,FlatStyle
        from Microsoft.Web.WebView2.WinForms import WebView2,CoreWebView2CreationProperties
        def mount():
            form=self.window.native;studio=form.webview
            form.SuspendLayout()
            body=Panel();body.Dock=DockStyle.Fill;body.BackColor=Color.FromArgb(12,19,17)
            form.Controls.Remove(studio);body.Controls.Add(studio);form.Controls.Add(body)
            top=Panel();top.Dock=DockStyle.Top;top.Height=58;top.BackColor=Color.FromArgb(16,27,22)
            brand=Label();brand.Text='SPANKATV  /  CLIPS';brand.ForeColor=Color.FromArgb(202,244,125);brand.Font=Font('Segoe UI',12,FontStyle.Bold);brand.SetBounds(18,18,225,30);top.Controls.Add(brand)
            buttons=[]
            for index,(title,key) in enumerate([('ESTÚDIO','studio'),('KICK · AO VIVO','kick')]):
                button=Button();button.Text=title;button.SetBounds(252+index*166,10,156,38);button.FlatStyle=FlatStyle.Flat;button.FlatAppearance.BorderSize=0;button.Font=Font('Segoe UI',10,FontStyle.Bold);button.Tag=key
                def clicked(sender,event):self.select(str(sender.Tag))
                button.Click+=clicked;self.refs.append(clicked);top.Controls.Add(button);buttons.append(button)
            status=Label();status.Text='●  VOZ NO MOTOR';status.ForeColor=Color.FromArgb(148,170,153);status.Font=Font('Segoe UI',9);status.SetBounds(602,21,190,25);top.Controls.Add(status)
            kick=WebView2();props=CoreWebView2CreationProperties();props.UserDataFolder=str(Path.home()/'AppData/Local/SPANKATVclips/KickWebView');props.set_IsInPrivateModeEnabled(False);kick.CreationProperties=props;kick.Dock=DockStyle.Fill;kick.Visible=False;body.Controls.Add(kick)
            self.form=form;self.studio=studio;self.kick_view=kick;self.buttons=buttons;self.Uri=Uri;self.Color=Color
            self.select('studio');form.Controls.Add(top);top.BringToFront();form.ResumeLayout(True)
            (Path(__file__).parent/'desktop-tabs-ready.txt').write_text('Abas Estúdio e KICK na mesma janela',encoding='utf-8')
        import time
        for _ in range(100):
            if self.window.native is not None:break
            time.sleep(.1)
        if self.window.native is None:raise RuntimeError('Janela nativa ainda indisponível')
        self.window.native.Invoke(Action(mount))
    def select(self,key):
        if self.kick_view is None:return
        active=key=='kick';self.studio.Visible=not active;self.kick_view.Visible=active
        if active and self.kick_view.Source is None:self.kick_view.Source=self.Uri('https://kick.com/spanka-tv')
        target=self.kick_view if active else self.studio;target.BringToFront();target.Focus()
        for button in self.buttons:
            selected=str(button.Tag)==key;button.BackColor=self.Color.FromArgb(198,239,115) if selected else self.Color.FromArgb(31,46,35);button.ForeColor=self.Color.FromArgb(19,32,15) if selected else self.Color.FromArgb(183,203,176)
    def show_kick(self):
        from System import Action
        self.window.native.Invoke(Action(lambda:self.select('kick')))
