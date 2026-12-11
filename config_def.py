# FemboyGPT configuration template. No credentials or personal IDs belong here.
from prompts import SYSTEM_PROMPTS, IMAGE_PROMPT, ADD_TO_PROMPT, NEW_MD, OLD_MD

# RU: Telegram-токен от @BotFather; заполните только в config.py.
# EN: Telegram token from @BotFather; set this only in config.py.
API_TOKEN = ""
# RU: ID администратора; 0 означает, что он не настроен.
# EN: Administrator ID; 0 means it is not configured.
ADMIN_ID = 0
# RU: HTTP/SOCKS-прокси, если он нужен.
# EN: Optional HTTP/SOCKS proxy.
PROXY = ""
# RU: URL внешнего сервиса Vosk для распознавания речи.
# EN: URL of an external Vosk speech-recognition service.
VOSK_API = ""
# RU: Пул ключей Gemini; добавляйте реальные ключи только в config.py.
# EN: Gemini key pool; add real keys only to config.py.
GEMINI_API_KEYS = []
# RU: Пул ключей Groq; добавляйте реальные ключи только в config.py.
# EN: Groq key pool; add real keys only to config.py.
GROQ_API_KEYS = []
# RU: Совместимость со старой настройкой одиночного ключа Groq.
# EN: Backward compatibility with the former single Groq key setting.
GROQ_API_KEY = GROQ_API_KEYS[0] if GROQ_API_KEYS else ""

# RU: Число последних сообщений, сохраняемых в контексте диалога.
# EN: Number of latest messages retained in conversation context.
MAX_CONTEXT = 5
# RU: Максимальная длина текста запроса/извлечённого файла.
# EN: Maximum length of a prompt or extracted file text.
MAX_PROMPT = 8000
# RU: Максимальное число выходных токенов.
# EN: Maximum number of output tokens.
MAX_TOKENS = 4000
# RU: Максимальная длина одного сообщения в символах.
# EN: Maximum length of one message in characters.
MAX_SYMBOLS = 4000
# RU: Максимум пользовательских промптов.
# EN: Maximum number of user-defined prompts.
MAX_PROMPTS = 8
# RU: Интервал обновления потокового ответа в символах.
# EN: Streaming response update interval in characters.
STREAMING_SPLIT_SYMBOLS = 300

# RU: ID специальных чатов; укажите личные ID только в config.py.
# EN: IDs for special chats; keep personal IDs only in config.py.
BEN_IDS = []
ABEN_IDS = []
REPORN_IDS = []
# RU: Список блокировок для опросов.
# EN: Poll-related block list.
POLLS_BL = []

# RU: Имя Telegram-бота без @.
# EN: Telegram bot username without @.
BOT_USERNAME = "your_bot_username"
# RU: Фразы вызова бота в группах.
# EN: Phrases that call the bot in group chats.
BOT_CALLS = ["femboy", "fem", "@" + BOT_USERNAME.lower()]

# RU: Показывать ли автоматический выбор модели в настройках.
# EN: Whether automatic model selection appears in settings.
AUTO_MODEL = True
# RU: Автоматически переходить на резервную модель при временной ошибке.
# EN: Automatically switch to a fallback model on temporary errors.
AUTO_FALLBACK = False
# RU: Количество попыток при временных HTTP-ошибках (1–10).
# EN: Attempts for temporary HTTP errors (1–10).
API_MAX_RETRIES = 6
# RU: Порядок моделей для режима автоматического выбора.
# EN: Model order for automatic model selection.
AUTO_MODELS = [
    "gemini*gemini-3.5-flash-lite",
    "groq*qwen/qwen3.8-27b",
    "groq*openai/gpt-oss-120b",
]

# RU: Модель по умолчанию для новых пользователей.
# EN: Default model for new users.
DEFAULT_MODEL = "gemini*gemini-3.5-flash-lite"
# RU: Режим потоковой выдачи: none, edit или native.
# EN: Streaming mode: none, edit, or native.
DEFAULT_STREAM = "none"
# RU: Отвечать ли на обращения в группах по умолчанию.
# EN: Whether to respond to group mentions by default.
DEFAULT_CALL = "da"
# RU: Имя системного промпта по умолчанию.
# EN: Default system prompt name.
DEFAULT_PROMPT = "standart"
# RU: Уведомления по умолчанию: da или нет.
# EN: Notifications by default: da or нет.
DEFAULT_NOTIFY = "da"
# RU: Режим Markdown по умолчанию.
# EN: Default Markdown mode.
DEFAULT_MARKDOWN = "new"
# RU: Модель для распознавания вложений.
# EN: Model used for media understanding.
IMAGE_MODEL = "gemini*gemini-3.5-flash-lite"

