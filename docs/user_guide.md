# Руководство пользователя ROGNAROK SCANNER

## 1. Назначение приложения

ROGNAROK SCANNER предназначен для быстрой диагностики доступности сетевых узлов и анализа маршрутов. Приложение поддерживает два режима работы:

- GUI — графический интерфейс;
- CLI — консольные команды для автоматизации.

В актуальной версии оба режима могут запускаться через один общий вход `rognarok-scanner`.

## 2. Запуск без сборки приложения

Запуск без сборки используется во время разработки и демонстрации проекта. В этом режиме приложение стартует напрямую из исходного кода.

### 2.1. Windows

```powershell
cd C:\Users\Valkiria\Documents\SenokosScaner
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .
rognarok-scanner
```

CLI без сборки:

```powershell
rognarok-scanner --help
rognarok-scanner ping google.com --parallel 10 --lang ru
rognarok-scanner traceroute google.com --lang ru
```

Если проект не установлен и выполнить `python -m rognarok_scanner.app`, Python выдаст `ModuleNotFoundError: No module named 'rognarok_scanner'`. Это нормально для `src`-структуры проекта: пакет лежит в каталоге `src/`, а не в корне. Исправление: установить проект командой `python -m pip install -e .`.

Если после установки команда `rognarok-scanner` не распознается, значит папка пользовательских скриптов Python не находится в `PATH`. В таком случае доступны два варианта.

Вариант 1: запускать через модуль:

```powershell
python -m rognarok_scanner.app --help
python -m rognarok_scanner.app tui
python -m rognarok_scanner.app ping google.com --parallel 10 --lang ru
```

Вариант 2: временно добавить папку Scripts в текущий PowerShell:

```powershell
$userBase = python -m site --user-base
$env:PATH += ";$userBase\Scripts"
rognarok-scanner --help
```

Разовый запуск без установки в текущем окне PowerShell:

```powershell
$env:PYTHONPATH='src'
python -m rognarok_scanner.app --help
python -m rognarok_scanner.app ping google.com --parallel 10 --lang ru
```

### 2.2. Linux

```bash
cd ~/SenokosScaner
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
rognarok-scanner
```

CLI без сборки:

```bash
rognarok-scanner --help
rognarok-scanner ping google.com --parallel 10 --lang ru
rognarok-scanner traceroute google.com --lang en
```

Разовый запуск без установки:

```bash
export PYTHONPATH=src
python -m rognarok_scanner.app --help
```

### 2.3. macOS

```bash
cd ~/SenokosScaner
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
rognarok-scanner
```

CLI без сборки:

```bash
rognarok-scanner ping 1.1.1.1 --parallel 10 --lang ru
```

Разовый запуск без установки:

```bash
export PYTHONPATH=src
python -m rognarok_scanner.app ping 1.1.1.1 --parallel 10 --lang ru
```

## 3. Запуск после сборки

После сборки PyInstaller пользователь получает один файл.

Windows:

```powershell
.\rognarok-scanner.exe
.\rognarok-scanner.exe gui
.\rognarok-scanner.exe ping google.com --parallel 10 --lang ru
.\rognarok-scanner.exe traceroute google.com --lang en
```

Linux/macOS:

```bash
./rognarok-scanner
./rognarok-scanner gui
./rognarok-scanner ping google.com --parallel 10 --lang ru
./rognarok-scanner traceroute google.com --lang en
```

Запуск без аргументов открывает графический интерфейс.

## 4. CLI: доступные команды

В проекте есть два терминальных режима:

- TUI — полноэкранный интерфейс в терминале;
- классические команды `ping` и `traceroute` для совместимости и автоматизации.

Основной удобный режим для человека — TUI.

### 4.1. TUI режим

Внешний вид TUI в PowerShell:

![TUI режим ROGNAROK SCANNER в PowerShell](../image/tui_powershell.png)

Запуск:

```powershell
rognarok-scanner tui
net-tool
net-tool tui
```

TUI содержит разделы:

