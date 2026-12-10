"use strict";

/* Flat UI strings. The interface language is stored in localStorage. */

const I18N = {
  en: {
    brandTag: "Telegram bot manager",
    searchPlaceholder: "Search bots",
    exit: "Exit",
    exitConfirm: "Confirm exit?",
    exitStopping: "Stopping...",
    exitTitle: "Stop all bots and shut TeleDock down",
    newBot: "New bot",
    langTitle: "Switch interface language (EN / RU)",

    connected: "Connected",
    offline: "Offline",
    runningLabel: "running",
    totalLabel: "total",
    versionShort: "v",
    pythonLabel: "Python",

    noBotsAdded: "No bots added.",
    noMatch: "No bots match your search.",
    serverUnreachable: "Server unreachable: ",

    noBotSelected: "No bot selected",
    selectBotHint: "Select a bot or add a new one.",
    start: "Start",
    stop: "Stop",
    restart: "Restart",
    clearLogs: "Clear logs",
    edit: "Edit",
    lines: "lines",
    restartsCount: "restarts: {n}",
    emptyNoneTitle: "No bots yet",
    emptyNoneHint: "Add your first bot to get started.",
    emptyIdleTitle: "No output yet",
    emptyIdleHint: "Start the bot to see its logs here.",

    statusRunning: "Running",
    statusIdle: "Idle",
    statusStarting: "Starting",
    statusExited: "Exited",
    statusCrashed: "Crashed",
    exitCodeSuffix: " (exit {code})",

    modalNew: "New bot",
    modalEdit: "Edit bot",
    nameLabel: "Name",
    iconLabel: "Icon",
    iconHint: "pick a preset or upload an image",
    iconUploadHint: "Upload an image for this bot",
    uploadIcon: "Upload image",
    resetIcon: "Reset",
    iconProcessing: "Processing the image ...",
    iconImageReady: "Image ready. It will be saved with the bot.",
    iconBadType: "Choose an image file.",
    iconTooLarge: "Image is too large (max 4 MB).",
    iconReadFailed: "Could not read this image.",
    scriptLabel: "Script (.py)",
    browse: "Browse",
    cwdLabel: "Working directory",
    open: "Open",
    pythonInterpreter: "Python interpreter",
    pythonHint: "leave empty to use the system Python",
    detectVenv: "Detect venv",
    tokenLabel: "Bot token",
    tokenHint: "stored locally · masked after saving",
    check: "Check",
    envLabel: "Environment variables",
    addVar: "Add variable",
    envKeyPlaceholder: "KEY",
    envValuePlaceholder: "value",
    removeVar: "remove variable",
    autostartLabel: "Autostart on app launch",
    autoRestartLabel: "Auto-restart on crash",
    templateLabel: "Starter template",
    genBtn: "Generate bot.py",
    genInstallBtn: "Generate & install",
    installReqsBtn: "Install requirements",
    buildBlocksBtn: "Build from blocks",
    editBuilderBtn: "Edit in builder",
    createDirLabel: "Create folder if missing",
    deleteBot: "Delete bot",
    confirmDelete: "Confirm delete?",
    cancel: "Cancel",
    saveBot: "Save bot",
    saving: "Saving...",
    requiresPrefix: "Requires: ",

    builderTitle: "Bot builder",
    builderEditTitle: "Edit bot in builder",
    builderName: "Name",
    builderFolder: "Folder",
    builderToken: "Bot token",
    builderTokenHint: "optional now",
    builderPython: "Python interpreter",
    builderPythonPlaceholder: "leave empty for the system Python",
    builderCreateDir: "Create folder if missing",
    builderAutostart: "Autostart",
    builderAutoRestart: "Auto-restart",
    builderCancel: "Cancel",
    builderGen: "Generate bot.py",
    builderGenInstall: "Generate & install",
    builderGenerating: "Generating...",
    builderInstalling: "Installing...",
    tokenKeepHint: "leave empty to keep the saved token",
    addRow: "Add row",
    removeRow: "Remove row",
    previewUpdates: "Preview updates as you edit.",
    previewUpdating: "Updating preview ...",
    minRows: "This block needs at least {n} row(s).",

    nameRequired: "Bot name is required",
    scriptRequired: "Script path is required",
    botAdded: "Bot added: {name}",
    botUpdated: "Bot updated",
    botDeleted: "Deleted: {name}",
    logsCleared: "Logs cleared",
    starterGenerated: "Starter bot generated",
    requirementsInstalled: "Requirements installed",
    pipFailedToast: "pip failed - see config panel",
    botCreated: "Bot created",
    botCreatedInstalled: "Bot created and dependencies installed",
    pipFailedEditor: "bot.py created, but pip failed - open the editor to see why",
    templatesUnavailable: "Templates unavailable",
    noTemplates: "No templates",
    builderUnavailable: "Builder unavailable: ",
    giveName: "Give the bot a name first.",
    chooseFolder: "Choose a folder first.",
    writingBot: "Writing bot.py ...",
    writingAndPip: "Writing bot.py and running pip ...",
    setCwdFirst: "set the working directory first",
    pickTemplateFirst: "pick a template first",
    writingStarter: "writing starter bot ...",
    createdFiles: "Created bot.py + requirements.txt",
    somethingToOpen: "nothing to open yet",
    pasteTokenFirst: "paste a token first",
    contactingTelegram: "contacting api.telegram.org ...",
    verifiedPrefix: "Verified: ",
    validToken: "valid bot token",
    checkFailedPrefix: "Check failed: ",
    scanningVenv: "scanning for virtualenv ...",
    foundPrefix: "Found: ",
    pipRunning: "pip install -r requirements.txt (may take a minute) ...",
    pipCompleted: "pip completed\n",
    pipFailed: "pip failed\n",
  },
  ru: {
    brandTag: "Менеджер Telegram-ботов",
    searchPlaceholder: "Поиск ботов",
    exit: "Выход",
    exitConfirm: "Выйти из TeleDock?",
    exitStopping: "Остановка...",
    exitTitle: "Остановить всех ботов и закрыть TeleDock",
    newBot: "Новый бот",
    langTitle: "Переключить язык интерфейса (EN / RU)",

    connected: "Подключено",
    offline: "Не в сети",
    runningLabel: "работают",
    totalLabel: "всего",
    versionShort: "в.",
    pythonLabel: "Python",

    noBotsAdded: "Боты не добавлены.",
    noMatch: "Ничего не найдено.",
    serverUnreachable: "Сервер недоступен: ",

    noBotSelected: "Бот не выбран",
    selectBotHint: "Выберите бота из списка или добавьте нового.",
    start: "Запустить",
    stop: "Остановить",
    restart: "Перезапустить",
    clearLogs: "Очистить логи",
    edit: "Изменить",
    lines: "строк",
    restartsCount: "перезапусков: {n}",
    emptyNoneTitle: "Нет ботов",
    emptyNoneHint: "Добавьте первого бота, чтобы начать.",
    emptyIdleTitle: "Пока нет вывода",
    emptyIdleHint: "Запустите бота, чтобы увидеть его лог.",

    statusRunning: "Работает",
    statusIdle: "Ожидание",
    statusStarting: "Запуск",
    statusExited: "Завершён",
    statusCrashed: "Ошибка",
    exitCodeSuffix: " (код {code})",

    modalNew: "Новый бот",
    modalEdit: "Редактировать бота",
    nameLabel: "Имя",
    iconLabel: "Иконка",
    iconHint: "выберите пресет или загрузите картинку",
    iconUploadHint: "Загрузить картинку для этого бота",
    uploadIcon: "Загрузить картинку",
    resetIcon: "Сбросить",
    iconProcessing: "Обрабатываю картинку ...",
    iconImageReady: "Картинка готова. Она сохранится вместе с ботом.",
    iconBadType: "Выберите файл изображения.",
    iconTooLarge: "Файл слишком большой (максимум 4 МБ).",
    iconReadFailed: "Не удалось прочитать это изображение.",
    scriptLabel: "Скрипт (.py)",
    browse: "Обзор",
    cwdLabel: "Рабочая папка",
    open: "Открыть",
    pythonInterpreter: "Интерпретатор Python",
    pythonHint: "оставьте пустым для системного Python",
    detectVenv: "Найти venv",
    tokenLabel: "Токен бота",
    tokenHint: "хранится локально · маскируется после сохранения",
    check: "Проверить",
    envLabel: "Переменные окружения",
    addVar: "Добавить переменную",
    envKeyPlaceholder: "КЛЮЧ",
    envValuePlaceholder: "значение",
    removeVar: "удалить переменную",
    autostartLabel: "Автозапуск при старте приложения",
    autoRestartLabel: "Авто-перезапуск при сбое",
    templateLabel: "Готовый шаблон",
    genBtn: "Создать bot.py",
    genInstallBtn: "Создать и поставить",
    installReqsBtn: "Установить зависимости",
    buildBlocksBtn: "Конструктор блоков",
    editBuilderBtn: "Править в конструкторе",
    createDirLabel: "Создать папку, если нет",
    deleteBot: "Удалить бота",
    confirmDelete: "Точно удалить?",
    cancel: "Отмена",
    saveBot: "Сохранить бота",
    saving: "Сохранение...",
    requiresPrefix: "Зависимости: ",

    builderTitle: "Конструктор ботов",
    builderEditTitle: "Правка бота в конструкторе",
    builderName: "Имя",
    builderFolder: "Папка",
    builderToken: "Токен бота",
    builderTokenHint: "необязательно",
    builderPython: "Интерпретатор Python",
    builderPythonPlaceholder: "оставьте пустым для системного Python",
    builderCreateDir: "Создать папку, если нет",
    builderAutostart: "Автозапуск",
    builderAutoRestart: "Авто-перезапуск",
    builderCancel: "Отмена",
    builderGen: "Создать bot.py",
    builderGenInstall: "Создать и поставить",
    builderGenerating: "Создаю...",
    builderInstalling: "Устанавливаю...",
    tokenKeepHint: "оставьте пустым, чтобы сохранить текущий токен",
    addRow: "Добавить строку",
    removeRow: "Удалить строку",
    previewUpdates: "Предпросмотр обновляется при изменении.",
    previewUpdating: "Обновляю предпросмотр ...",
    minRows: "В этом блоке должно быть минимум строк: {n}.",

    nameRequired: "Укажите имя бота",
    scriptRequired: "Укажите путь к скрипту",
    botAdded: "Бот добавлен: {name}",
    botUpdated: "Бот обновлён",
    botDeleted: "Удалён: {name}",
    logsCleared: "Логи очищены",
    starterGenerated: "Шаблон создан",
    requirementsInstalled: "Зависимости установлены",
    pipFailedToast: "pip не сработал — смотрите панель настроек",
    botCreated: "Бот создан",
    botCreatedInstalled: "Бот создан, зависимости установлены",
    pipFailedEditor: "bot.py создан, но pip не сработал — откройте редактор, чтобы увидеть причину",
    templatesUnavailable: "Шаблоны недоступны",
    noTemplates: "Нет шаблонов",
    builderUnavailable: "Конструктор недоступен: ",
    giveName: "Сначала укажите имя бота.",
    chooseFolder: "Сначала выберите папку.",
    writingBot: "Записываю bot.py ...",
    writingAndPip: "Записываю bot.py и запускаю pip ...",
    setCwdFirst: "сначала укажите рабочую папку",
    pickTemplateFirst: "сначала выберите шаблон",
    writingStarter: "создаю шаблон ...",
    createdFiles: "Созданы bot.py + requirements.txt",
    somethingToOpen: "пока нечего открыть",
    pasteTokenFirst: "сначала вставьте токен",
    contactingTelegram: "связываюсь с api.telegram.org ...",
    verifiedPrefix: "Проверено: ",
    validToken: "действительный токен",
    checkFailedPrefix: "Проверка не удалась: ",
    scanningVenv: "ищу виртуальное окружение ...",
    foundPrefix: "Найдено: ",
    pipRunning: "pip install -r requirements.txt (может занять минуту) ...",
    pipCompleted: "pip завершён\n",
    pipFailed: "pip не сработал\n",
  },
};

