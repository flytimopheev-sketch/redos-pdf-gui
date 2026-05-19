# Сборка RPM через GitHub Actions

## 1. Репозиторий на GitHub

1. Зайдите на https://github.com/new  
2. Имя репозитория, например: `redos-pdf-gui`  
3. **Не** добавляйте README/license/gitignore (они уже в проекте)  
4. Создайте пустой репозиторий  

## 2. Загрузка кода с вашего ПК

В PowerShell (путь к проекту):

```powershell
cd B:\10\redos-pdf-gui
git init
git add .
git commit -m "feat: initial redos-pdf-gui with RPM workflow"
git branch -M main
git remote add origin https://github.com/ВАШ_ЛОГИН/redos-pdf-gui.git
git push -u origin main
```

Подставьте свой логин GitHub. При запросе — токен (Settings → Developer settings → Personal access tokens) или вход через браузер.

## 3. Запуск сборки

- После `git push` откройте репозиторий → вкладка **Actions**  
- Должен стартовать workflow **Build RPM**  
- Или вручную: **Actions** → **Build RPM** → **Run workflow**  

## 4. Скачать готовый RPM

1. Откройте успешный (зелёный) запуск workflow  
2. Прокрутите вниз до **Artifacts**  
3. Скачайте **`redos-pdf-gui-rpm`** (zip)  
4. Распакуйте на РЕД ОС:

```bash
unzip redos-pdf-gui-rpm.zip
sudo dnf install ./RPMS/noarch/redos-pdf-gui-*.rpm
```

Если `dnf` ругается на зависимости (`python3-pyside6` / `python3-pymupdf`), сначала установите их из репозитория РЕД ОС или:

```bash
sudo dnf install ./RPMS/noarch/redos-pdf-gui-*.rpm --skip-broken
# либо, если пакеты уже стоят:
sudo rpm -Uvh --nodeps ./RPMS/noarch/redos-pdf-gui-*.rpm
```

После установки: ярлык **«РЕД ОС PDF»** или команда `redos-pdf-gui`.
