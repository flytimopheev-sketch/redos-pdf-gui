#!/usr/bin/sh
# Лаунчер PDFtool (RPM): bundled PySide6 + приложение в /opt/redos-pdf-gui
set -e

APP_ROOT="/opt/redos-pdf-gui"
APP_DIR="${APP_ROOT}/app"
VENDOR="${APP_ROOT}/vendor"
PY="${PYTHON:-/usr/bin/python3}"

export PYTHONPATH="${APP_DIR}:${VENDOR}${PYTHONPATH:+:$PYTHONPATH}"

# Qt из wheel PySide6 (без этого часто: «Could not load the Qt platform plugin xcb»)
if [ -d "${VENDOR}/PySide6/Qt/plugins" ]; then
  export QT_PLUGIN_PATH="${VENDOR}/PySide6/Qt/plugins${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"
fi
if [ -d "${VENDOR}/PySide6/Qt/lib" ]; then
  export LD_LIBRARY_PATH="${VENDOR}/PySide6/Qt/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
if [ -d "${VENDOR}/shiboken6" ]; then
  for _lib in "${VENDOR}"/shiboken6/libshiboken6.*.so*; do
    [ -f "$_lib" ] && export LD_LIBRARY_PATH="$(dirname "$_lib")${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    break
  done
fi

# Диагностика: PDFTOOL_DEBUG=1 redos-pdf-gui
if [ "${PDFTOOL_DEBUG:-}" = "1" ]; then
  echo "PYTHONPATH=$PYTHONPATH"
  echo "QT_PLUGIN_PATH=${QT_PLUGIN_PATH:-}"
  echo "LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}"
  "$PY" -c "import PySide6; import fitz; import PIL; import redos_pdf_gui; print('imports OK')" || exit 1
fi

exec "$PY" -m redos_pdf_gui "$@"
