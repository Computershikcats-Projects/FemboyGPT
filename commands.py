# 🌸 FemboyGPT Commands 🌸
# Команды бота в самом милом фембой-стиле nya~ ✨

from io import BytesIO
from typing import Optional, Union

from aiogram import Bot, Dispatcher, F, Router
from aiogram.enums import ChatAction, ChatType
from aiogram.exceptions import TelegramForbiddenError
from aiogram.filters import Command, CommandStart, CommandObject
from aiogram.types import (
    BufferedInputFile,
    CallbackQuery,
    ChosenInlineResult,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    Message,
    User,
)

from collections import Counter

from colors import *
from config import *
from statistics import *
from vars import *
from helpers import *
from supergenerator import *

router = Router()

commands = [
    "/start",
    "/help",
    "/settings",
    "/language",
    "/lang",
    "/clear",
    "/stats",
    "/prompt",
    "/cost",
    "/broadcast",
    "/clean",
    "/reset",
    "/stop",
    "/ben",
    "/group",
]


@router.message(CommandStart())
async def start_handler(message: Message, command: CommandObject):
    user_id = message.from_user.id
    ensure_user(user_id)

    # Проверка аргументов диплинка (например, переключение стилей)
    args = command.args
    if args == "new_md":
        set_user_setting(user_id, markdown="new")
        await message.reply("🌸 <b>Новый стиль разметки успешно включён!</b> nya~ ✨", parse_mode="HTML")
        return
    elif args == "old_md":
        set_user_setting(user_id, markdown="old")
        await message.reply("🌸 <b>Классический стиль разметки включён!</b> nya~ ✨", parse_mode="HTML")
        return

    first_name = message.from_user.first_name or "лапочка"
    text = (
        f"🌸 <b>Привет, {first_name}! Я FemboyGPT</b> 👉👈✨\n\n"
        "Твой верный, заботливый и умный фембойчик-помощник!\n"
        "Я умею:\n"
        "• Отвечать на любые вопросы и писать код 💻\n"
        "• Распознавать <b>фото, видео, голосовые, кружочки и гифки</b> 📸🎬🎙️\n"
        "• Искать свежую инфу в интернете 🔍\n"
        "• Работать как в личке, так и в группах! 🐾\n\n"
        "Просто напиши мне что-нибудь или отправь медиа nya~ 💖"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="⚙️ Настройки 🌸", callback_data=f"settings%{user_id}"),
                InlineKeyboardButton(text="🧹 Очистить память ✨", callback_data=f"clear_ctx%{user_id}"),
            ],
            [
                InlineKeyboardButton(text="💖 Подарить подарок 👉👈", callback_data=f"donate%{user_id}"),
                InlineKeyboardButton(text="ℹ️ О боте 🐾", callback_data=f"about%{user_id}"),
            ]
        ]
    )

    await message.reply(text, reply_markup=keyboard, parse_mode="HTML")


@router.message(Command("help"))
async def help_handler(message: Message):
    text = (
        "🌸 <b>Команды FemboyGPT</b> 🌸\n\n"
        "• /start — Главное меню и приветствие nya~\n"
        "• /settings — Настройки моделей, промптов и стриминга ⚙️\n"
        "• /language en|ru — Язык ответов (English/Russian) 🌐\n"
        "• /clear — Очистить историю диалога (память) 🧹\n"
        "• /prompt — Быстрое меню промптов 📝\n"
        "• /cost — Твоя статистика токенов и запросов 📊\n"
        "• /stats — Общая статистика бота ✨\n\n"
        "🐾 В группах я откликаюсь на: <code>фембой</code>, <code>фем</code> или тег <code>@FemGPTbot</code>!"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("language", "lang"))
