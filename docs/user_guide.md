# Руководство пользователя ROGNAROK SCANNER

## 1. Назначение приложения

ROGNAROK SCANNER предназначен для быстрой диагностики доступности сетевых узлов и анализа маршрутов. Пользователь может работать с приложением двумя способами:

- через консольный интерфейс CLI;
- через графический интерфейс GUI.

Оба интерфейса используют один сетевой движок, поэтому результаты и обработка ошибок остаются одинаковыми.

## 2. Запуск без сборки приложения

Запуск без сборки удобен во время разработки, тестирования и демонстрации дипломного проекта. В этом режиме приложение стартует напрямую из исходного кода.

### 2.1. Windows

```powershell
cd C:\Users\Valkiria\Documents\SenokosScaner
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
$env:PYTHONPATH='src'
python -m rognarok_scanner.cli.main --help
python -m rognarok_scanner.gui.app
```

Если PowerShell запрещает запуск скриптов активации, можно использовать:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:PYTHONPATH='src'
.\.venv\Scripts\python.exe -m rognarok_scanner.gui.app
```

### 2.2. Linux

```bash
cd ~/SenokosScaner
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
export PYTHONPATH=src
python -m rognarok_scanner.cli.main --help
python -m rognarok_scanner.gui.app
```

Для ICMP-операций в Linux могут потребоваться права root или настройка capabilities для Python/собранного бинарного файла.

### 2.3. macOS

```bash
cd ~/SenokosScaner
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
export PYTHONPATH=src
python -m rognarok_scanner.cli.main --help
python -m rognarok_scanner.gui.app
```

На macOS при первом запуске GUI система может запросить разрешение на открытие приложения или доступ к сети.

## 3. CLI: доступные команды

Консольный интерфейс запускается командой:

```powershell
python -m rognarok_scanner.cli.main COMMAND
```

После установки проекта в editable-режиме можно использовать короткую команду:

```powershell
net-tool COMMAND
```

Установка editable-режима:

```powershell
python -m pip install -e .
```

### 3.1. Общая справка

```powershell
python -m rognarok_scanner.cli.main --help
```

Выводит список доступных команд:

```text
Commands:
  ping        Run parallel ping for a host or a file with hosts.
  traceroute  Run traceroute for a host.
```

### 3.2. Команда ping

Команда `ping` проверяет доступность одного узла или списка узлов из файла.

Синтаксис:

```powershell
python -m rognarok_scanner.cli.main ping TARGET --parallel N --lang ru|en
```

Параметры:

| Параметр | Обязательный | Описание |
|---|---|---|
| `TARGET` | да | Домен, IP-адрес или путь к файлу со списком узлов |
| `--parallel` | нет | Максимальное число одновременных проверок, по умолчанию `10` |
| `--lang` | нет | Язык пользовательского вывода: `ru` или `en`, по умолчанию `ru` |

Примеры:

```powershell
python -m rognarok_scanner.cli.main ping google.com --parallel 10 --lang ru
python -m rognarok_scanner.cli.main ping 1.1.1.1 --parallel 5 --lang en
python -m rognarok_scanner.cli.main ping hosts.txt --parallel 50 --lang ru
```

Файл `hosts.txt` должен содержать по одному узлу на строку:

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

### 3.3. Команда traceroute

Команда `traceroute` строит маршрут до одного узла.

Синтаксис:

```powershell
python -m rognarok_scanner.cli.main traceroute HOST --lang ru|en
```

Примеры:

```powershell
python -m rognarok_scanner.cli.main traceroute google.com --lang ru
python -m rognarok_scanner.cli.main traceroute 1.1.1.1 --lang en
```

Формат вывода:

```text
 1 | 192.168.1.1 | 1.2 ms
 2 | 10.10.0.1   | 4.8 ms
 3 | 1.1.1.1     | 9.1 ms
```

## 4. GUI: работа с графическим интерфейсом

GUI запускается командой:

```powershell
python -m rognarok_scanner.gui.app
```

После запуска пользователь видит главное окно ROGNAROK SCANNER. В нем доступны:

- переключатель языка `RU/EN`;
- поле ввода списка узлов;
- кнопка `Ping`;
- кнопка `Traceroute`;
- кнопка `Ping + Traceroute`;
- кнопка `Прервать`;
- таблица результатов;
- индикатор прогресса;
- строка состояния.

### 4.1. Проверка доступности узлов

1. Введите один или несколько узлов в поле ввода. Каждый узел должен находиться на отдельной строке.
2. Выберите язык интерфейса через переключатель `RU/EN`.
3. Нажмите `Ping`.
4. Дождитесь заполнения таблицы.

### 4.2. Анализ маршрута

1. Введите узел или список узлов.
2. Нажмите `Traceroute`.
3. В таблице появятся сведения о последнем полученном переходе и статус операции.

### 4.3. Совмещенная диагностика

Кнопка `Ping + Traceroute` запускает проверку доступности и трассировку маршрута из одного окна. Этот режим полезен, когда нужно одновременно понять, отвечает ли узел и на каком участке маршрута возникает проблема.

### 4.4. Прерывание операции

Во время выполнения активна кнопка `Прервать`. При нажатии приложение устанавливает флаг отмены в `NetworkScanner`, после чего активная операция завершается с локализованным статусом отмены.

## 5. Ошибки и права доступа

ICMP может требовать повышенных прав. Если прав недостаточно, пользователь увидит сообщение:

```text
Для ICMP-операций требуются права администратора/root
```

Рекомендации:

- в Windows запустить терминал от имени администратора;
- в Linux запустить приложение через `sudo` или настроить capabilities;
- в macOS подтвердить разрешения безопасности, если система их запрашивает.

## 6. Где искать логи

Системные логи записываются в каталог:

```text
logs/app.log
```

Логи предназначены для разработчика и ведутся на английском языке. Пользовательские сообщения в CLI и GUI локализуются отдельно.

