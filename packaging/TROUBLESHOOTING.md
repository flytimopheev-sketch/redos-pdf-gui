# PDFtool не запускается после установки RPM

## Имя команды

В терминале:

```bash
redos-pdf-gui
# или (с 0.3.1)
pdftool
```

Ярлык в меню тоже вызывает `redos-pdf-gui`.

## Диагностика (скопируйте вывод)

```bash
which redos-pdf-gui pdftool
rpm -ql redos-pdf-gui | head -20
PDFTOOL_DEBUG=1 redos-pdf-gui
```

Если окно не появляется, но ошибок нет — проверьте графическую сессию (запуск из SSH без DISPLAY не сработает).

## Частые причины

### 1. Qt platform plugin «xcb»

Сообщение: `Could not load the Qt platform plugin "xcb"`.

```bash
sudo dnf install libxcb libX11 libxkbcommon xcb-util-cursor mesa-libGL
```

Пересобранный RPM **0.3.1+** выставляет `QT_PLUGIN_PATH` и `LD_LIBRARY_PATH` для bundled PySide6.

### 2. Нет модуля Python

```bash
export PYTHONPATH=/opt/redos-pdf-gui/app:/opt/redos-pdf-gui/vendor
python3 -c "import PySide6, fitz, PIL, redos_pdf_gui; print('ok')"
```

### 3. Запуск вручную с теми же переменными

```bash
export PYTHONPATH=/opt/redos-pdf-gui/app:/opt/redos-pdf-gui/vendor
export QT_PLUGIN_PATH=/opt/redos-pdf-gui/vendor/PySide6/Qt/plugins
export LD_LIBRARY_PATH=/opt/redos-pdf-gui/vendor/PySide6/Qt/lib
python3 -m redos_pdf_gui
```

Пришлите полный текст ошибки из терминала — по нему можно точечно поправить spec/лаунчер.