async def language_handler(message: Message):
    user_id = message.from_user.id
    ensure_user(user_id)
    current = get_user_config(user_id).get("language", "ru")
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"🇷🇺 Русский{' ✅' if current == 'ru' else ''}", callback_data=f"language%{user_id}%ru")],
        [InlineKeyboardButton(text=f"🇬🇧 English{' ✅' if current == 'en' else ''}", callback_data=f"language%{user_id}%en")],
    ])
    await message.reply("🌐 <b>Выбери язык ответов / Choose response language:</b>", reply_markup=keyboard, parse_mode="HTML")


@router.callback_query(F.data.startswith("language%"))
async def set_language_callback(callback: CallbackQuery):
    _, user_id, language = callback.data.split("%", 2)
    if user_id != str(callback.from_user.id):
        await callback.answer("Эта кнопка предназначена для другого пользователя.", show_alert=True)
        return
    if language not in {"ru", "en"}:
        await callback.answer("Unknown language.", show_alert=True)
        return
    set_user_setting(user_id, language=language)
    confirmation = "Язык ответов изменён на русский 🇷🇺" if language == "ru" else "Response language set to English 🇬🇧"
    await callback.answer(confirmation)
    await callback.message.edit_text(confirmation)


@router.message(Command("clear"))
async def clear_handler(message: Message):
    user_id = message.from_user.id
    if user_id in user_contexts:
        user_contexts[user_id] = []
    await message.reply("🌸 <i>Мои лапки всё очистили! Контекст диалога сброшен nya~</i> ✨", parse_mode="HTML")


@router.message(Command("cost"))
async def cost_handler(message: Message):
    user_id = message.from_user.id
    data = get_tokens(user_id)
    text = (
        "📊 <b>Твоя статистика токенов</b> 🌸\n\n"
        f"• Запросов: <b>{data.get('requests', 0)}</b> 🐾\n"
        f"• Входящие токены: <b>{data.get('input', 0)}</b>\n"
        f"• Исходящие токены: <b>{data.get('output', 0)}</b>\n"
        f"• Всего токенов: <b>{data.get('input', 0) + data.get('output', 0)}</b> ✨"
    )
    await message.reply(text, parse_mode="HTML")


@router.message(Command("stats"))
async def stats_handler(message: Message):
    users = get_all_users()
    total_users = len(users)

    models = Counter()
    streams = Counter()
    prompts = Counter()

    for data in users.values():
        if isinstance(data, dict):
            models[data.get("model")] += 1
            streams[data.get("stream")] += 1
            prompts[data.get("prompt")] += 1

    top_models = models.most_common(5)
    top_streams = streams.most_common(3)
    top_prompts = prompts.most_common(5)

    text = [
        "🌸 <b>Статистика FemboyGPT</b> ✨",
        f"🐾 Любимых пользователей: <b>{total_users}</b>",
        f"💬 Всего генераций: <b>{get_stats('stats/gens')}</b>",
        f"👻 Гостевых запросов: <b>{get_stats('stats/guest')}</b>",
        f"🔍 Инлайн-запросов: <b>{get_stats('stats/inline')}</b>",
        "",
        "💖 <b>Популярные модельки:</b>",
        *(f"• <code>{m}</code>: {c}" for m, c in top_models),
        "",
        "📝 <b>Топ промптов:</b>",
        *(f"• <code>{p}</code>: {c}" for p, c in top_prompts),
    ]

    await message.reply("\n".join(text), parse_mode="HTML")


