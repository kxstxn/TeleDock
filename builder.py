"""
Block-based bot builder for TeleDock.

The builder turns a JSON-ish config made of typed blocks into a readable
aiogram 3 bot.py. It never writes files itself: teledock.py does that.

Target: Python 3.9+, aiogram 3. Only the standard library is used here.
"""

import copy
import json
import re

BUILDER_VERSION = 1
FRAMEWORK = "aiogram3"
REQUIREMENTS = "aiogram>=3.13,<4\n"

RESERVED_COMMANDS = {"start", "help", "cancel", "menu"}

COMMAND_RE = re.compile(r"^[a-z0-9_]{1,32}$")
KEY_RE = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
PLACEHOLDER_RE = re.compile(r"\{([a-z][a-z0-9_]*)\}")


class BuilderError(ValueError):
    pass


BLOCKS = [
    {
        "id": "start",
        "label": "/start greeting",
        "category": "Messages",
        "description": "The first message a user gets after pressing Start.",
        "required": True,
        "fields": [
            {
                "key": "welcome",
                "label": "Greeting text",
                "type": "textarea",
                "required": True,
                "default": "Hi! I am your new bot. Send /help to see what I can do.",
            },
        ],
    },
    {
        "id": "help",
        "label": "/help",
        "category": "Messages",
        "description": "A help message for the /help command.",
        "fields": [
            {"key": "enabled", "label": "Enable /help", "type": "checkbox", "default": False},
            {
                "key": "text",
                "label": "Help text",
                "type": "textarea",
                "default": "Available commands:\n/start - start the bot\n/help - this message",
            },
        ],
    },
    {
        "id": "commands",
        "label": "Custom commands",
        "category": "Messages",
        "description": "Your own /commands with fixed replies.",
        "fields": [
            {"key": "enabled", "label": "Enable custom commands", "type": "checkbox", "default": False},
            {
                "key": "items",
                "label": "Commands",
                "type": "rows",
                "min": 1,
                "max": 20,
                "default": [{"command": "ping", "reply": "Pong!"}],
                "columns": [
                    {"key": "command", "label": "Command", "placeholder": "ping"},
                    {"key": "reply", "label": "Reply", "placeholder": "Pong!"},
                ],
            },
        ],
    },
    {
        "id": "replyMenu",
        "label": "Reply keyboard",
        "category": "Keyboards",
        "description": "Persistent buttons under the message box.",
        "fields": [
            {"key": "enabled", "label": "Enable reply keyboard", "type": "checkbox", "default": False},
            {
                "key": "title",
                "label": "Intro text before the keyboard",
                "type": "text",
                "default": "Pick an item in the menu below.",
            },
            {
                "key": "buttons",
                "label": "Buttons",
                "type": "rows",
                "min": 1,
                "max": 12,
                "default": [
                    {"label": "About", "reply": "This bot was built with TeleDock."},
                    {"label": "Help", "reply": "Use the buttons below to talk to me."},
                ],
                "columns": [
                    {"key": "label", "label": "Button", "placeholder": "About"},
                    {"key": "reply", "label": "Reply", "placeholder": "About this bot ..."},
                ],
            },
        ],
    },
    {
        "id": "inlineMenu",
        "label": "Inline keyboard",
        "category": "Keyboards",
        "description": "Buttons attached to a /menu message.",
        "fields": [
            {"key": "enabled", "label": "Enable inline keyboard", "type": "checkbox", "default": False},
            {
                "key": "title",
                "label": "Message above the buttons",
                "type": "text",
                "default": "Pick an option:",
            },
            {
                "key": "buttons",
                "label": "Buttons",
                "type": "rows",
                "min": 1,
                "max": 12,
                "default": [
                    {"label": "Say hello", "answer": "Hello! Nice to see you."},
                    {"label": "About", "answer": "This bot was built with TeleDock."},
                ],
                "columns": [
                    {"key": "label", "label": "Button", "placeholder": "About"},
                    {"key": "answer", "label": "Answer", "placeholder": "About this bot ..."},
                ],
            },
        ],
    },
    {
        "id": "form",
        "label": "Step-by-step form",
        "category": "Scenarios",
        "description": "Asks a few questions one by one and prints a summary.",
        "fields": [
            {"key": "enabled", "label": "Enable form", "type": "checkbox", "default": False},
            {"key": "command", "label": "Start command", "type": "text", "default": "form"},
            {
                "key": "finish",
                "label": "Final message (use {key} placeholders)",
                "type": "textarea",
                "default": "Thanks, {name}! I saved your answer.",
            },
            {
                "key": "steps",
                "label": "Questions",
                "type": "rows",
                "min": 1,
                "max": 5,
                "default": [
                    {"key": "name", "question": "What is your name?", "kind": "text"},
                ],
                "columns": [
                    {"key": "key", "label": "Field", "placeholder": "name"},
                    {"key": "question", "label": "Question", "placeholder": "What is your name?"},
                    {"key": "kind", "label": "Type", "placeholder": "text"},
                ],
            },
        ],
    },
    {
        "id": "sqlite",
        "label": "SQLite users",
        "category": "Data",
        "description": "Saves every user in bot.db and enables /stats.",
        "fields": [
            {"key": "enabled", "label": "Enable SQLite storage", "type": "checkbox", "default": False},
            {"key": "path", "label": "Database file", "type": "text", "default": "bot.db"},
        ],
    },
    {
        "id": "reminders",
        "label": "Reminders",
        "category": "Scenarios",
        "description": "Schedules messages with /remind 10m buy milk.",
        "fields": [
            {"key": "enabled", "label": "Enable reminders", "type": "checkbox", "default": False},
        ],
    },
    {
        "id": "broadcast",
        "label": "Admin broadcast",
        "category": "Data",
        "description": "Lets the admin send one message to every saved user. Requires SQLite.",
        "fields": [
            {"key": "enabled", "label": "Enable broadcast", "type": "checkbox", "default": False},
            {"key": "adminEnv", "label": "Environment variable with admin id", "type": "text", "default": "ADMIN_ID"},
        ],
    },
    {
        "id": "echo",
        "label": "Echo",
        "category": "Messages",
        "description": "Repeats any text that is not handled by other blocks. Always last.",
        "fields": [
            {"key": "enabled", "label": "Enable echo", "type": "checkbox", "default": True},
            {"key": "prefix", "label": "Prefix before the echoed text", "type": "text", "default": ""},
        ],
    },
]


