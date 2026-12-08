import socket, os, struct, threading, json, urllib.request
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.progressbar import ProgressBar
from kivy.clock import Clock

PORT = 5000
VERSION = "0.1"
REPO = "gopuchauhan811-tech/gopalsend"
SAVE_DIR = "/storage/emulated/0/Download/GopalSend"


class GopalSend(App):
    title = "गोपाल सेंड"

    def build(self):
        box = BoxLayout(orientation="vertical", padding=20, spacing=15)
        self.bar = ProgressBar(max=100, value=0, size_hint_y=None, height=30)
        self.bar_label = Label(text="", size_hint_y=None, height=50)
        self.status = Label(text="गोपाल सेंड", font_size=22)
        self.ip = TextInput(hint_text="पाने वाले का IP", multiline=False,
                            size_hint_y=None, height=100)
        self.path = TextInput(hint_text="भेजने वाली फ़ाइल का पूरा पाथ",
                              multiline=False, size_hint_y=None, height=100)
        send = Button(text="भेजें", size_hint_y=None, height=120)
        recv = Button(text="पाएँ", size_hint_y=None, height=120)
        send.bind(on_press=lambda x: threading.Thread(
            target=self.send_file, daemon=True).start())
        recv.bind(on_press=lambda x: threading.Thread(
            target=self.receive_file, daemon=True).start())
        self.bar_box = BoxLayout(orientation="vertical", size_hint_y=None, height=0)
        self.bar_box.add_widget(self.bar_label)
        self.bar_box.add_widget(self.bar)
        for w in (self.bar_box, self.status, self.ip, self.path, send, recv):
            box.add_widget(w)
        return box

    def on_start(self):
        threading.Thread(target=self.check_update, daemon=True).start()

    def say(self, text):
        Clock.schedule_once(lambda dt: setattr(self.status, "text", text))

    def show_bar(self, text, value):
        def f(dt):
            self.bar_box.height = 80
            self.bar_label.text = text
            self.bar.value = value
        Clock.schedule_once(f)

    def hide_bar(self):
        def f(dt):
            self.bar_box.height = 0
            self.bar_label.text = ""
        Clock.schedule_once(f)

    def check_update(self):
        try:
            url = f"https://api.github.com/repos/{REPO}/releases/latest"
            req = urllib.request.Request(url, headers={"User-Agent": "GopalSend"})
            data = json.loads(urllib.request.urlopen(req, timeout=10).read())
            latest = data["tag_name"].lstrip("v")
            if latest == VERSION:
                return
            apk = next(a for a in data["assets"] if a["name"].endswith(".apk"))
            self.show_bar(f"नया अपडेट {latest} मिला, डाउनलोड हो रहा है...", 0)
            self.download_apk(apk["browser_download_url"])
        except Exception:
            pass

    def download_apk(self, url):
        try:
            dest = os.path.join(self.user_data_dir, "update.apk")
            r = urllib.request.urlopen(url, timeout=30)
            total = int(r.headers.get("Content-Length", 0))
            got = 0
            with open(dest, "wb") as f:
                while True:
                    d = r.read(65536)
                    if not d:
                        break
                    f.write(d)
                    got += len(d)
                    pct = got * 100 // max(total, 1)
                    self.show_bar(f"अपडेट डाउनलोड: {pct}%", pct)
            self.show_bar("डाउनलोड पूरा, इंस्टॉल खुल रहा है...", 100)
            self.install_apk(dest)
        except Exception as e:
            self.hide_bar()
            self.say(f"अपडेट गड़बड़ी: {e}")

    def install_apk(self, path):
        from jnius import autoclass
        from android import activity
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        File = autoclass("java.io.File")
        FileProvider = autoclass("androidx.core.content.FileProvider")
        ctx = PythonActivity.mActivity
        uri = FileProvider.getUriForFile(
            ctx, ctx.getPackageName() + ".fileprovider", File(path))
        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(uri, "application/vnd.android.package-archive")
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        ctx.startActivity(intent)

    def send_file(self):
        try:
            path = self.path.text.strip()
            size = os.path.getsize(path)
            s = socket.socket()
            s.connect((self.ip.text.strip(), PORT))
            s.sendall(os.path.basename(path).ljust(256).encode())
            s.sendall(struct.pack("!Q", size))
            sent = 0
            with open(path, "rb") as f:
                while (d := f.read(65536)):
                    s.sendall(d)
                    sent += len(d)
                    self.say(f"भेज रहे हैं: {sent*100//max(size,1)}%")
            s.close()
            self.say("भेज दिया")
        except Exception as e:
            self.say(f"गड़बड़ी: {e}")

    def receive_file(self):
        try:
            self.say("इंतज़ार... पोर्ट 5000")
            srv = socket.socket()
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", PORT))
            srv.listen(1)
            conn, _ = srv.accept()
            name = conn.recv(256).decode().strip()
            size = struct.unpack("!Q", conn.recv(8))[0]
            os.makedirs(SAVE_DIR, exist_ok=True)
            got = 0
            with open(os.path.join(SAVE_DIR, name), "wb") as f:
                while got < size:
                    d = conn.recv(65536)
                    if not d:
                        break
                    f.write(d)
                    got += len(d)
                    self.say(f"मिल रहा है: {got*100//max(size,1)}%")
            conn.close()
            srv.close()
            self.say("मिल गया: Download/GopalSend")
        except Exception as e:
            self.say(f"गड़बड़ी: {e}")


GopalSend().run()
