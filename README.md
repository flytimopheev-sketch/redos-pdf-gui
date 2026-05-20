# РЕД ОС PDF GUI

Десктоп-приложение на **Python 3 + PySide6 (Qt)** для типовых операций с PDF: разделение, поворот, удаление и извлечение страниц, изменение порядка, экспорт в изображения, сборка из изображений, OCR через **ocrmypdf**, копированое упорядочивание PDF в каталоге.

## Установка RPM (РЕД ОС)

### Вариант A — готовый `.rpm` из GitHub Actions

1. Создайте репозиторий на GitHub и загрузите этот каталог (см. **`packaging/GITHUB-SETUP.md`**).
2. После `git push` откройте **Actions** → **Build RPM** (или **Run workflow** вручную).
3. Скачайте артефакт **`redos-pdf-gui-rpm`**, на РЕД ОС:  
   `sudo dnf install ./RPMS/x86_64/redos-pdf-gui-*.rpm`  
   (bundled PySide6/PyMuPDF, см. **`STABLE.md`** — зафиксированная рабочая база.)

Локально в репозитории уже есть коммит и workflow `.github/workflows/build-rpm.yml` (сборка в Rocky Linux 9).

### Вариант B — без RPM, под root (из исходников, **без PyPI**)

Скрипт **по умолчанию не вызывает `pip`**: каталог `redos_pdf_gui` копируется в `site-packages` под выбранный префикс, создаётся лаунчер `redos-pdf-gui`. Нужны только RPM **python3-pyside6** и **python3-pymupdf** (через `dnf` или локальный репозиторий РЕД ОС).

```bash
sudo bash packaging/install-from-source-root.sh
```

Если `dnf` не нужен: `SKIP_DNF=1 sudo bash packaging/install-from-source-root.sh`

Установка через **`pip`** (нужен рабочий PyPI): `USE_PIP=1 sudo bash packaging/install-from-source-root.sh`

Появится команда **`redos-pdf-gui`** и ярлык в меню (префикс по умолчанию **`/usr/local`**).

### Вариант C — сборка RPM у себя на Linux

См. **`packaging/README-RPM.md`** и `./packaging/build-rpm.sh` (нужны `docker` с запущенным движком или Linux с `rpmbuild`).

## Запуск из исходников (РЕД ОС / Linux)

Каталог проекта должен быть **текущим** (`redos-pdf-gui`, внутри него лежит папка пакета `redos_pdf_gui/`).

```bash
cd redos-pdf-gui
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 main.py
```

Альтернатива (только без `./` и без ведущей точки в имени модуля):

```bash
cd redos-pdf-gui
python3 -m redos_pdf_gui
```

**Ошибка `Relative module names not supported`** — обычно из‑за команды вроде `python3 -m ./redos_pdf_gui` или `python3 -m .redos_pdf_gui`. Уберите `./` и точку: используйте `python3 main.py` или `python3 -m redos_pdf_gui` из каталога `redos-pdf-gui`.

Если запускаете из родительского каталога (`cd ..`), пакет не найдётся — сначала `cd redos-pdf-gui`.

Опционально для OCR:

```bash
# пример для дистрибутивов на базе RPM
sudo dnf install tesseract tesseract-langpack-rus tesseract-langpack-eng ocrmypdf
```

## Разработка

В Cursor используйте агентов и skill из `.cursor/agents/` и `.cursor/skills/redos-pdf-gui/`, план — `PLAN.md`.

Тесты:

```bash
pip install pytest
pytest tests/
```
