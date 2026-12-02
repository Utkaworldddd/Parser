import sys

from PyQt6.QtWidgets import QApplication

import database
from window import MainWindow


database.init()
app = QApplication(sys.argv)
window = MainWindow()
window.show()
sys.exit(app.exec())