/* Server catalogs come in English; translate them on the client. */

const TEMPLATES_RU = {
  "aiogram-blank": {
    label: "Пустой каркас (aiogram 3)",
    description: "Минимальный бот на aiogram 3: токен, логирование и polling. Добавляйте свои обработчики.",
  },
  "aiogram-echo": {
    label: "Эхо-бот (aiogram 3)",
    description: "Отвечает приветствием на /start и повторяет каждое текстовое сообщение.",
  },
  "aiogram-menu": {
    label: "Меню на клавиатуре (aiogram 3)",
    description: "Постоянная клавиатура с кнопками About / Help / Ping и приветствием на /start.",
  },
  "aiogram-inline": {
    label: "Инлайн-кнопки (aiogram 3)",
    description: "Отправляет инлайн-клавиатуру по /menu и отвечает на нажатия через callback.",
  },
  "aiogram-fsm": {
    label: "Пошаговая форма (aiogram 3)",
    description: "FSM-опрос: /form спрашивает имя и город, затем присылает итог.",
  },
  "aiogram-sqlite": {
    label: "Пользователи в SQLite (aiogram 3)",
    description: "Сохраняет каждого пользователя /start в bot.db и показывает всего через /stats.",
  },
  "aiogram-reminder": {
    label: "Напоминания (aiogram 3)",
    description: "Отложенные сообщения: /remind 10m купить молоко.",
  },
  "ptb-echo": {
    label: "Эхо-бот (python-telegram-bot)",
    description: "Тот же эхо-бот на python-telegram-bot 21+.",
  },
  "ptb-inline": {
    label: "Инлайн-кнопки (python-telegram-bot)",
    description: "Инлайн-клавиатура и обработка callback на python-telegram-bot 21+.",
  },
  "telebot-echo": {
    label: "Эхо-бот (pyTelegramBotAPI)",
    description: "Тот же эхо-бот на pyTelegramBotAPI.",
  },
};

