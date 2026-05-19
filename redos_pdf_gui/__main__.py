"""Точка входа: из каталога redos-pdf-gui выполнить `python3 -m redos_pdf_gui` или `python3 main.py`."""

import sys

from PySide6.QtWidgets import QApplication

from redos_pdf_gui.main_window import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    win = MainWindow()
    for arg in sys.argv[1:]:
        if arg.lower().endswith(".pdf"):
            win.open_pdf_path(arg)
            break
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
