from PyQt6.QtWidgets import QDialog, QFormLayout, QLineEdit, QPushButton

import database


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Настройки")
        self.resize(450, 120)

        self.token_input = QLineEdit()
        self.token_input.setText(database.get_setting("token"))
        self.chat_input = QLineEdit()
        self.chat_input.setText(database.get_setting("chat_id"))
        self.save_button = QPushButton("Сохранить")

        layout = QFormLayout()
        layout.addRow("Токен бота", self.token_input)
        layout.addRow("Chat ID", self.chat_input)
        layout.addRow(self.save_button)
        self.setLayout(layout)

        self.save_button.clicked.connect(self.save)

    def save(self):
        database.set_setting("token", self.token_input.text().strip())
        database.set_setting("chat_id", self.chat_input.text().strip())
        self.accept()
