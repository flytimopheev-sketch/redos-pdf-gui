%global debug_package %{nil}

Name:           redos-pdf-gui
Version:        0.3.1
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
# Минимум для Qt xcb на РЕД ОС (если dnf ругается — поставьте вручную libxcb, libX11, libxkbcommon)
Requires:       libxcb
Requires:       libX11
Requires:       libxkbcommon

%description
Приложение PDFtool на Qt6 (PySide6) и PyMuPDF: объединение PDF, разделение,
поворот и удаление страниц, улучшение яркости и контраста (предпросмотр),
извлечение, конвертация изображений и упорядочивание файлов в каталоге.

PySide6 и PyMuPDF встраиваются в пакет на этапе сборки, поэтому для офлайн-установки
не требуются отдельные python3-pyside6 / python3-pymupdf из системных репозиториев.

После установки: ярлык PDFtool в меню, команда %{_bindir}/redos-pdf-gui.

%prep
%autosetup -p1 -n %{name}-%{version}

%build
# Вендорим Python-зависимости в пакет для офлайн-установки на целевой системе.
%{__python3} -m pip install --upgrade pip
%{__python3} -m pip install --no-cache-dir --only-binary=:all: \
  --target vendor \
  PySide6 pymupdf Pillow
# dev-утилиты PySide6 не нужны в runtime и ломают brp-mangle-shebangs
rm -rf vendor/PySide6/scripts

%install
install -d %{buildroot}/opt/redos-pdf-gui/app
cp -a redos_pdf_gui %{buildroot}/opt/redos-pdf-gui/app/

install -d %{buildroot}/opt/redos-pdf-gui/vendor
cp -a vendor/* %{buildroot}/opt/redos-pdf-gui/vendor/

install -d %{buildroot}%{_bindir}
install -pm0755 packaging/redos-pdf-gui.sh %{buildroot}%{_bindir}/redos-pdf-gui
ln -sf redos-pdf-gui %{buildroot}%{_bindir}/pdftool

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
%{_bindir}/pdftool
/opt/redos-pdf-gui/
%{_datadir}/applications/redos-pdf-gui.desktop
%{_datadir}/icons/hicolor/scalable/apps/redos-pdf-gui.svg

%changelog
* Wed May 20 2026 redos-pdf-gui 0.3.1-1
- Лаунчер: QT_PLUGIN_PATH/LD_LIBRARY_PATH для bundled PySide6, команда pdftool
* Wed May 20 2026 redos-pdf-gui 0.3.0-1
- Яркость/контраст с предпросмотром, пресеты Скан/Фото
* Wed May 20 2026 redos-pdf-gui 0.2.0-1
- PDFtool: объединение PDF, новый интерфейс, без OCR
* Wed May 20 2026 redos-pdf-gui 0.1.0-1
- Первый пакет с bundled зависимостями
