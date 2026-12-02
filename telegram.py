import csv
import io

import requests
from PyQt6.QtCore import QThread, pyqtSignal

API = "https://api.telegram.org/bot"
MAX_LENGTH = 4000
MAX_LINES = 200


def check_answer(response):
    data = response.json()
    if not data["ok"]:
        raise Exception(data["description"])


def send_text(token, chat_id, text):
    response = requests.post(
        API + token + "/sendMessage",
        data={"chat_id": chat_id, "text": text},
        timeout=15,
    )
    check_answer(response)


def send_csv(token, chat_id, name, url, items):
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow(["Значение", "Ссылка"])
    for item in items:
        writer.writerow([item["value"], item["link"]])
    content = buffer.getvalue().encode("utf-8-sig")
    response = requests.post(
        API + token + "/sendDocument",
        data={"chat_id": chat_id, "caption": name + "\n" + url},
        files={"document": ("result.csv", content)},
        timeout=30,
    )
    check_answer(response)


def build_messages(name, url, items):
    messages = []
    current = name + "\n" + url + "\n"
    for item in items:
        line = item["value"].replace("\n", " ")
        if item["link"] != "":
            if line == "":
                line = item["link"]
            else:
                line = line + " — " + item["link"]
        line = line[:MAX_LENGTH]
        if len(current) + len(line) + 1 > MAX_LENGTH:
            messages.append(current)
            current = line
        else:
            current = current + "\n" + line
    messages.append(current)
    return messages


class SendThread(QThread):
    done = pyqtSignal(str)

    def __init__(self, token, chat_id, name, url, items):
        super().__init__()
        self.token = token
        self.chat_id = chat_id
        self.name = name
        self.url = url
        self.items = items

    def run(self):
        try:
            if len(self.items) > MAX_LINES:
                send_csv(self.token, self.chat_id, self.name, self.url, self.items)
            else:
                for message in build_messages(self.name, self.url, self.items):
                    send_text(self.token, self.chat_id, message)
            self.done.emit("")
        except requests.exceptions.RequestException:
            self.done.emit("Не удалось связаться с Telegram. Проверьте интернет.")
        except Exception as error:
            self.done.emit(str(error))
