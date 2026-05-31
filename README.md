# ROGNAROK SCANNER

ROGNAROK SCANNER — кроссплатформенная утилита на Python 3.10+ для параллельной проверки доступности сетевых узлов с помощью `ping` и анализа маршрутов с помощью `traceroute`. Проект включает единый асинхронный сетевой движок, графический интерфейс на PySide6 и консольный интерфейс на click.

## Назначение проекта

Цель проекта — разработать оптимизированный клиент сетевой диагностики, который устраняет ограничения штатных утилит Windows и Linux при массовой проверке узлов. Приложение позволяет выполнять параллельный ICMP-опрос, получать структурированные результаты, переключать язык интерфейса и использовать один и тот же сетевой движок в GUI и CLI.

## Основные возможности

- параллельный `ping` списка узлов через `asyncio`;
- трассировка маршрута до выбранного узла;
- графический интерфейс с таблицей результатов, прогрессом и отменой операции;
- консольные команды с локализацией вывода;
- поддержка русского и английского языков через JSON-файлы;
- локализованные пользовательские ошибки;
- системное логирование через `loguru`;
- тесты базовой логики и локализации;
- шаблон отчета и график сравнения производительности.

## Быстрый запуск

```powershell
python -m pip install -e .
rognarok-scanner
rognarok-scanner tui
rognarok-scanner ping google.com --parallel 10 --lang ru
rognarok-scanner traceroute google.com --lang ru
```

Проект использует `src`-структуру. Поэтому команда `python -m rognarok_scanner.app` работает только после установки проекта через `python -m pip install -e .` или после ручной установки переменной `PYTHONPATH=src` в текущем терминале.

Если после `python -m pip install -e .` PowerShell пишет, что `rognarok-scanner` не распознан, значит пользовательская папка Python Scripts не добавлена в `PATH`. В этом случае можно запускать через модуль:

```powershell
python -m rognarok_scanner.app tui
python -m rognarok_scanner.app ping google.com --parallel 10 --lang ru
```

Или временно добавить Scripts в текущий PowerShell:

```powershell
$userBase = python -m site --user-base
$env:PATH += ";$userBase\Scripts"
rognarok-scanner --help
```

Разовый запуск без установки в PowerShell:

```powershell
$env:PYTHONPATH='src'
python -m rognarok_scanner.app --help
```

Приложение использует шрифт из каталога `fonts/`. При сборке PyInstaller этот каталог добавляется в единый исполняемый файл.

Для массовой загрузки целей в GUI можно использовать кнопку `Загрузить TXT`. Пример файла:

```text
examples/hosts.txt
```

## TUI режим

Для работы прямо в терминале доступен полноэкранный TUI:

```powershell
rognarok-scanner tui
net-tool
net-tool tui
```

Управление:

- `↑` / `↓` — выбор раздела;
- `Enter` — открыть раздел;
- `Tab` — перейти к следующему полю, кнопке или таблице;
- `Shift+Tab` — перейти к предыдущему полю;
- `F5` — Ping;
- `F6` — Traceroute;
- `F7` — Ping + Traceroute;
- `Ctrl+S` — сохранить список целей и настройки;
- `q` — выход.

## Скриншоты приложения

### Графический интерфейс

![Главное окно GUI ROGNAROK SCANNER](image/GUI_Win.png)

### Терминальный интерфейс TUI

![TUI режим в PowerShell](image/tui_powershell.png)

### Консольный вывод CLI

![Вывод CLI-команды](image/CLI.png)

Для разработки и запуска тестов:

```powershell
python -m pip install -e .[dev]
python -m pytest
```

На некоторых ОС ICMP-операции требуют прав администратора или root. В этом случае приложение выводит локализованное сообщение об ошибке.

## Релизный запуск

После сборки GitHub Actions пользователь получает один исполняемый файл:

```text
rognarok-scanner.exe      # Windows
rognarok-scanner          # Linux/macOS
```

Примеры:

```powershell
.\rognarok-scanner.exe
.\rognarok-scanner.exe ping google.com --parallel 10 --lang ru
```

## Иконка приложения

Иконка приложения находится в каталоге `assets/`:

```text
assets/rognarok_icon.svg
assets/rognarok_icon.png
assets/rognarok_icon.ico
```

GUI использует `rognarok_icon.png` как иконку окна. PyInstaller использует `rognarok_icon.ico` как иконку собранного Windows `.exe`.

## Документация

- [Полная проектная документация](docs/project_documentation.md)
- [Руководство пользователя](docs/user_guide.md)
- [Сборка и публикация релизов](docs/release_build.md)
- [1. Схема архитектуры клиента](docs/architecture.md)
- [2.2.2. Выявленные недостатки существующих решений](docs/section_2_2_2_shortcomings.md)
- [3. Таблица результатов тестирования клиента и 4. график производительности](docs/testing_report.md)
