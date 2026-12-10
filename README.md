# TeleDock

A local Telegram bot manager: it runs bots on your own computer, shows a live
log and remembers the list between restarts. Minimal monochrome interface, no
npm, no cloud and no packages to install.

It ships with 10 ready-made templates for aiogram 3, python-telegram-bot and
pyTelegramBotAPI, plus a block-based builder that generates readable `bot.py`
from checkboxes and fields.

**Languages:** [English](#teledock) · [Русский](#teledock--русская-версия)

## Who it is for

- **Developers with several bots.** Every bot in one window: see what is
  running, what crashed and why. No five terminals and no guessing which script
  lives in which folder.
- **People running bots on a home PC or home server.** One double click and the
  bots are up, logs in front of you, tokens at hand.
- **Beginners.** Built-in aiogram 3, python-telegram-bot and pyTelegramBotAPI
  templates produce a working echo bot, and the install button saves you from
  wrestling with `pip` in a terminal.
- **Anyone tired of "started it and forgot".** When a bot crashes you see the
  exit code and log history, and you can enable auto-restart.

It is not a replacement for real hosting: this is a local tool for development
and small personal bots, not a cloud platform or a multi-user service.

## What it solves

| Task | How it is handled |
|---|---|
| Run several bots | Bot list with Start / Stop / Restart |
| Keep the configuration | The list is stored in `data/bots.json` |
| Understand why a bot crashed | Live log (stdout, stderr, system messages) and exit code |
| Bring a bot back after a crash | Auto-restart with 1 → 2 → 4 … 30 s backoff (up to 10 attempts) |
| Start everything with the PC | Autostart checkbox per bot |
| Find the venv Python | Detect venv finds `.venv`, `venv` or `env` |
| Check a token | Check calls Telegram `getMe` and shows `@username` |
| Install dependencies | Install requirements runs `pip install -r requirements.txt` |
| Start a new bot quickly | 10 templates + Generate bot.py / Generate & install |
| Build a bot without code | Block builder generates readable aiogram 3 `bot.py` |
| Shut everything down cleanly | Exit stops the bots and the server |
| Work in a comfortable language | RU / EN switch, the choice is remembered |

## Requirements

- Windows / macOS / Linux
- **Python 3.9+** — your bots need it anyway
- Nothing else: TeleDock itself uses only the Python standard library

## Running

Double-click **`TeleDock.pyw`**: no console window appears and the browser opens
at `http://127.0.0.1:7331/`.

Other ways:

```bat
start.bat            :: run with a console window (handy for diagnostics)
python teledock.py   :: the same from a terminal
```

To stop the app, click **Exit** in the top-right corner (two clicks — the second
confirms). It stops all bots and shuts the server down. When started via
`start.bat`, `Ctrl+C` does the same.

If port 7331 is busy, TeleDock takes the next free one (7332, 7333, …). The
current address is shown in the bottom-left corner.

## Adding a bot

1. Click **New bot**.
2. Enter a name. The icon is optional: pick a glyph from the presets, or click
   the preview / **Upload image** to use a picture (it is cropped to a 64×64 PNG
   and stored with the bot).
3. **Script (.py)** — path to your `.py` file (**Browse** opens a file dialog).
4. **Working directory** — the bot folder. If left empty, the script folder is
   used.
5. **Python interpreter** — empty means the system Python. **Detect venv** finds
   `.venv`, `venv` or `env` in the bot folder and fills in the path to
   `python.exe`.
6. **Bot token** — paste the token from @BotFather. **Check** verifies it via
   `getMe` and shows `@username`. After saving, the token is masked in the UI.
7. Other environment variables go through **Add variable**.
8. Check **Autostart on app launch** (start the bot when TeleDock starts) and
   **Auto-restart on crash** (restart it after a failure).
9. **Save bot** → click **Start** on the bot card.

If the bot has a `requirements.txt`, **Install requirements** runs
`pip install -r requirements.txt` in its folder using the selected interpreter.

Want a ready-made skeleton? Pick a template and click **Generate bot.py**:
`bot.py` and `requirements.txt` with a working bot appear next to the script.
**Generate & install** immediately runs `pip install -r requirements.txt`.
If the folder does not exist yet, enable **Create folder if missing** and
TeleDock creates it together with `bot.py`.

## Templates

The **Starter template** selector offers ten ready-made bots. The description
and dependencies are shown under the selector, so you know what you get without
opening the source.

| Template | Category | What it does | Dependencies |
|---|---|---|---|
| **Blank skeleton (aiogram 3)** | Basics | Minimal bot: token, logging and polling | `aiogram>=3.13,<4` |
| **Echo bot (aiogram 3)** | Basics | Greets on `/start` and repeats text | `aiogram>=3.13,<4` |
| **Reply keyboard menu (aiogram 3)** | Basics | Persistent About / Help / Ping keyboard | `aiogram>=3.13,<4` |
| **Inline buttons (aiogram 3)** | Interface | Inline keyboard on `/menu` with callback replies | `aiogram>=3.13,<4` |
| **Step-by-step form (aiogram 3)** | Interface | FSM survey: name and city, then a summary | `aiogram>=3.13,<4` |
| **SQLite users (aiogram 3)** | Data & utilities | Stores users in `bot.db`, counter in `/stats` | `aiogram>=3.13,<4`, `aiosqlite>=0.20` |
| **Reminders (aiogram 3)** | Data & utilities | Delayed messages: `/remind 10m buy milk` | `aiogram>=3.13,<4` |
| **Echo bot (python-telegram-bot)** | Other libraries | The same echo bot on PTB 21+ | `python-telegram-bot>=21,<23` |
| **Inline buttons (python-telegram-bot)** | Other libraries | Inline buttons and callbacks on PTB 21+ | `python-telegram-bot>=21,<23` |
| **Echo bot (pyTelegramBotAPI)** | Other libraries | The same echo bot on pyTelegramBotAPI | `pyTelegramBotAPI>=4.20` |

Templates are plain `.py` files: after generation you can edit them freely, and
`requirements.txt` never overwrites dependencies you have already added.

## Bot builder

**Build from blocks** in the bot window opens the builder: blocks with fields on
the left, a live `bot.py` preview on the right. The builder does not run the bot
itself and does not hide the code: the result is a normal readable aiogram 3
file that you can keep editing by hand.

Blocks:

- **`/start` greeting** — required, the first message a user gets.
- **`/help`** — help text.
- **Custom commands** — a list of `/command` → reply.
- **Reply keyboard** — persistent buttons with replies.
- **Inline buttons** — buttons attached to a `/menu` message.
- **Step-by-step form** — questions one by one and a final message with
  `{placeholders}`.
- **SQLite users** — a users table and `/stats` (standard `sqlite3`, no extra
  dependencies).
- **Reminders** — `/remind 10m text`.
- **Admin broadcast** — one message to every saved user; requires SQLite and
  the admin id in an environment variable (`ADMIN_ID` by default).
- **Echo** — always the last block, repeats unhandled text.

The builder validates the configuration: required `/start`, unique commands,
reserved `/start`, `/help`, `/cancel`, `/menu`, correct `{placeholders}` in the
form summary and SQLite present for broadcasting. If the bot already existed,
the old `bot.py` is kept as `bot.py.bak`, and the builder configuration is
stored in `data/bots.json`, so **Edit in builder** reopens the bot with its
previous settings.

## Interface language

The **RU / EN** button in the top-right corner switches the language of the whole
interface: bot list, logs, editor, templates and builder. The choice is saved in
the browser and applied on the next launch; on the first run the language is
picked from the browser locale.

## Features

- The bot list is stored in `data/bots.json` and survives restarts.
- 10 ready-made templates and a block builder with a live `bot.py` preview.
- Custom bot icons: 18 preset glyphs or an uploaded image (resized to 64×64
  PNG and kept inside `data/bots.json`).
- RU / EN interface switch with a remembered choice.
- Live log per bot: stdout, stderr and timestamped system messages; history is
  written to `data/logs/<id>.log`.
- Real-time statuses: Running / Idle / Exited / Crashed (with exit code).
- Start / Stop / Restart buttons; the whole process tree is stopped.
- Autostart when the app launches and auto-restart after a crash.
- A bot does not have to be a Python script: the app manages processes, so the
  interpreter field also accepts `node`, an `.exe`, etc.
- The server listens on `127.0.0.1` only: no firewall prompts and the UI is not
  reachable from the outside.
- Restrained monochrome styling without animations or neon.

## Data and security

- `data/bots.json` — bot names, paths, environment variables and tokens.
- `data/logs/` — file logs.
- Tokens and other secrets (keys, passwords, `*_HASH`) are masked in the UI but
  **stored locally in plain text** in `data/bots.json`. Do not publish the
  `data/` folder in public repositories and do not share it with third parties.
- The UI has no authentication because it is only reachable from this computer.
  Do not expose the port to the internet without understanding the consequences.
- File logs are not rotated: they grow during very long runs. Delete them with
  **Clear logs** or manually.

## Project layout

```
TeleDock/
├─ teledock.py        server + process manager (stdlib only)
├─ builder.py         bot.py generator for the builder
├─ templates.py       catalog of 10 starter templates
├─ TeleDock.pyw       launch without a console window
├─ start.bat          launch with a console (diagnostics)
├─ public/            interface (HTML/CSS/JS, no build step)
│  ├─ index.html
│  ├─ style.css
│  ├─ i18n.js         RU / EN strings
│  └─ app.js
├─ data/
│  ├─ bots.json       saved bot list (created automatically)
│  └─ logs/           per-bot file logs
└─ README.md
```

## Troubleshooting

- **Python not found** — install Python 3.9+ from python.org and enable
  "Add python.exe to PATH".
- **`TeleDock.pyw` opens nothing** — run `start.bat`, it shows the error;
  details also go to `data/teledock-error.log`.
- **A bot crashes immediately** — open its log in the terminal. Most often the
  dependencies are missing (Install requirements) or the wrong interpreter is
  selected.
- **Port is busy** — TeleDock picks the next free one automatically; the address
  is shown in the bottom-left corner.
- **venv is not found** — enter the path to `python.exe` manually in the Python
  interpreter field.
- **The tab is closed but bots keep running** — this is intentional: the server
  keeps working. Stop everything with Exit or `Ctrl+C` in the console.

---

# TeleDock — русская версия

Локальный менеджер Telegram-ботов: запускает их на вашем компьютере,
показывает живой лог и запоминает список между перезапусками.
Минималистичный монохромный интерфейс, без npm, без облака и без установки пакетов.

Внутри — 10 готовых шаблонов на aiogram 3, python-telegram-bot и pyTelegramBotAPI,
а также блочный конструктор, который собирает читаемый `bot.py` из галочек и полей.

**Языки:** [English](#teledock) · [Русский](#teledock--русская-версия)

## Кому это полезно

- **Разработчику, у которого несколько ботов.** Все боты в одном окне: видно,
  кто работает, кто упал и почему. Не нужно держать пять терминалов и вспоминать,
  в какой папке какой скрипт.
- **Тем, кто запускает ботов на своём ПК или домашнем сервере.** Один двойной
  клик — и все нужные боты поднялись, логи перед глазами, токены под рукой.
- **Тем, кто только начинает.** Встроенные шаблоны aiogram 3,
  python-telegram-bot и pyTelegramBotAPI создают рабочего эхо-бота, а кнопка
  установки зависимостей избавляет от возни с `pip` в терминале.
- **Тем, кто устал от «запустил и забыл».** При падении бота видно код выхода,
  историю логов и можно включить авто-перезапуск.

Не подходит как замена полноценному хостингу: это локальный инструмент для
разработки и небольших личных ботов, а не облачная платформа и не
многопользовательский сервис.

## Какие задачи закрывает

| Задача | Как решается |
|---|---|
| Запустить несколько ботов | Список ботов с кнопками Start / Stop / Restart |
| Не потерять конфигурацию | Список сохраняется в `data/bots.json` |
| Понять, почему бот упал | Живой лог (stdout, stderr, системные сообщения) и код выхода |
| Поднять бота после сбоя | Auto-restart с паузой 1 → 2 → 4 … 30 с (до 10 попыток) |
| Запускать всё при старте ПК | Галочка Autostart у каждого бота |
| Не искать Python из venv | Кнопка Detect venv находит `.venv`, `venv` или `env` |
| Проверить токен | Кнопка Check вызывает Telegram `getMe` и показывает `@username` |
| Поставить зависимости | Кнопка Install requirements выполняет `pip install -r requirements.txt` |
| Быстро начать нового бота | 10 шаблонов + Generate bot.py / Generate & install |
| Собрать бота без кода | Блочный конструктор собирает читаемый `bot.py` на aiogram 3 |
| Аккуратно всё остановить | Кнопка Exit гасит ботов и сам сервер |
| Работать на удобном языке | Кнопка RU / EN, выбор сохраняется |

## Что нужно

- Windows / macOS / Linux
- **Python 3.9+** — он всё равно нужен вашим ботам
- Больше ничего: сам TeleDock использует только стандартную библиотеку Python

## Запуск

Дважды кликните **`TeleDock.pyw`** — окно консоли не появится, браузер откроется
сам на `http://127.0.0.1:7331/`.

Другие способы:

```bat
start.bat            :: запуск с окном консоли (удобно для диагностики)
python teledock.py   :: то же самое из терминала
```

Остановить приложение: кнопка **Exit** в правом верхнем углу (два клика —
подтверждение). Она останавливает всех ботов и завершает сервер.
При запуске через `start.bat` то же самое делает `Ctrl+C`.

Если порт 7331 занят, TeleDock возьмёт следующий свободный (7332, 7333, …).
Актуальный адрес показан внизу слева.

## Как добавить бота

1. Нажмите **New bot**.
2. Введите имя. Иконка необязательна: выберите символ из пресетов или нажмите
   на превью / **Upload image**, чтобы поставить картинку (она обрезается до
   PNG 64×64 и сохраняется вместе с ботом).
3. **Script (.py)** — путь к вашему `.py` (кнопка **Browse** откроет файловый
   диалог).
4. **Working directory** — папка бота. Если оставить пустой, берётся папка
   скрипта.
5. **Python interpreter** — пусто = системный Python. Кнопка **Detect venv**
   сама найдёт `.venv`, `venv` или `env` в папке бота и подставит путь к
   `python.exe`.
6. **Bot token** — вставьте токен из @BotFather. **Check** проверит его через
   `getMe` и покажет `@username`. После сохранения токен маскируется в интерфейсе.
7. Остальные переменные окружения — через **Add variable**.
8. Флажки **Autostart on app launch** (поднимать бота при запуске TeleDock) и
   **Auto-restart on crash** (перезапуск при падении).
9. **Save bot** → в карточке бота нажмите **Start**.

Если у бота есть `requirements.txt`, кнопка **Install requirements** выполнит
`pip install -r requirements.txt` в его папке выбранным интерпретатором.

Хотите готовый скелет? Выберите шаблон и нажмите **Generate bot.py** — рядом
со скриптом появятся `bot.py` и `requirements.txt` с рабочим ботом.
**Generate & install** сразу выполнит `pip install -r requirements.txt`.
Если папки ещё нет, включите **Create folder if missing** — TeleDock создаст её
вместе с `bot.py`.

## Шаблоны

В селекторе **Starter template** десять готовых ботов. Описание и зависимости
показываются под селектором, поэтому не нужно открывать исходники, чтобы понять,
что получится.

| Шаблон | Категория | Что делает | Зависимости |
|---|---|---|---|
| **Blank skeleton (aiogram 3)** | Basics | Минимальный бот: токен, логирование и polling | `aiogram>=3.13,<4` |
| **Echo bot (aiogram 3)** | Basics | Приветствие на `/start` и повтор текста | `aiogram>=3.13,<4` |
| **Reply keyboard menu (aiogram 3)** | Basics | Постоянная клавиатура About / Help / Ping | `aiogram>=3.13,<4` |
| **Inline buttons (aiogram 3)** | Interface | Инлайн-клавиатура на `/menu` и callback-ответы | `aiogram>=3.13,<4` |
| **Step-by-step form (aiogram 3)** | Interface | FSM-опрос: имя и город, затем итог | `aiogram>=3.13,<4` |
| **SQLite users (aiogram 3)** | Data & utilities | Сохраняет пользователей в `bot.db`, счётчик в `/stats` | `aiogram>=3.13,<4`, `aiosqlite>=0.20` |
| **Reminders (aiogram 3)** | Data & utilities | Отложенные сообщения: `/remind 10m купить молоко` | `aiogram>=3.13,<4` |
| **Echo bot (python-telegram-bot)** | Other libraries | Тот же эхо-бот на PTB 21+ | `python-telegram-bot>=21,<23` |
| **Inline buttons (python-telegram-bot)** | Other libraries | Инлайн-кнопки и callback на PTB 21+ | `python-telegram-bot>=21,<23` |
| **Echo bot (pyTelegramBotAPI)** | Other libraries | Тот же эхо-бот на pyTelegramBotAPI | `pyTelegramBotAPI>=4.20` |

Шаблоны — обычные `.py`-файлы: после генерации их можно свободно править, а
`requirements.txt` не перезаписывает уже добавленные вами зависимости.

## Конструктор ботов

**Build from blocks** в окне бота открывает конструктор: слева блоки с полями,
справа — живой предпросмотр `bot.py`. Конструктор не запускает бота сам и не
прячет код: на выходе получается обычный читаемый файл на aiogram 3, который
можно дальше редактировать руками.

Блоки:

- **Приветствие `/start`** — обязательный, первое сообщение пользователю.
- **`/help`** — справочный текст.
- **Свои команды** — список `/команда` → ответ.
- **Клавиатура под полем ввода** — постоянные кнопки с ответами.
- **Инлайн-кнопки** — кнопки в сообщении по `/menu`.
- **Пошаговая форма** — вопросы по очереди и итоговое сообщение с `{ключами}`.
- **Пользователи в SQLite** — таблица пользователей и `/stats` (стандартный
  `sqlite3`, без лишних зависимостей).
- **Напоминания** — `/remind 10m текст`.
- **Рассылка админа** — одно сообщение всем сохранённым пользователям; требует
  SQLite и id админа в переменной окружения (по умолчанию `ADMIN_ID`).
- **Эхо** — всегда последний блок, повторяет необработанный текст.

Конструктор проверяет конфигурацию: обязательный `/start`, уникальные команды,
зарезервированные `/start`, `/help`, `/cancel`, `/menu`, корректные
`{placeholders}` в финале формы и наличие SQLite для рассылки. Если бот уже
существовал, старый `bot.py` сохраняется как `bot.py.bak`, а конфигурация
конструктора — в `data/bots.json`, поэтому **Edit in builder** открывает бота
с прежними настройками.

## Язык интерфейса

Кнопка **RU / EN** в правом верхнем углу переключает язык всего интерфейса:
списка ботов, логов, редактора, шаблонов и конструктора. Выбор сохраняется в
браузере и применяется при следующем запуске; при первом открытии язык
подбирается по языку браузера.

## Возможности

- Список ботов сохраняется в `data/bots.json` и переживает перезапуск.
- 10 готовых шаблонов и блочный конструктор с живым предпросмотром `bot.py`.
- Кастомные иконки ботов: 18 пресетов или загруженная картинка (обрезается до
  PNG 64×64 и хранится в `data/bots.json`).
- Переключение языка интерфейса RU / EN с сохранением выбора.
- Живой лог каждого бота: stdout, stderr и системные сообщения с временем;
  история пишется в `data/logs/<id>.log`.
- Статусы в реальном времени: Running / Idle / Exited / Crashed (с кодом выхода).
- Start / Stop / Restart по кнопке; остановка всего дерева процессов.
- Автозапуск при старте приложения и авто-перезапуск при падении.
- Ботом может быть не только Python-скрипт: приложение управляет процессами,
  поэтому в поле интерпретатора можно указать `node`, `.exe` и т.п.
- Сервер слушает только `127.0.0.1`: брандмауэр не спрашивает разрешений,
  снаружи интерфейс недоступен.
- Сдержанное монохромное оформление без анимаций и неона.

## Данные и безопасность

- `data/bots.json` — имена, пути, переменные окружения и токены ботов.
- `data/logs/` — файловые логи.
- Токены и другие секреты (ключи, пароли, `*_HASH`) маскируются в интерфейсе,
  но **хранятся локально в открытом виде** в `data/bots.json`.
  Не выкладывайте папку `data/` в публичные репозитории и не передавайте её
  третьим лицам.
- Интерфейс не имеет авторизации, потому что доступен только с этого компьютера.
  Не пробрасывайте порт наружу без понимания последствий.
- Файловые логи не ротируются: при очень долгой работе они растут. Удалять их
  можно кнопкой **Clear logs** или вручную.

## Структура

```
TeleDock/
├─ teledock.py        сервер + менеджер процессов (только stdlib)
├─ builder.py         генератор bot.py для конструктора
├─ templates.py       каталог 10 готовых шаблонов
├─ TeleDock.pyw       запуск без окна консоли
├─ start.bat          запуск с консолью (диагностика)
├─ public/            интерфейс (HTML/CSS/JS, без сборки)
│  ├─ index.html
│  ├─ style.css
│  ├─ i18n.js         строки RU / EN
│  └─ app.js
├─ data/
│  ├─ bots.json       сохранённый список ботов (создаётся автоматически)
│  └─ logs/           файловые логи ботов
└─ README.md
```

## Если что-то не так

- **Python не найден** — установите Python 3.9+ с python.org и включите
  «Add python.exe to PATH».
- **`TeleDock.pyw` ничего не открывает** — запустите `start.bat`, он покажет
  ошибку; подробности также пишутся в `data/teledock-error.log`.
- **Бот сразу Crashed** — откройте лог в терминале. Чаще всего не установлены
  зависимости (Install requirements) или выбран не тот интерпретатор.
- **Порт занят** — TeleDock сам возьмёт следующий свободный; адрес виден внизу
  слева.
- **Не находится venv** — укажите путь к `python.exe` вручную в поле
  Python interpreter.
- **Вкладка закрыта, а боты работают** — так и задумано: сервер продолжает
  работать. Остановить всё можно кнопкой Exit или `Ctrl+C` в консоли.
