import json
import os

from PyQt6.QtCore import QObject, QFile, QIODevice, pyqtSignal, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEngineScript
from PyQt6.QtWebEngineWidgets import QWebEngineView


class Bridge(QObject):
    received = pyqtSignal(str)

    @pyqtSlot(str)
    def send(self, text):
        self.received.emit(text)


class Browser(QWebEngineView):
    def __init__(self):
        super().__init__()
        self.loose = False
        self.bridge = Bridge()
        self.channel = QWebChannel()
        self.channel.registerObject("bridge", self.bridge)
        self.page().setWebChannel(self.channel)
        script = QWebEngineScript()
        script.setName("picker")
        script.setSourceCode(self.read_channel_script() + "\n" + self.read_picker_script())
        script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
        script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
        script.setRunsOnSubFrames(False)
        self.page().scripts().insert(script)
        self.loadFinished.connect(self.page_loaded)

    def read_channel_script(self):
        file = QFile(":/qtwebchannel/qwebchannel.js")
        file.open(QIODevice.OpenModeFlag.ReadOnly)
        text = bytes(file.readAll()).decode("utf-8")
        file.close()
        return text

    def read_picker_script(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "picker.js")
        file = open(path, "r", encoding="utf-8")
        text = file.read()
        file.close()
        return text

    def page_loaded(self, ok):
        self.set_loose(self.loose)

    def start_pick(self):
        self.page().runJavaScript("pickerStart()")

    def start_pick_more(self):
        self.page().runJavaScript("pickerStartMore()")

    def click_more(self, selector, callback):
        code = "pickerClickMore(" + json.dumps(selector) + ")"
        self.page().runJavaScript(code, callback)

    def stop_pick(self):
        self.page().runJavaScript("pickerStop()")

    def set_loose(self, flag):
        self.loose = flag
        if flag:
            self.page().runJavaScript("pickerSetLoose(true)")
        else:
            self.page().runJavaScript("pickerSetLoose(false)")

    def wider(self):
        self.page().runJavaScript("pickerWider()")

    def narrower(self):
        self.page().runJavaScript("pickerNarrower()")

    def collect(self, selector, callback):
        code = "pickerCollect(" + json.dumps(selector) + ")"
        self.page().runJavaScript(code, callback)

    def mark(self, selector):
        self.page().runJavaScript("pickerMark(" + json.dumps(selector) + ")")