# ---------------------------------------------------------------------------
# config handling
# ---------------------------------------------------------------------------

def block_map():
    return {b["id"]: b for b in BLOCKS}


def default_config():
    cfg = {}
    for block in BLOCKS:
        item = {}
        for field in block["fields"]:
            item[field["key"]] = copy.deepcopy(field.get("default"))
        cfg[block["id"]] = item
    return cfg


def _as_text(value, limit=4000):
    return ("" if value is None else str(value)).replace("\r\n", "\n").strip()[:limit]


def _as_bool(value, default=False):
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in ("1", "true", "yes", "on")
    return default


def _as_rows(value, field):
    if not isinstance(value, list):
        value = []
    rows = []
    for raw in value:
        if not isinstance(raw, dict):
            continue
        row = {}
        for column in field.get("columns", []):
            row[column["key"]] = _as_text(raw.get(column["key"]), 500)
        rows.append(row)
    return rows


def normalize(config):
    """Merge user config over defaults and validate it. Raises BuilderError."""
    base = default_config()
    if config is not None and not isinstance(config, dict):
        raise BuilderError("Builder config must be an object")

    for block in BLOCKS:
        incoming = (config or {}).get(block["id"])
        if not isinstance(incoming, dict):
            continue
        target = base[block["id"]]
        for field in block["fields"]:
            key = field["key"]
            if key not in incoming:
                continue
            value = incoming[key]
            kind = field["type"]
            if kind == "checkbox":
                target[key] = _as_bool(value, field.get("default", False))
            elif kind == "textarea":
                target[key] = _as_text(value, 4000)
            elif kind == "text":
                target[key] = _as_text(value, 200)
            elif kind == "rows":
                target[key] = _as_rows(value, field)
    cfg = base

    errors = []
    if not cfg["start"]["welcome"]:
        errors.append("The /start greeting cannot be empty.")

    if cfg["help"]["enabled"] and not cfg["help"]["text"]:
        errors.append("The /help text cannot be empty.")

    if cfg["commands"]["enabled"]:
        items = cfg["commands"]["items"]
        if not items:
            errors.append("Add at least one custom command or disable the block.")
        seen = set()
        for index, item in enumerate(items, 1):
            name = item.get("command", "").lstrip("/").strip()
            if not COMMAND_RE.match(name):
                errors.append("Command #%s must match [a-z0-9_], 1-32 chars." % index)
            elif name in RESERVED_COMMANDS:
                errors.append("Command /%s is reserved by the builder." % name)
            elif name in seen:
                errors.append("Command /%s is duplicated." % name)
            seen.add(name)
            item["command"] = name
            if not item.get("reply"):
                errors.append("Command /%s needs a reply." % (name or index))

    if cfg["commands"]["enabled"]:
        reserved = set(RESERVED_COMMANDS)
        if cfg["reminders"]["enabled"]:
            reserved.add("remind")
        if cfg["sqlite"]["enabled"]:
            reserved.add("stats")
        if cfg["broadcast"]["enabled"]:
            reserved.add("broadcast")
        if cfg["form"]["enabled"]:
            reserved.add(cfg["form"]["command"])
        items = cfg["commands"]["items"]
        if not items:
            errors.append("Add at least one custom command or disable the block.")
        seen = set()
        for index, item in enumerate(items, 1):
            name = item.get("command", "").lstrip("/").strip()
            if not COMMAND_RE.match(name):
                errors.append("Command #%s must match [a-z0-9_], 1-32 chars." % index)
            elif name in reserved:
                errors.append("Command /%s is reserved by the builder." % name)
            elif name in seen:
                errors.append("Command /%s is duplicated." % name)
            seen.add(name)
            item["command"] = name
            if not item.get("reply"):
                errors.append("Command /%s needs a reply." % (name or index))

    reply_buttons = cfg["replyMenu"]["buttons"]
    if cfg["replyMenu"]["enabled"]:
        labels = set()
        if not reply_buttons:
            errors.append("Add at least one reply button or disable the reply keyboard.")
        for item in reply_buttons:
            label = item.get("label", "").strip()
            if not label:
                errors.append("Every reply button needs a label.")
            elif label in labels:
                errors.append("Reply button %r is duplicated." % label)
            labels.add(label)
            if not item.get("reply"):
                errors.append("Reply button %r needs a reply." % (label or "?"))

    inline_buttons = cfg["inlineMenu"]["buttons"]
    if cfg["inlineMenu"]["enabled"]:
        if not inline_buttons:
            errors.append("Add at least one inline button or disable the inline keyboard.")
        for item in inline_buttons:
            if not item.get("label"):
                errors.append("Every inline button needs a label.")
            if not item.get("answer"):
                errors.append("Inline button %r needs an answer." % (item.get("label") or "?"))

    if cfg["form"]["enabled"]:
        builtin = set(RESERVED_COMMANDS)
        if cfg["reminders"]["enabled"]:
            builtin.add("remind")
        if cfg["sqlite"]["enabled"]:
            builtin.add("stats")
        if cfg["broadcast"]["enabled"]:
            builtin.add("broadcast")
        command = cfg["form"]["command"].lstrip("/").strip()
        if not COMMAND_RE.match(command):
            errors.append("Form command must match [a-z0-9_], 1-32 chars.")
        elif command in builtin:
            errors.append("Form command /%s is reserved; pick another name." % command)
        cfg["form"]["command"] = command
        steps = cfg["form"]["steps"]
        if not steps:
            errors.append("The form needs at least one question.")
        keys = set()
        for item in steps:
            key = (item.get("key") or "").strip()
            if not KEY_RE.match(key):
                errors.append("Form field %r must be a snake_case identifier." % (key or "?"))
            elif key in keys:
                errors.append("Form field %r is duplicated." % key)
            keys.add(key)
            if not item.get("question"):
                errors.append("Form field %r needs a question." % (key or "?"))
            kind = (item.get("kind") or "text").strip().lower()
            if kind not in ("text", "number"):
                errors.append("Form field %r must be text or number." % (key or "?"))
            item["kind"] = kind
        finish = cfg["form"]["finish"]
        if not finish:
            errors.append("The final form message cannot be empty.")
        used = PLACEHOLDER_RE.findall(finish)
        for placeholder in used:
            if placeholder not in keys:
                errors.append("Final message uses {%s}, but there is no such field." % placeholder)
        leftover = PLACEHOLDER_RE.sub("", finish)
        if "{" in leftover or "}" in leftover:
            errors.append("Final message has an invalid placeholder (use {field}).")

    if cfg["sqlite"]["enabled"]:
        path = cfg["sqlite"]["path"]
        if not path or "/" in path or "\\" in path:
            errors.append("Database file must be a plain file name such as bot.db.")
    if cfg["broadcast"]["enabled"]:
        if not cfg["sqlite"]["enabled"]:
            errors.append("Admin broadcast needs the SQLite users block.")
        if not cfg["broadcast"]["adminEnv"]:
            errors.append("Set the admin environment variable name.")

    if errors:
        raise BuilderError("\n".join(errors))
    return cfg


