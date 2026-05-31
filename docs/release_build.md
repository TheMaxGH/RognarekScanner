# Сборка и публикация релизов

## 1. Что изменилось в сборке

Релизная сборка переведена на режим `--onefile`. После сборки больше не создаются две отдельные папки `net-tool` и `rognarok-scanner-gui`. Вместо этого формируется один исполняемый файл:

```text
rognarok-scanner.exe      # Windows
rognarok-scanner          # Linux и macOS
```

Этот файл является единым входом в приложение:

- запуск без аргументов открывает GUI;
- команда `gui` также открывает GUI;
- команда `tui` открывает полноэкранный терминальный интерфейс;
- команды `ping` и `traceroute` работают как CLI.

Важно: единый файл собирается с консольным режимом PyInstaller (`--console`), потому что он должен поддерживать CLI-вывод. На Windows при запуске GUI может появляться консольное окно. Это нормальный компромисс для одного универсального `.exe`.

## 2. Локальная сборка одного файла

Перед сборкой нужно установить зависимости:

```powershell
python -m pip install -e ".[build]"
```

В сборку добавляются:

- `src/rognarok_scanner/locales` — файлы локализации;
- `fonts` — шрифт интерфейса;
- `assets` — иконки приложения;
- `assets/rognarok_icon.ico` — иконка Windows `.exe`.

### 2.1. Windows

```powershell
python -m PyInstaller --noconfirm --clean --onefile --console --name rognarok-scanner --icon assets/rognarok_icon.ico --add-data "src/rognarok_scanner/locales;rognarok_scanner/locales" --add-data "fonts;fonts" --add-data "assets;assets" src/rognarok_scanner/app.py
```

Результат:

```text
dist/rognarok-scanner.exe
```

Примеры запуска:

```powershell
.\dist\rognarok-scanner.exe
.\dist\rognarok-scanner.exe gui
.\dist\rognarok-scanner.exe tui
.\dist\rognarok-scanner.exe ping google.com --parallel 10 --lang ru
.\dist\rognarok-scanner.exe traceroute google.com --lang ru
```

### 2.2. Linux

```bash
python -m PyInstaller --noconfirm --clean --onefile --console --name rognarok-scanner --icon assets/rognarok_icon.ico --add-data "src/rognarok_scanner/locales:rognarok_scanner/locales" --add-data "fonts:fonts" --add-data "assets:assets" src/rognarok_scanner/app.py
```

Результат:

```text
dist/rognarok-scanner
```

Примеры запуска:

```bash
./dist/rognarok-scanner
./dist/rognarok-scanner tui
./dist/rognarok-scanner ping google.com --parallel 10 --lang ru
./dist/rognarok-scanner traceroute google.com --lang en
```

### 2.3. macOS

```bash
python -m PyInstaller --noconfirm --clean --onefile --console --name rognarok-scanner --icon assets/rognarok_icon.ico --add-data "src/rognarok_scanner/locales:rognarok_scanner/locales" --add-data "fonts:fonts" --add-data "assets:assets" src/rognarok_scanner/app.py
```

Результат:

```text
dist/rognarok-scanner
```

При первом запуске macOS может потребовать подтверждение в настройках безопасности.

## 3. Автоматическая сборка в GitHub Releases

В проекте используется workflow:

```text
.github/workflows/release.yml
```

Он запускается при публикации git-тега:

```text
v0.1.0
v1.0.0
```

Workflow выполняет:

1. сборку на `windows-latest`, `ubuntu-latest`, `macos-latest`;
2. установку Python и зависимостей;
3. запуск тестов;
4. сборку единого файла `rognarok-scanner`;
5. упаковку файла в архив;
6. загрузку архива в GitHub Release.

## 4. Как создать релиз на GitHub

```bash
git tag v0.1.0
git push origin v0.1.0
```

После завершения GitHub Actions в разделе `Releases` появятся:

```text
rognarok-scanner-windows.zip
rognarok-scanner-linux.tar.gz
rognarok-scanner-macos.tar.gz
```

Содержимое Windows-архива:

```text
rognarok-scanner-windows.zip
`-- rognarok-scanner.exe
```

Содержимое Linux/macOS-архива:

```text
rognarok-scanner-linux.tar.gz
`-- rognarok-scanner
```

## 5. Ограничения

PyInstaller собирает приложение под ту платформу, на которой выполняется сборка. Поэтому Windows `.exe` собирается на Windows runner, Linux-бинарник — на Linux runner, а macOS-версия — на macOS runner.

ICMP-операции после сборки сохраняют те же ограничения прав доступа, что и запуск из исходного кода.
