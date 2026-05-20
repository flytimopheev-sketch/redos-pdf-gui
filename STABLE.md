# Стабильная база (зафиксированная версия)

Эта точка проверена: **RPM из GitHub Actions ставится на РЕД ОС офлайн**, приложение запускается.

## Git

| Поле | Значение |
|------|----------|
| Базовый коммит | `0c0269e` — `fix(rpm): disable auto requires/provides for bundled wheels` |
| Тег | `v0.1.0-stable` (создайте локально: `git tag -a v0.1.0-stable -m "Stable: bundled RPM, offline install"` и `git push origin v0.1.0-stable`) |

## Сборка RPM (кратко)

- **Bundled**: `PySide6` и `pymupdf` в `%build` → `vendor/`, установка в `/opt/redos-pdf-gui/`.
- Удалён `vendor/PySide6/scripts` (shebang / `brp-mangle-shebangs`).
- **`AutoReqProv: no`** — без автогенерации Requires по ELF внутри wheels (иначе `dnf` требует недоступные Qt/ffmpeg-пакеты).
- **Архитектура**: `x86_64`, RPM в `RPMS/x86_64/`.

## Установка на целевой машине

```bash
sudo dnf install ./RPMS/x86_64/redos-pdf-gui-*.rpm
```

Дальнейшие улучшения — поверх этой базы; при крупных изменениях в packaging обновляйте этот файл и тег.
