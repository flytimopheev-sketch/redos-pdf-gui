"""Точка входа: `redos-pdf-gui` / `pdftool` или `python3 -m redos_pdf_gui`."""

import sys
import traceback


def main() -> None:
    try:
        from PySide6.QtWidgets import QApplication

        from redos_pdf_gui.main_window import MainWindow
    except Exception:
        traceback.print_exc(file=sys.stderr)
        print(
            "\nPDFtool: ошибка запуска. Попробуйте в терминале:\n"
            "  PDFTOOL_DEBUG=1 redos-pdf-gui\n"
            "или установите: libxcb libX11 libxkbcommon xcb-util-cursor",
            file=sys.stderr,
        )
        raise SystemExit(1) from None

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