# RU: Показывать уведомление о принятии запроса.
# EN: Show an acknowledgement for incoming requests.
SHOW_ACC_MSG = True
# RU: Включить /settings.
# EN: Enable /settings.
SETTINGS_COMMAND = True
# RU: Включить /clear.
# EN: Enable /clear.
CLEAR_COMMAND = True
# RU: Включить /prompt.
# EN: Enable /prompt.
PROMPT_COMMAND = True
# RU: Включить команду просмотра конфигурации.
# EN: Enable the configuration display command.
CONFIG_COMMAND = True
# RU: Включить функции опросов.
# EN: Enable poll features.
POLLS = False
# RU: Публичная карточка; замените имя и ссылки в config.py.
# EN: Public profile; replace its name and links in config.py.
ABOUT_BOT = (
    "<b>FemboyGPT</b>\n\n"
    "Your Telegram assistant.\n"
    "Creator: @your_username\n"
    "Channel: t.me/your_channel"
)
# RU: Текст донатов; оставьте пустым, если функция не используется.
# EN: Donation text; leave empty if unused.
DONATE_LINK = ""
# RU: Дополнительные параметры запросов к совместимому API.
# EN: Extra request parameters for compatible APIs.
extra_body = {}

# RU: Параметры AI-провайдеров; секретных значений в шаблоне нет.
# EN: AI provider settings; this template contains no secret values.
PROVIDERS = {
    "gemini": {
        "name": "Gemini 🌸",
        "module": "openai",
        "url": "https://generativelanguage.googleapis.com/v1beta",
        "key": GEMINI_API_KEYS[0] if GEMINI_API_KEYS else "",
        "keys": GEMINI_API_KEYS,
    },
    "groq": {
        "name": "Groq ⚡",
        "module": "openai",
        "url": "https://api.groq.com/openai/v1",
        "key": GROQ_API_KEY,
        "keys": GROQ_API_KEYS,
    },
    "ollama": {
        "name": "Ollama 🦙",
        "module": "openai",
        "url": "http://127.0.0.1:11434/v1",
        "key": "ollama",
    },
}

# RU: Поддерживаемые модели и флаги их мультимодальных возможностей.
# EN: Supported models and their multimodal capability flags.
MODELS = {
    "gemini": {
        "models/gemini-flash-latest": {"vision": True, "multimodal": True, "alias": "gemini-flash-latest"},
        "models/gemini-flash-lite-latest": {"vision": True, "multimodal": True, "alias": "gemini-flash-lite-latest"},
        "models/gemini-3-flash-preview": {"vision": True, "multimodal": True, "alias": "gemini-3-flash-preview"},
        "models/gemini-3.1-pro-preview": {"vision": True, "multimodal": True, "alias": "gemini-3.1-pro-preview"},
        "models/gemini-3.1-flash-lite-preview": {"vision": True, "multimodal": True, "alias": "gemini-3.1-flash-lite-preview"},
        "models/gemini-3.1-flash-lite": {"vision": True, "multimodal": True, "alias": "gemini-3.1-flash-lite"},
        "gemini-3.5-flash": {"vision": True, "multimodal": True, "alias": "gemini-3.5-flash 🌸"},
        "gemini-3.5-flash-lite": {"vision": True, "multimodal": True, "alias": "gemini-3.5-lite ⚡"},
        "models/gemini-3.6-flash": {"vision": True, "multimodal": True, "alias": "gemini-3.6-flash"},
        "models/gemini-3.7-flash": {"vision": True, "multimodal": True, "alias": "gemini-3.7-flash"},
        "models/gemini-3.8-flash": {"vision": True, "multimodal": True, "alias": "gemini-3.8-flash"},
        "models/gemini-4-hydrogen": {"vision": True, "multimodal": True, "alias": "gemini-4-hydrogen"},
    },
    "groq": {
        "qwen/qwen3.8-27b": {"vision": True, "multimodal": False, "alias": "qwen3.8-27b 🚀"},
        "openai/gpt-oss-120b": {"vision": False, "alias": "gpt-oss-120b ⚡"},
        "openai/gpt-oss-20b": {"vision": False, "alias": "gpt-oss-20b 🐾"},
    },
    "ollama": {
        "qwen2.5:latest": {"vision": False},
    },
}
