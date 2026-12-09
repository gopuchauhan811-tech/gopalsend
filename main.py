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
VERSION = "0.8"
REPO = "gopuchauhan811-tech/gopalsend"


def mb(n):
    return "%.1f MB" % (n / 1048576.0)


def vt(v):
    try:
        return tuple(int(x) for x in v.strip().lstrip("vV").split("."))
    except Exception:
        return (0,)


def crashlog(t):
    for p in ("/storage/emulated/0/Download/crash.txt",
              os.path.join(os.path.expanduser("~"), "crash.txt")):
        try:
            with open(p, "a") as f:
                f.write(t + "\n")
        except Exception:
            pass


def activity():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity


def save_dir():
    try:
        d = activity().getExternalFilesDir(None).getAbsolutePath()
    except Exception:
        d = os.path.expanduser("~")
    p = os.path.join(d, "received")
    os.makedirs(p, exist_ok=True)
    return p


def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "?"


class GopalSend(App):
    title = "Gopal Send"

    def build(self):
        try:
            return self.make_ui()
        except Exception:
            tb = traceback.format_exc()
            crashlog(tb)
            return TextInput(text=tb, readonly=True)

    def make_ui(self):
        self.update_url = None
        self.update_size = 0
        self.latest = ""
        self.popup = None
        self.cancel = False
        self.receiving = False
        box = BoxLayout(orientation="vertical", padding=20, spacing=12)
        self.status = Label(text="Gopal Send v" + VERSION, font_size=22,
                            halign="center")
        self.status.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
        self.ip = TextInput(hint_text="Receiver IP", multiline=False,
                            size_hint_y=None, height=100)
        self.path = TextInput(hint_text="Full path of file to send",
                              multiline=False, size_hint_y=None, height=100)
        send = Button(text="Send", size_hint_y=None, height=120)
        recv = Button(text="Receive", size_hint_y=None, height=120)
        chk = Button(text="Check for updates", size_hint_y=None, height=120)
        send.bind(on_press=lambda x: self.bg(self.send_file))
        recv.bind(on_press=lambda x: self.bg(self.receive_file))
        chk.bind(on_press=lambda x: self.bg(lambda: self.check_update(True)))
        for w in (self.status, self.ip, self.path, send, recv, chk):
            box.add_widget(w)
        return box

    def bg(self, fn):
        threading.Thread(target=self.safe(fn), daemon=True).start()

    def safe(self, fn):
        def w():
            try:
                fn()
            except Exception as e:
                crashlog(traceback.format_exc())
                self.say("Error: %s" % e)
        return w

    def on_pause(self):
        return True

    def on_resume(self):
        pass

    def on_start(self):
        try:
            from android.permissions import request_permissions
            request_permissions(["android.permission.READ_EXTERNAL_STORAGE"])
        except Exception:
            pass
        Clock.schedule_once(lambda dt: self.ask_all_files(), 3)
        self.bg(lambda: self.check_update(False))

    def ask_all_files(self):
        try:
            from jnius import autoclass
            if autoclass("android.os.Build$VERSION").SDK_INT < 30:
                return
            if autoclass("android.os.Environment").isExternalStorageManager():
                return
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            ctx = activity()
            ctx.startActivity(Intent(
                "android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION",
                Uri.parse("package:" + ctx.getPackageName())))
        except Exception:
            crashlog(traceback.format_exc())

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
            latest = data["tag_name"].lstrip("vV")
            if vt(latest) <= vt(VERSION):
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
        self.bg(self.download_update)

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
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(Uri.fromFile(File(path)),
                                  "application/vnd.android.package-archive")
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            activity().startActivity(intent)
        except Exception as e:
            self.say("Install error: %s. Opening browser..." % e)
            try:
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")
                activity().startActivity(Intent(Intent.ACTION_VIEW,
                                                Uri.parse(self.update_url)))
            except Exception:
                pass

    # ---------- transfer ----------

    def send_file(self):
        path = self.path.text.strip().strip('"')
        ip = self.ip.text.strip()
        if not ip or not path:
            self.say("Enter receiver IP and file path")
            return
        if not os.path.isfile(path):
            self.say("File not found: " + path)
            return
        size = os.path.getsize(path)
        name = os.path.basename(path).encode("utf-8")
        if len(name) > 256:
            ext = os.path.splitext(path)[1].encode("utf-8")[:20]
            name = name[:256 - len(ext)] + ext
        s = socket.socket()
        try:
            s.settimeout(15)
            s.connect((ip, PORT))
            s.settimeout(None)
            s.sendall(name.ljust(256))
            s.sendall(struct.pack("!Q", size))
            sent = 0
            last = -1
            with open(path, "rb") as f:
                while True:
                    d = f.read(65536)
                    if not d:
                        break
                    s.sendall(d)
                    sent += len(d)
                    pct = sent * 100 // max(size, 1)
                    if pct != last:
                        last = pct
                        self.say("Sending: %d%%" % pct)
        finally:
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
        if self.receiving:
            self.say("Already waiting on port %d" % PORT)
            return
        self.receiving = True
        srv = socket.socket()
        conn = None
        try:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", PORT))
            srv.listen(1)
            self.say("Waiting on %s : %d ..." % (local_ip(), PORT))
            conn, _ = srv.accept()
            raw = self.recv_exact(conn, 256).decode("utf-8", "ignore").strip()
            name = os.path.basename(raw) or "received.bin"
            size = struct.unpack("!Q", self.recv_exact(conn, 8))[0]
            base, ext = os.path.splitext(name)
            dest = os.path.join(save_dir(), name)
            i = 1
            while os.path.exists(dest):
                dest = os.path.join(save_dir(), "%s_%d%s" % (base, i, ext))
                i += 1
            got = 0
            last = -1
            with open(dest, "wb") as f:
                while got < size:
                    d = conn.recv(min(65536, size - got))
                    if not d:
                        break
                    f.write(d)
                    got += len(d)
                    pct = got * 100 // max(size, 1)
                    if pct != last:
                        last = pct
                        self.say("Receiving: %d%%" % pct)
            if got < size:
                self.say("Incomplete: %s of %s" % (mb(got), mb(size)))
            else:
                self.say("Saved: " + dest)
        finally:
            if conn:
                conn.close()
            srv.close()
            self.receiving = False


try:
    GopalSend().run()
except BaseException:
    crashlog(traceback.format_exc())
    raise
