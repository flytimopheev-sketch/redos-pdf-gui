%global debug_package %{nil}

Name:           redos-pdf-gui
Version:        0.1.0
Release:        1%{?dist}
Summary:        Графический инструмент для операций с PDF

License:        MIT
# Укажите свой URL при публикации
URL:            https://local/redos-pdf-gui
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch

BuildRequires:  python3-devel
BuildRequires:  python3-setuptools
# Модуль Python «wheel»: в CI ставится через «pip install wheel». Локально: dnf install python3-wheel (часто из CRB) или pip install wheel.
BuildRequires:  python3-pip

# Время выполнения: PySide6 и PyMuPDF из репозитория РЕД ОС / BaseOS / EPEL.
# Если пакет не находится: dnf search pyside pymupdf и поправьте имена ниже.
Requires:       python3 >= 3.9
Requires:       python3-pyside6
Requires:       python3-pymupdf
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

После установки: ярлык «РЕД ОС PDF» в меню офиса / графики, команда %{_bindir}/redos-pdf-gui.

%prep
%autosetup -p1 -n %{name}-%{version}

%build
%{__python3} -m pip wheel -w dist --no-deps --no-build-isolation .

%install
%{__python3} -m pip install --no-compile --no-deps \
  --root %{buildroot} --prefix %{_prefix} \
  dist/*.whl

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
%{python3_sitelib}/redos_pdf_gui/
%{python3_sitelib}/redos_pdf_gui-*.dist-info/
%{_datadir}/applications/redos-pdf-gui.desktop
%{_datadir}/icons/hicolor/scalable/apps/redos-pdf-gui.svg

%changelog
* Wed May 14 2026 redos-pdf-gui 0.1.0-1
- Первый пакет с ярлыком и иконкой
