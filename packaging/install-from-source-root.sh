#!/usr/bin/env bash
# Установка без RPM (одна команда под root на РЕД ОС).
# Запуск из корня репозитория:
#   sudo bash packaging/install-from-source-root.sh
#
# По умолчанию: БЕЗ pip — копирование пакета в site-packages (полностью офлайн).
# Для установки через pip (нужен рабочий PyPI): USE_PIP=1 sudo bash …
#
# По умолчанию префикс /usr/local.
# Для /usr:   sudo PREFIX=/usr bash packaging/install-from-source-root.sh
#
# Пропустить dnf: SKIP_DNF=1 sudo bash …
set -euo pipefail

PREFIX="${PREFIX:-/usr/local}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "${SCRIPT_DIR}/pyproject.toml" ]]; then
  ROOT="${SCRIPT_DIR}"
elif [[ -f "${SCRIPT_DIR}/../pyproject.toml" ]]; then
  ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
else
  echo "Не найден pyproject.toml. Запустите скрипт из каталога redos-pdf-gui или packaging/" >&2
  exit 1
fi

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Запустите от root: sudo $0" >&2
  exit 1
fi

echo "==> Префикс: ${PREFIX}"
echo "==> Корень исходников: ${ROOT}"

if [[ "${SKIP_DNF:-}" != "1" ]] && command -v dnf >/dev/null 2>&1; then
  echo "==> dnf: только зависимости времени выполнения (PySide6, PyMuPDF из репозитория РЕД ОС)"
  dnf install -y python3-pyside6 python3-pymupdf
else
  echo "==> dnf пропущен. Нужны пакеты: python3-pyside6 python3-pymupdf"
fi

export PREFIX
SITELIB="$(python3 <<'PY'
import os, sys, pathlib
pfx = pathlib.Path(os.environ["PREFIX"])
ver = f"{sys.version_info.major}.{sys.version_info.minor}"
abi = getattr(sys, "abiflags", "") or ""
cands = [
    pfx / f"lib64/python{ver}{abi}/site-packages",
    pfx / f"lib/python{ver}{abi}/site-packages",
]
for d in cands:
    if (d.parent).is_dir() or str(pfx) in ("/usr/local", "/usr"):
        print(d)
        break
else:
    print(cands[-1])
PY
)"

echo "==> site-packages: ${SITELIB}"
mkdir -p "${SITELIB}"
rm -rf "${SITELIB}/redos_pdf_gui"
cp -a "${ROOT}/redos_pdf_gui" "${SITELIB}/"

install -d -m0755 "${PREFIX}/bin"
cat > "${PREFIX}/bin/redos-pdf-gui" <<'EOF'
#!/usr/bin/sh
exec /usr/bin/python3 -m redos_pdf_gui "$@"
EOF
chmod 0755 "${PREFIX}/bin/redos-pdf-gui"

if [[ "${USE_PIP:-}" == "1" ]]; then
  echo "==> USE_PIP=1: дополнительно pip (нужен доступ к PyPI или зеркалу)"
  export PIP_DISABLE_PIP_VERSION_CHECK=1
  export PYTHONDONTWRITEBYTECODE=1
  cd "${ROOT}"
  python3 -m pip install \
    --no-build-isolation \
    --no-deps \
    --no-compile \
    --no-warn-script-location \
    --prefix "${PREFIX}" \
    . || {
      echo "pip не удался — уже установлено копированием, лаунчер ${PREFIX}/bin/redos-pdf-gui" >&2
    }
fi

install -D -m0644 "${ROOT}/packaging/redos-pdf-gui.desktop" \
  "${PREFIX}/share/applications/redos-pdf-gui.desktop"
install -D -m0644 "${ROOT}/packaging/icons/redos-pdf-gui.svg" \
  "${PREFIX}/share/icons/hicolor/scalable/apps/redos-pdf-gui.svg"

if [[ -x /usr/bin/gtk-update-icon-cache ]]; then
  /usr/bin/gtk-update-icon-cache -f "${PREFIX}/share/icons/hicolor" &>/dev/null || true
fi

echo "==> Готово (без PyPI). Команда: ${PREFIX}/bin/redos-pdf-gui"
echo "    Убедитесь, что ${PREFIX}/bin в PATH (для /usr/local обычно да)."