const TEMPLATE_CATEGORY_RU = {
  Basics: "Основы",
  Interface: "Интерфейс",
  "Data & utilities": "Данные и утилиты",
  "Other libraries": "Другие библиотеки",
};

const CATEGORY_RU = {
  Messages: "Сообщения",
  Keyboards: "Клавиатуры",
  Scenarios: "Сценарии",
  Data: "Данные",
};

const BUILDER_RU = {
  start: {
    label: "Приветствие /start",
    description: "Первое сообщение, которое получает пользователь после Start.",
    fields: {
      welcome: "Текст приветствия",
    },
  },
  help: {
    label: "/help",
    description: "Справочное сообщение для команды /help.",
    fields: {
      enabled: "Включить /help",
      text: "Текст справки",
    },
  },
  commands: {
    label: "Свои команды",
    description: "Ваши /команды с фиксированными ответами.",
    fields: {
      enabled: "Включить свои команды",
      items: {
        label: "Команды",
        columns: { command: "Команда", reply: "Ответ" },
        placeholders: { command: "ping", reply: "Pong!" },
      },
    },
  },
  replyMenu: {
    label: "Клавиатура под полем ввода",
    description: "Постоянные кнопки под полем сообщения.",
    fields: {
      enabled: "Включить клавиатуру",
      title: "Текст перед клавиатурой",
      buttons: {
        label: "Кнопки",
        columns: { label: "Кнопка", reply: "Ответ" },
        placeholders: { label: "О боте", reply: "Этот бот собран в TeleDock." },
      },
    },
  },
  inlineMenu: {
    label: "Инлайн-кнопки",
    description: "Кнопки в сообщении по команде /menu.",
    fields: {
      enabled: "Включить инлайн-кнопки",
      title: "Сообщение над кнопками",
      buttons: {
        label: "Кнопки",
        columns: { label: "Кнопка", answer: "Ответ" },
        placeholders: { label: "О боте", answer: "Этот бот собран в TeleDock." },
      },
    },
  },
  form: {
    label: "Пошаговая форма",
    description: "Задаёт несколько вопросов по очереди и присылает итог.",
    fields: {
      enabled: "Включить форму",
      command: "Команда запуска",
      finish: "Финальное сообщение (используйте {ключ})",
      steps: {
        label: "Вопросы",
        columns: { key: "Поле", question: "Вопрос", kind: "Тип" },
        placeholders: { key: "name", question: "Как вас зовут?", kind: "text" },
      },
    },
  },
  sqlite: {
    label: "Пользователи в SQLite",
    description: "Сохраняет пользователей в bot.db и включает /stats.",
    fields: {
      enabled: "Включить SQLite",
      path: "Файл базы",
    },
  },
  reminders: {
    label: "Напоминания",
    description: "Отложенные сообщения: /remind 10m купить молоко.",
    fields: {
      enabled: "Включить напоминания",
    },
  },
  broadcast: {
    label: "Рассылка админа",
    description: "Админ отправляет одно сообщение всем сохранённым пользователям. Нужен SQLite.",
    fields: {
      enabled: "Включить рассылку",
      adminEnv: "Переменная с id админа",
    },
  },
  echo: {
    label: "Эхо",
    description: "Повторяет любой текст, который не обработали другие блоки. Всегда последний.",
    fields: {
      enabled: "Включить эхо",
      prefix: "Префикс перед ответом",
    },
  },
};

