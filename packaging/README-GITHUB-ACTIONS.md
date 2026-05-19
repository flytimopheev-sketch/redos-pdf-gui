# Сборка RPM в GitHub Actions (готовый .rpm без локального Docker)

Репозиторий с этим workflow после push в ветку `main` (или вручную **Actions → Build RPM → Run workflow**) создаёт артефакт **`redos-pdf-gui-rpm`** с файлами:

- `RPMS/noarch/redos-pdf-gui-*.rpm`
- при желании SRPM в `SRPMS/`

## Как скачать

1. Откройте вкладку **Actions** на GitHub.
2. Выберите последний успешный **Build RPM**.
3. Внизу страницы — **Artifacts** → скачайте архив, распакуйте, установите:

   ```bash
   sudo dnf install ./redos-pdf-gui-*.rpm
   ```

На РЕД ОС при необходимости поправьте имена зависимостей в `packaging/redos-pdf-gui.spec` (`Requires:`), пересоберите через Actions.

## Почему не «один файл здесь в чате»

Бинарный RPM в Cursor не прикрепляется к ответу как готовая загрузка с сервера агента; надёжный вариант — **артефакт CI** или сборка у вас на Linux (`./packaging/build-rpm.sh`).
