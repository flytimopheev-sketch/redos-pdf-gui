%global debug_package %{nil}

Name:           redos-pdf-gui
Version:        0.1.0
Release:        1%{?dist}
Summary:        Графический инструмент для операций с PDF

License:        MIT
# Укажите свой URL при публикации
URL:            https://local/redos-pdf-gui
Source0:        %{name}-%{version}.tar.gz

BuildArch:      x86_64
# Мы вшиваем Python wheels (PySide6/PyMuPDF) в /opt. Для них RPM-сканер ELF
# генерирует огромный список Requires на системные библиотеки (Qt6/ffmpeg/etc),
# которые на целевой офлайн РЕД ОС могут отсутствовать как пакеты-provides.
# Отключаем автогенерацию Requires/Provides и задаём зависимости вручную.
AutoReqProv:    no

BuildRequires:  python3-devel
BuildRequires:  python3-pip

Requires:       python3 >= 3.9
Requires:       hicolor-icon-theme

# Опционально для OCR в приложении (отдельно от RPM приложения)
Suggests:       ocrmypdf
Suggests:       tesseract
Suggests:       tesseract-langpack-rus
Suggests:       tesseract-langpack-eng

%description
Приложение на Qt6 (PySide6) и PyMuPDF для РЕД ОС: разделение PDF по страницам
и диапазонам, поворот и удаление страниц, изменение порядка, извлечение в новый
файл, экспорт страниц в изображения, сборка PDF из изображений, OCR через
внешнюю утилиту ocrmypdf (пакеты ocrmypdf и tesseract ставятся отдельно).

PySide6 и PyMuPDF встраиваются в пакет на этапе сборки, поэтому для офлайн-установки
не требуются отдельные python3-pyside6 / python3-pymupdf из системных репозиториев.

После установки: ярлык «РЕД ОС PDF» в меню офиса / графики, команда %{_bindir}/redos-pdf-gui.

%prep
%autosetup -p1 -n %{name}-%{version}

%build
# Вендорим Python-зависимости в пакет для офлайн-установки на целевой системе.
%{__python3} -m pip install --upgrade pip
%{__python3} -m pip install --no-cache-dir --only-binary=:all: \
  --target vendor \
  PySide6 pymupdf
# dev-утилиты PySide6 не нужны в runtime и ломают brp-mangle-shebangs
rm -rf vendor/PySide6/scripts

%install
install -d %{buildroot}/opt/redos-pdf-gui/app
cp -a redos_pdf_gui %{buildroot}/opt/redos-pdf-gui/app/

install -d %{buildroot}/opt/redos-pdf-gui/vendor
cp -a vendor/* %{buildroot}/opt/redos-pdf-gui/vendor/

install -d %{buildroot}%{_bindir}
cat > %{buildroot}%{_bindir}/redos-pdf-gui <<'EOF'
#!/usr/bin/sh
export PYTHONPATH="/opt/redos-pdf-gui/app:/opt/redos-pdf-gui/vendor${PYTHONPATH:+:$PYTHONPATH}"
exec /usr/bin/python3 -m redos_pdf_gui "$@"
EOF
chmod 0755 %{buildroot}%{_bindir}/redos-pdf-gui

install -Dpm0644 packaging/icons/redos-pdf-gui.svg \
  %{buildroot}%{_datadir}/icons/hicolor/scalable/apps/redos-pdf-gui.svg
install -Dpm0644 packaging/redos-pdf-gui.desktop \
  %{buildroot}%{_datadir}/applications/redos-pdf-gui.desktop

%post
if [ -x %{_bindir}/gtk-update-icon-cache ]; then
  %{_bindir}/gtk-update-icon-cache -f %{_datadir}/icons/hicolor &>/dev/null || :
fi

%postun
if [ -x %{_bindir}/gtk-update-icon-cache ]; then
  %{_bindir}/gtk-update-icon-cache -f %{_datadir}/icons/hicolor &>/dev/null || :
fi

%files
%license LICENSE
%doc README.md PLAN.md
%{_bindir}/redos-pdf-gui
/opt/redos-pdf-gui/
%{_datadir}/applications/redos-pdf-gui.desktop
%{_datadir}/icons/hicolor/scalable/apps/redos-pdf-gui.svg

%changelog
* Wed May 20 2026 redos-pdf-gui 0.1.0-1
- Первый пакет с ярлыком и иконкой