| Раздел | Назначение |
|---|---|
| `Обзор` | Текстовая карта `LOCAL -> host`, средний RTT и число измерений |
| `Сканер` | Ввод целей, загрузка TXT, запуск Ping/Traceroute |
| `Логи` | Просмотр `logs/app.log` |
| `Настройки` | Параллелизм, тайм-аут, source IP, язык |

Управление:

| Клавиша | Действие |
|---|---|
| `↑` / `↓` | Перемещение по разделам |
| `Enter` | Открыть выбранный раздел |
| `Tab` | Перейти к следующему полю, кнопке или таблице |
| `Shift+Tab` | Перейти к предыдущему полю |
| `F5` | Запустить Ping |
| `F6` | Запустить Traceroute |
| `F7` | Запустить Ping + Traceroute |
| `Ctrl+S` | Сохранить список целей и настройки |
| `q` | Выход |

Редактирование целей без мышки:

1. Откройте раздел `Сканер`.
2. Нажимайте `Tab`, пока курсор не окажется в большом поле со списком целей.
3. Редактируйте список как обычный многострочный текст: `Enter` добавляет строку, `Backspace` и `Delete` удаляют символы.
4. Нажмите `Ctrl+S`, чтобы сохранить список.

`Shift+Tab` двигает фокус в обратном порядке, если нужно вернуться к предыдущему полю или кнопке.

Загрузка TXT:

1. Откройте раздел `Сканер`.
2. Нажимайте `Tab`, пока фокус не перейдет в поле пути.
3. В поле пути укажите файл, например `examples/hosts.txt`.
4. Нажмите `Tab` до кнопки `[TXT] Загрузить`.
5. Нажмите `Enter`.

Формат файла:

```text
1.1.1.1
yandex.ru
google.com
```

TUI сохраняет список целей и настройки в профиле пользователя, поэтому после выхода их не нужно вводить заново.

### 4.2. Общая справка командного режима

```powershell
rognarok-scanner --help
```

Пример консольного вывода:

![Вывод CLI-команды ROGNAROK SCANNER](../image/CLI.png)

Выводит список команд:

```text
Commands:
  ping        Run parallel ping for a host or a file with hosts.
  traceroute  Run traceroute for a host.
```

### 4.3. Команда ping

Команда `ping` проверяет один узел или список узлов из файла.

Синтаксис:

```powershell
rognarok-scanner ping TARGET --parallel N --lang ru|en
```

Параметры:

| Параметр | Описание |
|---|---|
| `TARGET` | Домен, IP-адрес или путь к файлу со списком узлов |
| `--parallel` | Количество одновременных проверок, по умолчанию `10` |
| `--lang` | Язык вывода: `ru` или `en` |

Примеры:

```powershell
rognarok-scanner ping google.com --parallel 10 --lang ru
rognarok-scanner ping 1.1.1.1 --parallel 5 --lang en
rognarok-scanner ping hosts.txt --parallel 50 --lang ru
```

Файл `hosts.txt`:

```text
google.com
cloudflare.com
1.1.1.1
8.8.8.8
```

Формат вывода:

```text
Узел | IP | RTT, мс | Jitter, мс | Статус
------------------------------------------------------------------------
google.com | 142.250.185.14 | 12.4 | 0.8 | Доступен
```

### 4.4. Команда traceroute

Команда `traceroute` строит маршрут до одного узла.

Синтаксис:

```powershell
rognarok-scanner traceroute HOST --lang ru|en
```

Примеры:

```powershell
rognarok-scanner traceroute google.com --lang ru
rognarok-scanner traceroute 1.1.1.1 --lang en
```

Формат вывода:

```text
 1 | 192.168.1.1 | 1.2 ms
 2 | 10.10.0.1   | 4.8 ms
```

## 5. GUI: работа с графическим интерфейсом

GUI открывается командами:

```powershell
rognarok-scanner
rognarok-scanner gui
```

Главное окно графического интерфейса:

![Главное окно GUI ROGNAROK SCANNER](../image/GUI_Win.png)

Интерфейс содержит:

- боковую панель навигации с рабочими разделами `Обзор`, `Сканер`, `Логи`, `Настройки`;
- заголовок и краткое описание режима;
- переключатель языка `RU/EN`;
- карточки сводки: количество целей, доступные узлы, ошибки, средний RTT;
- поле ввода целей;
- кнопки `Ping`, `Traceroute`, `Ping + Traceroute`, `Прервать`;
- таблицу результатов;
- индикатор прогресса;
- строку состояния.

### 5.1. Раздел «Обзор»

Раздел `Обзор` показывает визуальную карту диагностики. В ней отображаются:

- локальный узел;
- проверяемые хосты;
- связи между локальным узлом и целями;
- цветовой признак ошибки;
- график RTT по полученным результатам.

Этот раздел нужен для быстрой визуальной оценки: сколько узлов отвечают, есть ли ошибки и как распределяются задержки.

Важно: левая часть графика не показывает физический маршрут и не является traceroute-схемой. Это карта доступности. `LOCAL` — текущий компьютер, линии ведут к проверяемым целям, а подпись RTT рядом с целью показывает среднюю задержку этого узла по полученным результатам.

Пример раздела с визуальной картой целей и графиком RTT:

![Раздел обзора сети](../image/menu_view.png)

### 5.2. Раздел «Сканер»

1. Введите узлы в поле целей, по одному на строку.
2. Выберите язык.
3. Нажмите `Ping`.
4. Дождитесь заполнения таблицы и обновления карточек сводки.

Для массовой загрузки можно нажать `Загрузить TXT` и выбрать файл со списком узлов. Формат файла:

```text
1.1.1.1
yandex.ru
google.com
cloudflare.com
```

Пример такого файла находится в `examples/hosts.txt`.

Список целей автоматически сохраняется при закрытии приложения и восстанавливается при следующем запуске. Также сохраняются тайм-аут, параллелизм и выбранный source IP.

Таблица результатов содержит расширенные поля:

| Колонка | Назначение |
|---|---|
| `Операция` | Показывает, откуда пришла строка: `Ping` или `Traceroute` |
| `Узел` | Исходный host или IP |
| `Hop` | Номер перехода для traceroute, `-` для ping |
| `IP` | IP-адрес ответа |
| `RTT` | Время ответа |
| `Jitter` | Разброс задержки для ping |
| `Статус` | Итог операции |
| `Детали` | Ошибка или дополнительное описание перехода |

### 5.3. Трассировка маршрута

1. Введите узел или список узлов.
2. Нажмите `Traceroute`.
3. В таблице появятся отдельные строки для каждого перехода маршрута.

### 5.4. Совмещенный режим

Кнопка `Ping + Traceroute` запускает проверку доступности и анализ маршрута из одного окна. В таблице строки помечаются по типу операции, поэтому пользователь видит, где результат `Ping`, а где отдельные hop-строки `Traceroute`.

### 5.5. Раздел «Логи»

Раздел `Логи` показывает содержимое `logs/app.log`. Он нужен для диагностики ошибок backend-слоя, ICMP-разрешений и сетевых исключений.

Пример раздела логов:

![Раздел логов приложения](../image/Log.png)

### 5.6. Раздел «Настройки»

Раздел `Настройки` содержит:

- выбор сетевого интерфейса/source IP;
- тайм-аут ICMP-запросов;
- количество параллельных задач.

Если выбрать конкретный IP-адрес, он передается в `icmplib` как параметр `source`. Это позволяет выполнять проверку через выбранный локальный адрес, если на машине доступно несколько сетевых интерфейсов.

Пример раздела настроек:

![Раздел настроек приложения](../image/setting.png)

### 5.7. Прерывание операции

Кнопка `Прервать` активна во время выполнения. Она устанавливает флаг отмены и завершает активную операцию с локализованным статусом.

## 6. Ошибки и права доступа

ICMP может требовать повышенных прав. Если прав недостаточно, приложение покажет локализованную ошибку.

Рекомендации:

- Windows: запускать терминал или `.exe` от имени администратора;
- Linux: использовать `sudo` или настроить capabilities;
- macOS: подтвердить запуск приложения в настройках безопасности.

## 7. Логи

Системные логи записываются в:

```text
logs/app.log
```

Логи ведутся на английском языке, а пользовательские уведомления отображаются на выбранном языке.
