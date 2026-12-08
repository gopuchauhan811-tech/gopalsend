import os, socket, struct, threading, json, urllib.request, traceback
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.progressbar import ProgressBar
from kivy.uix.popup import Popup
from kivy.clock import Clock

PORT = 5000
VERSION = "0.7"
REPO = "gopuchauhan811-tech/gopalsend"


def mb(n):
    return "%.1f MB" % (n / 1048576.0)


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
        self.update_size = 0
        self.latest = ""
        self.popup = None
        self.cancel = False
        box = BoxLayout(orientation="vertical", padding=20, spacing=12)
        self.status = Label(text="Gopal Send v" + VERSION, font_size=22)
        self.ip = TextInput(hint_text="Receiver IP", multiline=False,
                            size_hint_y=None, height=100)
        self.path = TextInput(hint_text="Full path of file to send",
                              multiline=False, size_hint_y=None, height=100)
        send = Button(text="Send", size_hint_y=None, height=120)
        recv = Button(text="Receive", size_hint_y=None, height=120)
        chk = Button(text="Check for updates", size_hint_y=None, height=120)
        send.bind(on_press=lambda x: self.run(self.send_file))
        recv.bind(on_press=lambda x: self.run(self.receive_file))
        chk.bind(on_press=lambda x: self.run(lambda: self.check_update(True)))
        for w in (self.status, self.ip, self.path, send, recv, chk):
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

    # ---------- update flow ----------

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
            self.update_size = apk.get("size", 0)
            self.latest = latest
            self.ui(self.show_update_popup)
        except Exception as e:
            if manual:
                self.say("Update check failed: %s" % e)

    def show_update_popup(self):
        if self.popup:
            return
        content = BoxLayout(orientation="vertical", padding=16, spacing=12)
        self.pop_label = Label(
            text="New update detected\nv%s  ->  v%s" % (VERSION, self.latest),
            font_size=20, halign="center")
        self.pop_bar = ProgressBar(max=100, value=0, size_hint_y=None, height=0)
        row = BoxLayout(size_hint_y=None, height=110, spacing=12)
        self.btn_later = Button(text="Later")
        self.btn_go = Button(text="Update")
        self.btn_later.bind(on_press=self.on_later)
        self.btn_go.bind(on_press=self.on_update_tap)
        row.add_widget(self.btn_later)
        row.add_widget(self.btn_go)
        content.add_widget(self.pop_label)
        content.add_widget(self.pop_bar)
        content.add_widget(row)
        self.popup = Popup(title="Update available", content=content,
                           size_hint=(0.92, 0.5), auto_dismiss=False)
        self.popup.open()

    def close_popup(self):
        if self.popup:
            self.popup.dismiss()
            self.popup = None

    def on_later(self, *a):
        self.cancel = True
        self.close_popup()

    def on_update_tap(self, *a):
        self.btn_go.disabled = True
        self.btn_go.opacity = 0
        self.btn_later.text = "Cancel"
        self.pop_bar.height = 30
        self.pop_label.text = "Starting download..."
        self.run(self.download_update)

    def progress(self, got, total):
        pct = got * 100 // total if total else 0
        left = max(total - got, 0)
        text = "%d%% done\n%s of %s downloaded\n%s remaining" % (
            pct, mb(got), mb(total), mb(left))

        def f():
            if self.popup:
                self.pop_bar.value = pct
                self.pop_label.text = text
        self.ui(f)

    def download_update(self):
        self.cancel = False
        dest = os.path.join(os.path.dirname(save_dir()), "update.apk")
        req = urllib.request.Request(self.update_url,
                                     headers={"User-Agent": "GopalSend"})
        last = -1
        with urllib.request.urlopen(req, timeout=20) as r, open(dest, "wb") as f:
            total = int(r.headers.get("Content-Length") or self.update_size or 0)
            got = 0
            while not self.cancel:
                d = r.read(65536)
                if not d:
                    break
                f.write(d)
                got += len(d)
                pct = got * 100 // total if total else 0
                if pct != last:
                    last = pct
                    self.progress(got, total)
        if self.cancel:
            try:
                os.remove(dest)
            except Exception:
                pass
            return
        self.ui(lambda: setattr(self.pop_label, "text",
                                "Download complete.\nTap Install on the next screen."))
        self.install_apk(dest)
        self.ui(self.close_popup)

    def install_apk(self, path):
        try:
            from jnius import autoclass
            StrictMode = autoclass("android.os.StrictMode")
            VmBuilder = autoclass("android.os.StrictMode$VmPolicy$Builder")
            StrictMode.setVmPolicy(VmBuilder().build())
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            File = autoclass("java.io.File")
            ctx = autoclass("org.kivy.android.PythonActivity").mActivity
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.fromFile(File(path)),
                                  "application/vnd.android.package-archive")
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            ctx.startActivity(intent)
        except Exception as e:
            self.say("Install error: %s. Opening browser..." % e)
            try:
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                ctx = autoclass("org.kivy.android.PythonActivity").mActivity
                ctx.startActivity(Intent(Intent.ACTION_VIEW,
                                         Uri.parse(self.update_url)))
            except Exception:
                pass

    # ---------- transfer ----------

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


try:
    GopalSend().run()
except Exception:
    import traceback
    tb = traceback.format_exc()
    from kivy.uix.scrollview import ScrollView

    class Crash(App):
        def build(self):
            sv = ScrollView()
            lb = Label(text=tb, size_hint_y=None, font_size='11sp',
                       halign='left', valign='top')
            lb.bind(width=lambda *a: setattr(lb, 'text_size', (lb.width - 20, None)))
            lb.bind(texture_size=lambda *a: setattr(lb, 'height', lb.texture_size[1]))
            sv.add_widget(lb)
            return sv

    Crash().run()