# ---------------------------------------------------------------------------
# code generation
# ---------------------------------------------------------------------------

def q(value):
    return json.dumps("" if value is None else str(value), ensure_ascii=False)


def _rows_grid(items, builder, per_row):
    rows = []
    for start in range(0, len(items), per_row):
        chunk = items[start:start + per_row]
        rows.append("[" + ", ".join(builder(item) for item in chunk) + "]")
    return rows


def render(config, name=""):
    cfg = normalize(config)

    sql = cfg["sqlite"]["enabled"]
    form = cfg["form"]["enabled"]
    reminders = cfg["reminders"]["enabled"]
    broadcast = cfg["broadcast"]["enabled"]
    inline = cfg["inlineMenu"]["enabled"]
    reply = cfg["replyMenu"]["enabled"]
    echo = cfg["echo"]["enabled"]
    commands = cfg["commands"]["enabled"]
    help_enabled = cfg["help"]["enabled"]
    warnings = []

    lines = []

    def a(text=""):
        lines.append(text)

    title = "Telegram bot" + ((" - " + name) if name else "") + "."
    a('"""%s Generated by TeleDock; edit freely."""' % title.replace('"', "'"))
    a()
    a("import asyncio")
    if sql:
        a("import sqlite3")
    a("import logging")
    a("import os")
    if reminders:
        a("import re")
    a()
    a("from aiogram import Bot, Dispatcher, F")
    filters = ["Command", "CommandStart", "StateFilter"]
    a("from aiogram.filters import " + ", ".join(filters))
    if form:
        a("from aiogram.fsm.context import FSMContext")
        a("from aiogram.fsm.state import State, StatesGroup")
    types = ["Message"]
    if inline:
        types.extend(["CallbackQuery", "InlineKeyboardButton", "InlineKeyboardMarkup"])
    if reply:
        types.extend(["KeyboardButton", "ReplyKeyboardMarkup"])
    a("from aiogram.types import " + ", ".join(sorted(types)))
    a()
    a('TOKEN = os.environ.get("BOT_TOKEN", "").strip()')
    a()
    a("dp = Dispatcher()")
    a()

    # constants
    a("WELCOME = " + q(cfg["start"]["welcome"]))
    a()
    if help_enabled:
        a("HELP_TEXT = " + q(cfg["help"]["text"]))
        a()

    custom = []
    if commands:
        for item in cfg["commands"]["items"]:
            custom.append((item["command"], item["reply"]))

    if reply:
        labels = [item["label"] for item in cfg["replyMenu"]["buttons"]]
        rows = _rows_grid(
            labels,
            lambda label: "KeyboardButton(text=%s)" % q(label),
            3,
        )
        a("REPLY_MENU = ReplyKeyboardMarkup(")
        a("    keyboard=[")
        for row in rows:
            a("        " + row + ",")
        a("    ],")
        a("    resize_keyboard=True,")
        a(")")
        a()

    inline_answers = []
    if inline:
        for index, item in enumerate(cfg["inlineMenu"]["buttons"]):
            inline_answers.append(("b%s" % index, item["answer"]))
        a("INLINE_ANSWERS = {")
        for data, answer in inline_answers:
            a("    %s: %s," % (q(data), q(answer)))
        a("}")
        a()

    if sql:
        a("DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), %s)" % q(cfg["sqlite"]["path"]))
        a()
        a()
        a("def db_init():")
        a("    with sqlite3.connect(DB_PATH) as db:")
        a("        db.execute(")
        a('            "CREATE TABLE IF NOT EXISTS users ("')
        a('            "user_id INTEGER PRIMARY KEY, "')
        a('            "username TEXT, "')
        a('            "first_name TEXT, "')
        a('            "created_at TEXT DEFAULT CURRENT_TIMESTAMP)"')
        a("        )")
        a()
        a()
        a("def db_save_user(user):")
        a("    if user is None:")
        a("        return")
        a("    with sqlite3.connect(DB_PATH) as db:")
        a("        db.execute(")
        a('            "INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?) "')
        a('            "ON CONFLICT(user_id) DO UPDATE SET "')
        a('            "username = excluded.username, first_name = excluded.first_name",')
        a("            (user.id, user.username or \"\", user.first_name or \"\"),")
        a("        )")
        a()
        a()
        a("def db_count_users():")
        a("    with sqlite3.connect(DB_PATH) as db:")
        a("        row = db.execute(\"SELECT COUNT(*) FROM users\").fetchone()")
        a("    return row[0] if row else 0")
        a()
        if broadcast:
            a()
            a("def db_all_ids():")
            a("    with sqlite3.connect(DB_PATH) as db:")
            a("        rows = db.execute(\"SELECT user_id FROM users\").fetchall()")
            a("    return [row[0] for row in rows]")
            a()

    if broadcast:
        a("ADMIN_ID = os.environ.get(%s, \"\").strip()" % q(cfg["broadcast"]["adminEnv"]))
        a()

    if form:
        a()
        a("class Form(StatesGroup):")
        for item in cfg["form"]["steps"]:
            a("    %s = State()" % item["key"])
        a()

    # start handler
    a()
    a("@dp.message(CommandStart(), StateFilter(None))")
    a("async def cmd_start(message: Message):")
    if sql:
        a("    db_save_user(message.from_user)")
    a("    await message.answer(WELCOME" + (", reply_markup=REPLY_MENU)" if reply else ")"))
    a()

    if help_enabled:
        a()
        a("@dp.message(Command(\"help\"), StateFilter(None))")
        a("async def cmd_help(message: Message):")
        a("    await message.answer(HELP_TEXT)")
        a()

    for index, (command, reply_text) in enumerate(custom, 1):
        a()
        a("@dp.message(Command(%s), StateFilter(None))" % q(command))
        a("async def cmd_custom_%s(message: Message):" % index)
        a("    await message.answer(%s)" % q(reply_text))
        a()

    if reply:
        for index, item in enumerate(cfg["replyMenu"]["buttons"], 1):
            a()
            a("@dp.message(F.text == %s, StateFilter(None))" % q(item["label"]))
            a("async def reply_menu_%s(message: Message):" % index)
            a("    await message.answer(%s)" % q(item["reply"]))
            a()

    if inline:
        a()
        a("@dp.message(Command(\"menu\"), StateFilter(None))")
        a("async def cmd_menu(message: Message):")
        a("    keyboard = InlineKeyboardMarkup(")
        a("        inline_keyboard=[")
        for data, item in zip([d for d, _ in inline_answers], cfg["inlineMenu"]["buttons"]):
            a("            [InlineKeyboardButton(text=%s, callback_data=%s)]," % (q(item["label"]), q(data)))
        a("        ]")
        a("    )")
        a("    await message.answer(%s, reply_markup=keyboard)" % q(cfg["inlineMenu"]["title"]))
        a()
        a()
        a("@dp.callback_query(F.data.in_(tuple(INLINE_ANSWERS)))")
        a("async def on_callback(callback: CallbackQuery):")
        a("    await callback.answer()")
        a("    await callback.message.answer(INLINE_ANSWERS[callback.data])")
        a()
    elif reply:
        a()
        a("@dp.message(Command(\"menu\"), StateFilter(None))")
        a("async def cmd_menu(message: Message):")
        a("    await message.answer(%s, reply_markup=REPLY_MENU)" % q(cfg["replyMenu"]["title"]))
        a()

    if form:
        steps = cfg["form"]["steps"]
        finish = cfg["form"]["finish"]
        command = cfg["form"]["command"]
        a()
        a("@dp.message(Command(\"cancel\"), StateFilter(\"*\"))")
        a("async def cmd_cancel(message: Message, state: FSMContext):")
        a("    await state.clear()")
        a('    await message.answer("Cancelled.")')
        a()
        a()
        a("@dp.message(Command(%s), StateFilter(None))" % q(command))
        a("async def form_start(message: Message, state: FSMContext):")
        a("    await state.clear()")
        a("    await state.set_state(Form.%s)" % steps[0]["key"])
        a("    await message.answer(%s)" % q(steps[0]["question"]))
        a()
        for index, step in enumerate(steps):
            key = step["key"]
            kind = step["kind"]
            last = index == len(steps) - 1
            nxt = None if last else steps[index + 1]
            a()
            a("@dp.message(Form.%s)" % key)
            a("async def form_step_%s(message: Message, state: FSMContext):" % key)
            a('    value = (message.text or "").strip()')
            a("    if not value:")
            a("        await message.answer(%s)" % q("Please send a text answer."))
            a("        return")
            if kind == "number":
                a("    if not re.fullmatch(r\"-?\\d+\", value):")
                a("        await message.answer(%s)" % q("Please send a number."))
                a("        return")
            a("    await state.update_data(%s=value)" % key)
            if last:
                a("    data = await state.get_data()")
                a("    await state.clear()")
                a("    await message.answer(%s.format_map(data))" % q(finish))
            else:
                a("    await state.set_state(Form.%s)" % nxt["key"])
                a("    await message.answer(%s)" % q(nxt["question"]))
            a()

    if reminders:
        a()
        a("TASKS = set()")
        a()
        a()
        a("def parse_delay(raw):")
        a('    raw = (raw or "").strip().lower()')
        a("    match = re.fullmatch(r\"(\\d+)([smh]?)\", raw)")
        a("    if not match:")
        a("        return None")
        a("    amount = int(match.group(1))")
        a("    unit = match.group(2) or \"s\"")
        a("    return amount * {\"s\": 1, \"m\": 60, \"h\": 3600}[unit]")
        a()
        a()
        a("async def send_later(chat_id, delay, text, bot):")
        a("    await asyncio.sleep(delay)")
        a('    await bot.send_message(chat_id, "Reminder: " + text)')
        a()
        a()
        a("@dp.message(Command(\"remind\"), StateFilter(None))")
        a("async def cmd_remind(message: Message):")
        a('    parts = (message.text or "").split(maxsplit=2)')
        a("    if len(parts) < 3:")
        a('        await message.answer("Usage: /remind 10m buy milk")')
        a("        return")
        a("    delay = parse_delay(parts[1])")
        a("    if delay is None or delay <= 0 or delay > 86400:")
        a('        await message.answer("Time must look like 30s, 10m or 2h (max 24h).")')
        a("        return")
        a("    task = asyncio.create_task(send_later(message.chat.id, delay, parts[2], message.bot))")
        a("    TASKS.add(task)")
        a("    task.add_done_callback(TASKS.discard)")
        a('    await message.answer("Reminder set for " + parts[1] + ".")')
        a()

    if sql:
        a()
        a("@dp.message(Command(\"stats\"), StateFilter(None))")
        a("async def cmd_stats(message: Message):")
        a("    total = db_count_users()")
        a('    await message.answer("Users in database: " + str(total))')
        a()

    if broadcast:
        a()
        a("@dp.message(Command(\"broadcast\"), StateFilter(None))")
        a("async def cmd_broadcast(message: Message):")
        a("    sender = message.from_user.id if message.from_user else 0")
        a("    if not ADMIN_ID or str(sender) != ADMIN_ID:")
        a('        await message.answer("Only the admin can use this command.")')
        a("        return")
        a('    text = (message.text or "").partition(" ")[2].strip()')
        a("    if not text:")
        a('        await message.answer("Usage: /broadcast your message")')
        a("        return")
        a("    sent = 0")
        a("    for user_id in db_all_ids():")
        a("        try:")
        a("            await message.bot.send_message(user_id, text)")
        a("            sent += 1")
        a("        except Exception:")
        a("            continue")
        a('    await message.answer("Sent to " + str(sent) + " users.")')
        a()

    if echo:
        prefix = cfg["echo"]["prefix"]
        a()
        a("@dp.message(F.text, StateFilter(None))")
        a("async def echo(message: Message):")
        if prefix:
            a("    await message.answer(%s + message.text)" % q(prefix))
        else:
            a("    await message.answer(message.text)")
        a()

    a()
    a()
    a("async def main():")
    a('    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")')
    a("    if not TOKEN:")
    a('        raise SystemExit("BOT_TOKEN is not set. Add the token in TeleDock.")')
    if sql:
        a("    db_init()")
    a("    bot = Bot(token=TOKEN)")
    a('    logging.info("Starting bot ...")')
    a("    await dp.start_polling(bot)")
    a()
    a()
    a('if __name__ == "__main__":')
    a("    try:")
    a("        asyncio.run(main())")
    a("    except (KeyboardInterrupt, SystemExit) as exc:")
    a('        logging.info("Bot stopped: %s", exc)')
    a()

    if form and reminders:
        warnings.append("Form text handlers run before /remind, but /remind still works because commands are checked first.")
    if broadcast:
        warnings.append("Set %s in the bot environment, otherwise /broadcast refuses to send." % cfg["broadcast"]["adminEnv"])

    return "\n".join(lines), REQUIREMENTS, warnings


def preview(config, name=""):
    code, requirements, warnings = render(config, name)
    return {
        "code": code,
        "requirements": requirements,
        "warnings": warnings,
    }


def meta_list():
    return [
        {
            "id": block["id"],
            "label": block["label"],
            "category": block["category"],
            "description": block["description"],
            "required": bool(block.get("required")),
            "fields": block["fields"],
        }
        for block in BLOCKS
    ]
