import json

from PyQt6.QtCore import QUrl, QTimer, Qt
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QSplitter, QLabel, QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QCheckBox,
)

import database
import telegram
from browser import Browser
from history import HistoryDialog
from settings import SettingsDialog


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Parser")
        self.resize(1300, 800)

        self.items = []
        self.selector = ""
        self.page_url = ""
        self.picking = False
        self.repeat_selector = ""
        self.send_thread = None
        self.more_selector = ""
        self.loading = False
        self.clicks = 0
        self.misses = 0
        self.same = 0
        self.last_height = 0

        self.back_button = QPushButton("Назад")
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("Введите адрес сайта")
        self.open_button = QPushButton("Открыть")
        self.pick_button = QPushButton("Выбрать элемент")
        self.history_button = QPushButton("История")
        self.settings_button = QPushButton("Настройки")

        top = QHBoxLayout()
        top.addWidget(self.back_button)
        top.addWidget(self.url_input)
        top.addWidget(self.open_button)
        top.addWidget(self.pick_button)
        top.addWidget(self.history_button)
        top.addWidget(self.settings_button)

        self.browser = Browser()

        self.count_label = QLabel("Ничего не выбрано")
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Значение", "Ссылка"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Название сбора")
        self.save_button = QPushButton("Сохранить")
        self.send_button = QPushButton("Отправить в Telegram")

        self.wider_button = QPushButton("+ Шире")
        self.wider_button.setToolTip("Выбрать блок, в котором лежит элемент")
        self.narrower_button = QPushButton("− Уже")
        self.narrower_button.setToolTip("Вернуться к вложенному элементу")

        level = QHBoxLayout()
        level.addWidget(self.wider_button)
        level.addWidget(self.narrower_button)

        self.loose_check = QCheckBox("Нестрогий поиск")
        self.loose_check.setToolTip("Искать только по основному классу элемента, без учёта родителя")

        self.more_button = QPushButton("Указать кнопку «ещё»")
        self.more_button.setToolTip("Кликните на странице по кнопке, которая подгружает следующие товары")
        self.load_button = QPushButton("Загрузить всё")
        self.load_button.setEnabled(False)

        more = QHBoxLayout()
        more.addWidget(self.more_button)
        more.addWidget(self.load_button)

        self.load_timer = QTimer()
        self.load_timer.setSingleShot(True)
        self.load_timer.setInterval(2000)

        side = QVBoxLayout()
        side.addWidget(self.count_label)
        side.addLayout(level)
        side.addWidget(self.loose_check)
        side.addLayout(more)
        side.addWidget(self.table)
        side.addWidget(self.name_input)
        side.addWidget(self.save_button)
        side.addWidget(self.send_button)
        side_widget = QWidget()
        side_widget.setLayout(side)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.browser)
        splitter.addWidget(side_widget)
        splitter.setSizes([900, 400])

        layout = QVBoxLayout()
        layout.addLayout(top)
        layout.addWidget(splitter)

        central = QWidget()
        central.setLayout(layout)
        self.setCentralWidget(central)

        self.open_button.clicked.connect(self.open_url)
        self.url_input.returnPressed.connect(self.open_url)
        self.back_button.clicked.connect(self.browser.back)
        self.pick_button.clicked.connect(self.toggle_pick)
        self.wider_button.clicked.connect(self.browser.wider)
        self.narrower_button.clicked.connect(self.browser.narrower)
        self.loose_check.toggled.connect(self.browser.set_loose)
        self.more_button.clicked.connect(self.pick_more)
        self.load_button.clicked.connect(self.toggle_load)
        self.load_timer.timeout.connect(self.load_step)
        self.history_button.clicked.connect(self.open_history)
        self.settings_button.clicked.connect(self.open_settings)
        self.save_button.clicked.connect(self.save)
        self.send_button.clicked.connect(self.send)
        self.browser.urlChanged.connect(self.url_changed)
        self.browser.loadFinished.connect(self.page_loaded)
        self.browser.bridge.received.connect(self.element_picked)

    def open_url(self):
        text = self.url_input.text().strip()
        if text == "":
            return
        if not text.startswith("http://") and not text.startswith("https://"):
            text = "https://" + text
        self.browser.setUrl(QUrl(text))

    def url_changed(self, url):
        self.url_input.setText(url.toString())

    def page_loaded(self, ok):
        self.picking = False
        self.pick_button.setText("Выбрать элемент")
        if self.loading:
            self.loading = False
            self.load_timer.stop()
            self.load_button.setText("Загрузить всё")
        if not ok:
            self.repeat_selector = ""
            return
        if self.repeat_selector != "":
            QTimer.singleShot(1500, self.repeat_collect)

    def toggle_pick(self):
        if self.picking:
            self.browser.stop_pick()
            self.picking = False
            self.pick_button.setText("Выбрать элемент")
        else:
            self.browser.start_pick()
            self.picking = True
            self.pick_button.setText("Отмена")

    def pick_more(self):
        self.browser.start_pick_more()
        self.picking = True
        self.pick_button.setText("Отмена")

    def toggle_load(self):
        if self.loading:
            self.finish_load()
            return
        self.loading = True
        self.clicks = 0
        self.misses = 0
        self.same = 0
        self.last_height = 0
        self.load_button.setText("Стоп")
        self.load_step()

    def load_step(self):
        if not self.loading:
            return
        self.browser.click_more(self.more_selector, self.load_clicked)

    def load_clicked(self, height):
        if not self.loading:
            return
        if height is None or height < 0:
            self.misses = self.misses + 1
            if self.misses >= 2:
                self.finish_load()
                return
        else:
            self.misses = 0
            self.clicks = self.clicks + 1
            if height == self.last_height:
                self.same = self.same + 1
            else:
                self.same = 0
            self.last_height = height
            self.count_label.setText("Загрузка, нажатий: " + str(self.clicks))
            if self.same >= 3 or self.clicks >= 100:
                self.finish_load()
                return
        self.load_timer.start()

    def finish_load(self):
        self.loading = False
        self.load_timer.stop()
        self.load_button.setText("Загрузить всё")
        self.count_label.setText("Загрузка закончена, нажатий: " + str(self.clicks))
        if self.selector != "":
            self.browser.collect(self.selector, self.repeat_done)
            self.browser.mark(self.selector)

    def element_picked(self, text):
        data = json.loads(text)
        self.picking = False
        self.pick_button.setText("Выбрать элемент")
        if "more" in data:
            self.more_selector = data["more"]
            self.load_button.setEnabled(True)
            self.count_label.setText("Кнопка «ещё» выбрана")
            return
        self.selector = data["selector"]
        self.page_url = self.browser.url().toString()
        self.show_items(data["items"])
        if data["other"] != len(self.items):
            if self.loose_check.isChecked():
                hint = "строго: " + str(data["other"])
            else:
                hint = "нестрого: " + str(data["other"])
            self.count_label.setText("Найдено: " + str(len(self.items)) + " (" + hint + ")")

    def show_items(self, items):
        self.items = items
        self.count_label.setText("Найдено: " + str(len(items)))
        self.table.setRowCount(len(items))
        for i in range(len(items)):
            self.table.setItem(i, 0, QTableWidgetItem(items[i]["value"]))
            self.table.setItem(i, 1, QTableWidgetItem(items[i]["link"]))

    def repeat_collect(self):
        selector = self.repeat_selector
        self.repeat_selector = ""
        self.selector = selector
        self.page_url = self.browser.url().toString()
        self.browser.collect(selector, self.repeat_done)
        self.browser.mark(selector)

    def repeat_done(self, text):
        if not text:
            self.show_items([])
            return
        self.show_items(json.loads(text))

    def save(self):
        if len(self.items) == 0:
            QMessageBox.warning(self, "Сохранение", "Сначала выберите элемент на странице.")
            return
        name = self.name_input.text().strip()
        if name == "":
            QMessageBox.warning(self, "Сохранение", "Введите название сбора.")
            return
        database.save_task(name, self.page_url, self.selector, self.items)
        QMessageBox.information(self, "Сохранение", "Сохранено: " + str(len(self.items)))

    def send(self):
        if len(self.items) == 0:
            QMessageBox.warning(self, "Telegram", "Сначала выберите элемент на странице.")
            return
        token = database.get_setting("token")
        chat_id = database.get_setting("chat_id")
        if token == "" or chat_id == "":
            QMessageBox.warning(self, "Telegram", "Укажите токен бота и Chat ID в настройках.")
            return
        name = self.name_input.text().strip()
        if name == "":
            name = "Без названия"
        self.send_button.setEnabled(False)
        self.send_button.setText("Отправка...")
        self.send_thread = telegram.SendThread(token, chat_id, name, self.page_url, self.items)
        self.send_thread.done.connect(self.send_done)
        self.send_thread.start()

    def send_done(self, error):
        self.send_button.setEnabled(True)
        self.send_button.setText("Отправить в Telegram")
        if error == "":
            QMessageBox.information(self, "Telegram", "Отправлено.")
        else:
            QMessageBox.warning(self, "Telegram", "Ошибка: " + error)

    def open_settings(self):
        dialog = SettingsDialog(self)
        dialog.exec()

    def open_history(self):
        dialog = HistoryDialog(self)
        dialog.exec()
        if dialog.chosen is None:
            return
        task = dialog.chosen
        self.name_input.setText(task[1])
        self.repeat_selector = task[3]
        self.browser.setUrl(QUrl(task[2]))