function getLang() {
  const saved = localStorage.getItem("teledock_lang");
  if (saved === "ru" || saved === "en") return saved;
  const nav = (navigator.language || "en").toLowerCase();
  return nav.startsWith("ru") ? "ru" : "en";
}

function t(key) {
  const dict = I18N[getLang()] || I18N.en;
  return dict[key] || I18N.en[key] || key;
}

function tf(key, vars) {
  let text = t(key);
  Object.keys(vars || {}).forEach((name) => {
    text = text.split("{" + name + "}").join(String(vars[name]));
  });
  return text;
}

function localizeTemplate(tpl) {
  if (getLang() !== "ru") return tpl;
  const ru = TEMPLATES_RU[tpl.id];
  if (!ru) return tpl;
  return Object.assign({}, tpl, {
    label: ru.label || tpl.label,
    description: ru.description || tpl.description,
    category: TEMPLATE_CATEGORY_RU[tpl.category] || tpl.category,
  });
}

function localizeBlock(block) {
  if (getLang() !== "ru") return block;
  const out = Object.assign({}, block, {
    category: CATEGORY_RU[block.category] || block.category,
  });
  const ru = BUILDER_RU[block.id];
  if (!ru) return out;
  if (ru.label) out.label = ru.label;
  if (ru.description) out.description = ru.description;
  out.fields = (block.fields || []).map((field) => {
    const rf = (ru.fields || {})[field.key];
    if (!rf) return field;
    const copy = Object.assign({}, field);
    if (typeof rf === "string") {
      copy.label = rf;
    } else {
      if (rf.label) copy.label = rf.label;
      if (rf.columns && copy.columns) {
        copy.columns = copy.columns.map((col) => {
          const next = Object.assign({}, col, { label: (rf.columns || {})[col.key] || col.label });
          if (rf.placeholders && rf.placeholders[col.key]) next.placeholder = rf.placeholders[col.key];
          return next;
        });
      }
    }
    return copy;
  });
  return out;
}

