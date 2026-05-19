#!/usr/bin/env python3
"""Запуск приложения без «python -m …» (удобно на РЕД ОС).

Запускайте из каталога redos-pdf-gui:
    python3 main.py

Не используйте имя модуля с точкой в начале (-m ./pkg) — Python выдаст
«Relative module names not supported».
"""

from redos_pdf_gui.__main__ import main

if __name__ == "__main__":
    main()
