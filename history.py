from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QVBoxLayout, QListWidget, QTableWidget,
    QTableWidgetItem, QPushButton, QHeaderView, QMessageBox,
)

import database


class HistoryDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("История")
        self.resize(800, 500)
        self.tasks = []
        self.chosen = None

        self.task_list = QListWidget()
        self.table = QTableWidget()
        self.table.setColumnCount(2)
        self.table.setHorizontalHeaderLabels(["Значение", "Ссылка"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.repeat_button = QPushButton("Повторить сбор")
        self.delete_button = QPushButton("Удалить")

        buttons = QHBoxLayout()
        buttons.addWidget(self.repeat_button)
        buttons.addWidget(self.delete_button)

        right = QVBoxLayout()
        right.addWidget(self.table)
        right.addLayout(buttons)

        layout = QHBoxLayout()
        layout.addWidget(self.task_list, 1)
        layout.addLayout(right, 2)
        self.setLayout(layout)

        self.task_list.currentRowChanged.connect(self.task_selected)
        self.repeat_button.clicked.connect(self.repeat)
        self.delete_button.clicked.connect(self.delete)

        self.load_tasks()

    def load_tasks(self):
        self.tasks = database.get_tasks()
        self.task_list.clear()
        for task in self.tasks:
            self.task_list.addItem(task[1] + "  (" + task[4] + ")")

    def task_selected(self, row):
        self.table.setRowCount(0)
        if row < 0:
            return
        items = database.get_items(self.tasks[row][0])
        self.table.setRowCount(len(items))
        for i in range(len(items)):
            self.table.setItem(i, 0, QTableWidgetItem(items[i]["value"]))
            self.table.setItem(i, 1, QTableWidgetItem(items[i]["link"]))

    def repeat(self):
        row = self.task_list.currentRow()
        if row < 0:
            return
        self.chosen = self.tasks[row]
        self.accept()

    def delete(self):
        row = self.task_list.currentRow()
        if row < 0:
            return
        answer = QMessageBox.question(self, "Удаление", "Удалить этот сбор?")
        if answer != QMessageBox.StandardButton.Yes:
            return
        database.delete_task(self.tasks[row][0])
        self.load_tasks()
