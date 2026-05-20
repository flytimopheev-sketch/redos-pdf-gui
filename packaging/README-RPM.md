# Сборка RPM (РЕД ОС / Fedora / RHEL-совместимые)

## Зависимости для сборки

```bash
sudo dnf install -y dnf-plugins-core
sudo dnf config-manager --enable crb || true   # Rocky / Alma / RHEL: часто здесь python3-wheel
sudo dnf install rpm-build rsync python3-devel python3-pip python3-setuptools
# Если «dnf install python3-wheel» недоступен:
python3 -m pip install --user wheel
```

## Сборка одной командой

Из каталога **`redos-pdf-gui`** на машине с Linux:

```bash
chmod +x packaging/build-rpm.sh
./packaging/build-rpm.sh
```

Появятся файлы в **`rpmroot/RPMS/noarch/`** и **`rpmroot/SRPMS/`**.

## Установка

```bash
sudo dnf install ./rpmroot/RPMS/noarch/redos-pdf-gui-*.rpm
```

После установки в меню появится ярлык **«РЕД ОС PDF»** (категории Office / Graphics). Запуск из терминала: `redos-pdf-gui`.

## Если `dnf` ругается на зависимости

В spec указано:

- `python3-pyside6`
- `python3-pymupdf`

Уточните имена в вашей версии РЕД ОС:

```bash
dnf search pyside pymupdf
```

и поправьте строки `Requires:` в `packaging/redos-pdf-gui.spec`, затем пересоберите.

## Классический `rpmbuild` в домашнем каталоге

Скопируйте `Source0` в `~/rpmbuild/SOURCES/`, spec — в `~/rpmbuild/SPECS/`, затем:

```bash
rpmbuild -ba ~/rpmbuild/SPECS/redos-pdf-gui.spec
```

Архив `redos-pdf-gui-<версия>.tar.gz` должен распаковываться в каталог **`redos-pdf-gui-<версия>/`** (так делает `packaging/build-rpm.sh`).
