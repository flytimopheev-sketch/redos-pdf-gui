#!/usr/bin/env bash
# Сборка RPM в изолированный каталог rpmroot/ (удобно без прав на ~/rpmbuild).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(sed -n 's/^Version:[[:space:]]*//p' "${ROOT}/packaging/redos-pdf-gui.spec" | head -1)"
NAME="redos-pdf-gui"
RPMTOP="${ROOT}/rpmroot"
TAR="${RPMTOP}/SOURCES/${NAME}-${VERSION}.tar.gz"

echo "==> Версия из spec: ${VERSION}"
echo "==> Корень проекта: ${ROOT}"

rm -rf "${RPMTOP}"
mkdir -p "${RPMTOP}"/{BUILD,BUILDROOT,RPMS/noarch,SOURCES,SPECS,SRPMS}

TMP="$(mktemp -d)"
trap 'rm -rf "${TMP}"' EXIT
STAGE="${TMP}/${NAME}-${VERSION}"
mkdir -p "${STAGE}"
# Копируем исходники (без мусора)
rsync -a \
  --exclude='.venv' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.git' \
  --exclude='rpmroot' \
  --exclude='*.rpm' \
  "${ROOT}/" "${STAGE}/"

( cd "${TMP}" && tar -czf "${TAR}" "${NAME}-${VERSION}" )
echo "==> Архив: ${TAR}"

cp "${ROOT}/packaging/redos-pdf-gui.spec" "${RPMTOP}/SPECS/"

rpmbuild --define "_topdir ${RPMTOP}" -ba "${RPMTOP}/SPECS/redos-pdf-gui.spec"

echo "==> Готово:"
find "${RPMTOP}/RPMS" "${RPMTOP}/SRPMS" -name '*.rpm' -print


