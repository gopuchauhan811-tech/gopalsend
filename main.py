import os, socket, struct, threading, json, urllib.request, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock

PORT = 5000
VERSION = "0.6"
REPO = "gopuchauhan811-tech/gopalsend"


def save_dir():
    try:
        from jnius import autoclass
        ctx = autoclass("org.kivy.android.PythonActivity").mActivity
        d = ctx.getExternalFilesDir(None).getAbsolutePath()
    except Exception:
        d = os.path.expanduser("~")
    p = os.path.join(d, "received")
    os.makedirs(p, exist_ok=True)
    return p


class GopalSend(App):
    title = "Gopal Send"

    def build(self):
        self.update_url = None
        box = BoxLayout(orientation="vertical", padding=20, spacing=12)
        self.bar_label = Label(text="", size_hint_y=None, height=0)
        self.bar = ProgressBar(max=100, value=0, size_hint_y=None, height=0)
        self.status = Label(text="Gopal Send v" + VERSION, font_size=22)
        self.ip = TextInput(hint_text="Receiver IP", multiline=False,
                            size_hint_y=None, height=100)
        self.path = TextInput(hint_text="Full path of file to send",
                              multiline=False, size_hint_y=None, height=100)
        self.btn_update = Button(text="Update now", size_hint_y=None, height=0,
                                 opacity=0, disabled=True)
        self.btn_update.bind(on_press=self.do_update)
        send = Button(text="Send", size_hint_y=None, height=120)
        recv = Button(text="Receive", size_hint_y=None, height=120)
        chk = Button(text="Check for updates", size_hint_y=None, height=120)
        send.bind(on_press=lambda x: self.run(self.send_file))
        recv.bind(on_press=lambda x: self.run(self.receive_file))
        chk.bind(on_press=lambda x: self.run(lambda: self.check_update(True)))
        for w in (self.bar_label, self.bar, self.btn_update, self.status,
                  self.ip, self.path, send, recv, chk):
            box.add_widget(w)
        return box

    def run(self, fn):
        threading.Thread(target=self.safe(fn), daemon=True).start()

    def safe(self, fn):
        def w():
            try:
                fn()
            except Exception as e:
                self.say("Error: %s" % e)
        return w

    def on_start(self):
        try:
            from android.permissions import request_permissions
            request_permissions(["android.permission.READ_MEDIA_IMAGES",
                                 "android.permission.READ_MEDIA_VIDEO",
                                 "android.permission.READ_MEDIA_AUDIO",
                                 "android.permission.READ_EXTERNAL_STORAGE"])
        except Exception:
            pass
        self.run(lambda: self.check_update(False))

    def ui(self, fn):
        Clock.schedule_once(lambda dt: fn())

    def say(self, text):
        self.ui(lambda: setattr(self.status, "text", text))

    def show_update(self, text):
        def f():
            self.bar_label.height = 50
            self.bar_label.text = text
            self.bar.height = 30
            self.bar.value = 100
            self.btn_update.height = 110
            self.btn_update.opacity = 1
            self.btn_update.disabled = False
        self.ui(f)

    def check_update(self, manual):
        try:
            url = "https://api.github.com/repos/%s/releases/latest" % REPO
            req = urllib.request.Request(url, headers={"User-Agent": "GopalSend"})
            data = json.loads(urllib.request.urlopen(req, timeout=10).read())
            latest = data["tag_name"].lstrip("v")
            if latest == VERSION:
                if manual:
                    self.say("You are up to date (v%s)" % VERSION)
                return
            apk = next(a for a in data["assets"] if a["name"].endswith(".apk"))
            self.update_url = apk["browser_download_url"]
            self.show_update("Update v%s available" % latest)
        except Exception as e:
            if manual:
                self.say("Update check failed: %s" % e)

    def do_update(self, *a):
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            ctx = autoclass("org.kivy.android.PythonActivity").mActivity
            ctx.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(self.update_url)))
        except Exception as e:
            self.say("Update error: %s" % e)

    def send_file(self):
        path = self.path.text.strip()
        size = os.path.getsize(path)
        s = socket.socket()
        s.connect((self.ip.text.strip(), PORT))
        s.sendall(os.path.basename(path).encode().ljust(256))
        s.sendall(struct.pack("!Q", size))
        sent = 0
        with open(path, "rb") as f:
            while True:
                d = f.read(65536)
                if not d:
                    break
                s.sendall(d)
                sent += len(d)
                self.say("Sending: %d%%" % (sent * 100 // max(size, 1)))
        s.close()
        self.say("Sent")

    def recv_exact(self, c, n):
        b = b""
        while len(b) < n:
            d = c.recv(n - len(b))
            if not d:
                raise IOError("connection closed")
            b += d
        return b

    def receive_file(self):
        self.say("Waiting on port %d..." % PORT)
        srv = socket.socket()
        srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        srv.bind(("0.0.0.0", PORT))
        srv.listen(1)
        conn, _ = srv.accept()
        name = os.path.basename(self.recv_exact(conn, 256).decode().strip())
        size = struct.unpack("!Q", self.recv_exact(conn, 8))[0]
        dest = os.path.join(save_dir(), name)
        got = 0
        with open(dest, "wb") as f:
            while got < size:
                d = conn.recv(65536)
                if not d:
                    break
                f.write(d)
                got += len(d)
                self.say("Receiving: %d%%" % (got * 100 // max(size, 1)))
        conn.close()
        srv.close()
        self.say("Saved: " + dest)


GopalSend().run()