function setLang(lang) {
  const next = lang === "ru" ? "ru" : "en";
  localStorage.setItem("teledock_lang", next);
  applyTranslations();
}

function applyTranslations() {
  const lang = getLang();
  document.documentElement.setAttribute("lang", lang);

  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.getAttribute("data-i18n"));
  });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
    el.setAttribute("placeholder", t(el.getAttribute("data-i18n-ph")));
  });
  document.querySelectorAll("[data-i18n-title]").forEach((el) => {
    el.setAttribute("title", t(el.getAttribute("data-i18n-title")));
  });

  const langBtn = document.getElementById("btnLang");
  if (langBtn) {
    langBtn.textContent = lang === "ru" ? "EN" : "RU";
    langBtn.title = t("langTitle");
  }

  document.querySelectorAll(".env-key").forEach((el) => { el.placeholder = t("envKeyPlaceholder"); });
  document.querySelectorAll(".env-val").forEach((el) => { el.placeholder = t("envValuePlaceholder"); });
  document.querySelectorAll(".env-del").forEach((el) => { el.title = t("removeVar"); });

  const builderOverlay = document.getElementById("builderOverlay");
  const builderOpen = builderOverlay && !builderOverlay.hidden;

  const editorOverlay = document.getElementById("overlay");
  if (editorOverlay && !editorOverlay.hidden && typeof state !== "undefined" && state) {
    const modalTitle = document.getElementById("modalTitle");
    if (modalTitle) modalTitle.textContent = state.editing ? t("modalEdit") : t("modalNew");
    if (state.deleteArmed) {
      const del = document.getElementById("btnDelete");
      if (del) del.textContent = t("confirmDelete");
    }
  }

  if (typeof state !== "undefined" && state) {
    if (typeof renderTopStats === "function") renderTopStats();
    if (typeof renderList === "function") renderList();
    if (typeof renderConsoleHead === "function") renderConsoleHead();
    if (typeof setEmptyState === "function") setEmptyState();
    if (typeof rebuildTemplateOptions === "function") rebuildTemplateOptions();
  }

  if (builderOpen) {
    const title = document.getElementById("builderTitle");
    if (title && typeof state !== "undefined" && state) {
      title.textContent = state.builderEditing ? t("builderEditTitle") : t("builderTitle");
    }
    const token = document.getElementById("bToken");
    if (token && typeof state !== "undefined" && state && state.builderEditing) {
      token.placeholder = t("tokenKeepHint");
    }
    if (typeof renderBuilderBlocks === "function" && state && state.builderBlocks.length) {
      renderBuilderBlocks();
      if (typeof builderNote === "function") builderNote(t("previewUpdates"));
    }
  }
}
