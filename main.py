from kivy.app import App
from kivy.uix.label import Label

class T(App):
    def build(self):
        return Label(text="HELLO OK", font_size="30sp")

T().run()
