import os, traceback, runpy
d = os.path.dirname(os.path.abspath(__file__))
try:
    runpy.run_path(os.path.join(d, "gs_main.py"), run_name="__main__")
except Exception:
    tb = traceback.format_exc()
    from kivy.app import App
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.label import Label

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
