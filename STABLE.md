# Стабильная база (текущая рабочая версия)

Проверено на РЕД ОС: **RPM из GitHub Actions устанавливается офлайн**, приложение **PDFtool** запускается и работает.

## Текущая стабильная линия — v0.2.0

| Поле | Значение |
|------|----------|
| Версия приложения | **0.2.0** |
| Базовый коммит | `27edea1` — `feat: PDFtool UI, merge PDFs, remove OCR (v0.2.0)` |
| Тег | **`v0.2.0-stable`** |

```bash
git tag -a v0.2.0-stable -m "Stable: PDFtool, merge PDF, bundled RPM offline"
git push origin v0.2.0-stable
```

### Что входит в v0.2.0

- Брендинг **PDFtool**, упрощённый интерфейс (`theme.py`), новая иконка.
- **Объединение PDF** (несколько файлов → один).
- Без OCR.
- Те же правила RPM, что и в v0.1.0-stable (см. ниже).

## Установка RPM

```bash
sudo dnf install ./RPMS/x86_64/redos-pdf-gui-0.2.0-*.rpm
```

## Packaging (не менять без необходимости)

- **Bundled**: `PySide6` и `pymupdf` → `/opt/redos-pdf-gui/vendor/`.
- Удалён `vendor/PySide6/scripts` (shebang / `brp-mangle-shebangs`).
- **`AutoReqProv: no`** — иначе `dnf` тянет недоступные Qt/ffmpeg Provides.
- **Архитектура**: `x86_64`.

## Предыдущая стабильная точка — v0.1.0

| Поле | Значение |
|------|----------|
| Коммит | `0c0269e` |
| Тег | `v0.1.0-stable` |
| Примечание | Первая офлайн-RPM сборка; интерфейс «РЕД ОС PDF», был OCR. |

Дальнейшие улучшения — от ветки **main** после `v0.2.0-stable`; при новой «золотой» версии обновите этот файл и добавьте тег `v0.x.x-stable`.