@router.message(Command("settings"))
async def settings_handler(message: Message):
    user_id = str(message.from_user.id)
    ensure_user(user_id)
    config = get_user_config(user_id)

    model_display = config.get("model", DEFAULT_MODEL)
    stream_display = config.get("stream", "none")
    prompt_display = config.get("prompt", "standart")

    text = (
        "⚙️ <b>Настройки FemboyGPT</b> 🌸\n\n"
        f"• Выбранная модель: <code>{model_display}</code> ✨\n"
        f"• Режим стриминга: <code>{stream_display}</code> 🐾\n"
        f"• Текущий промпт: <code>{prompt_display}</code> 📝\n\n"
        "Нажимай на кнопочки внизу, чтобы настроить меня под себя nya~ 👉👈"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🤖 Сменить модель", callback_data=f"models%{user_id}"),
                InlineKeyboardButton(text="📝 Промпты", callback_data=f"prompts%{user_id}"),
            ],
            [
                InlineKeyboardButton(text="🌊 Стриминг", callback_data=f"stream%{user_id}"),
                InlineKeyboardButton(text="🔔 Рассылка", callback_data=f"notify%{user_id}"),
            ],
            [
                InlineKeyboardButton(text="💖 Донат на чулочки 👉👈", callback_data=f"donate%{user_id}"),
                InlineKeyboardButton(text="ℹ️ О боте", callback_data=f"about%{user_id}"),
            ],
        ]
    )

    await message.reply(text, reply_markup=keyboard, parse_mode="HTML")


@router.message(Command("prompt"))
async def prompt_cmd_handler(message: Message):
    user_id = str(message.from_user.id)
    ensure_user(user_id)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🌸 Стандартные", callback_data=f"system_prompts%{user_id}"),
                InlineKeyboardButton(text="✨ Мои промпты", callback_data=f"user_prompts%{user_id}"),
            ],
            [
                InlineKeyboardButton(text="➕ Создать свой промпт", callback_data=f"new_prompt%{user_id}"),
            ]
        ]
    )
    await message.reply("📝 <b>Выбери категорию промптов nya~</b>", reply_markup=keyboard, parse_mode="HTML")


# -------------------------------------------------------------
# Админские команды (только для ADMIN_ID)
# -------------------------------------------------------------

@router.message(Command("broadcast"))
async def broadcast_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return await message.reply("🐾 Доступ только для любимого хозяина бота nya~ 👉👈")

    text = message.text.removeprefix("/broadcast").strip()
    if not text:
        return await message.reply("🌸 Хозяин, укажи текст после команды /broadcast!")

    users = get_all_user_ids(only_notify=True)
    success, failed = 0, 0

    for uid in users:
        try:
            if uid > 0:
                await message.bot.send_message(uid, text, parse_mode="HTML")
                success += 1
        except Exception:
            failed += 1

    await message.reply(f"🌸 <b>Рассылка завершена!</b> ✨\n• Доставлено: {success}\n• Ошибок: {failed}", parse_mode="HTML")


@router.message(Command("reset"))
async def reset_handler(message: Message, command: CommandObject):
    if message.from_user.id != ADMIN_ID:
        return await message.reply("🐾 Доступ только для хозяина nya~")
    args = command.args
    if not args or len(args.split()) < 2:
        return await message.answer("🌸 Формат: /reset <ключ> <значение>")
    key, val = args.split()[0], args.split()[1]
    users = get_all_user_ids()
    for uid in users:
        reset_user_setting(uid, key, val)
    await message.answer(f"🌸 Сбросил настройку <code>{key}</code> на <code>{val}</code> для всех пользователей ✨", parse_mode="HTML")


@router.message(Command("clean"))
async def clean_db_handler(message: Message):
    if message.from_user.id != ADMIN_ID:
        return await message.reply("🐾 Доступ только для хозяина nya~")
    users = get_all_user_ids()
    success, deleted = 0, 0
    for uid in users:
        try:
            await message.bot.send_chat_action(uid, "typing")
            success += 1
        except Exception:
            delete_user_from_db(uid)
            deleted += 1
    await message.answer(f"🌸 <b>База пользователей почищена!</b> ✨\n• Активно: {success}\n• Удалено неактивных: {deleted}", parse_mode="HTML")


@router.message(Command("stop"))
async def stop_handler(message: Message):
    user_id = message.sender_chat.id if message.sender_chat else message.from_user.id
    config = get_user_config(user_id)
    set_user_setting(user_id, notify="net")
    await message.reply("🌸 <i>Рассылочка успешно отключена! Всегда можешь включить её в /settings nya~</i> ✨", parse_mode="HTML")
