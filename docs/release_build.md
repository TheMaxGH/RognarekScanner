# Сборка и публикация релизов

## 1. Назначение релизной сборки

Релизная сборка нужна, чтобы пользователь мог запускать ROGNAROK SCANNER без установленного Python и без ручной установки зависимостей. Для этого проект собирается в исполняемые артефакты с помощью PyInstaller.

В результате создаются отдельные пакеты для:

- Windows;
- Linux;
- macOS.

Каждый пакет содержит два приложения:

- `rognarok-scanner-gui` — графический интерфейс;
- `net-tool` — консольный интерфейс.

## 2. Локальная сборка вручную

Перед сборкой нужно установить зависимости:

```powershell
python -m pip install -e ".[build]"
```

### 2.1. Windows

```powershell
python -m PyInstaller --noconfirm --clean --onedir --windowed --name rognarok-scanner-gui --add-data "src/rognarok_scanner/locales;rognarok_scanner/locales" src/rognarok_scanner/gui/app.py
python -m PyInstaller --noconfirm --clean --onedir --console --name net-tool --add-data "src/rognarok_scanner/locales;rognarok_scanner/locales" src/rognarok_scanner/cli/main.py
```

Результат будет находиться в каталоге:

```text
dist/
```

### 2.2. Linux и macOS

```bash
python -m PyInstaller --noconfirm --clean --onedir --windowed --name rognarok-scanner-gui --add-data "src/rognarok_scanner/locales:rognarok_scanner/locales" src/rognarok_scanner/gui/app.py
python -m PyInstaller --noconfirm --clean --onedir --console --name net-tool --add-data "src/rognarok_scanner/locales:rognarok_scanner/locales" src/rognarok_scanner/cli/main.py
```

В Linux может потребоваться установка системных библиотек Qt. В macOS при первом запуске может потребоваться подтверждение запуска приложения в настройках безопасности.

## 3. Автоматическая сборка в GitHub Releases

В проект добавлен workflow:

```text
.github/workflows/release.yml
```

Он автоматически собирает релизные артефакты при публикации git-тега вида:

```text
v0.1.0
v1.0.0
```

Workflow выполняет следующие шаги:

1. запускает сборку на `windows-latest`, `ubuntu-latest` и `macos-latest`;
2. устанавливает Python и зависимости проекта;
3. запускает тесты;
4. собирает GUI-приложение через PyInstaller;
5. собирает CLI-приложение через PyInstaller;
6. упаковывает результаты в архив;
7. прикрепляет архив к GitHub Release.

## 4. Как создать релиз на GitHub

В локальном репозитории нужно выполнить:

```bash
git tag v0.1.0
git push origin v0.1.0
```

После отправки тега GitHub Actions запустит сборку. По завершении в разделе `Releases` появятся файлы:

```text
rognarok-scanner-windows.zip
rognarok-scanner-linux.tar.gz
rognarok-scanner-macos.tar.gz
```

Если релиз создается вручную через интерфейс GitHub, можно запустить workflow через `Actions -> Build release artifacts -> Run workflow`. В этом случае архивы появятся как workflow artifacts, но к Release они прикрепляются только при сборке по тегу.

## 5. Структура архива

Пример структуры Windows-архива:

```text
rognarok-scanner-windows.zip
|-- rognarok-scanner-gui/
|   |-- rognarok-scanner-gui.exe
|   `-- служебные файлы PyInstaller
`-- net-tool/
    |-- net-tool.exe
    `-- служебные файлы PyInstaller
```

Пример запуска после распаковки:

```powershell
.\rognarok-scanner-gui\rognarok-scanner-gui.exe
.\net-tool\net-tool.exe ping google.com --parallel 10 --lang ru
```

## 6. Ограничения релизной сборки

PyInstaller собирает приложение под ту платформу, на которой выполняется сборка. Поэтому Windows `.exe` собирается на Windows runner, Linux-бинарник — на Linux runner, а macOS-версия — на macOS runner.

ICMP-операции после сборки сохраняют те же ограничения прав доступа, что и запуск из исходного кода.

