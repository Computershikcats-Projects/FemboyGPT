# 🌸 FemboyGPT Input Handler 🌸
# Обработка пользовательского ввода промптов nya~ ✨

import string
from random import choices

from vars import *
from config import *
from helpers import get_user_config, set_user_setting

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)


async def da(bot, message: Message, user_id):
    int_uid = int(user_id) if user_id else 0
    if int_uid not in alo_command:
        return None

    state = alo_command[int_uid]
    if message.chat.id != state.get("chat_id"):
        return None

    config = get_user_config(user_id)
    action = state.get("action")

    # Шаг 1: Получили имя промпта -> запрашиваем сам текст
    if action == "p_name":
        prompt_name = (message.text or "Промпт").strip()[:24]
        state["action"] = "p_prompt"
        state["name"] = prompt_name

        return await bot.edit_message_text(
            text=f"🌸 Имя промпта: <b>{prompt_name}</b>!\nТеперь отправь мне сам текст системных инструкций nya~:",
            chat_id=state["chat_id"],
            message_id=state["message_id"],
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="❌ Отменить", callback_data=f"p_cancel%{user_id}")],
                ]
            ),
            parse_mode="HTML"
        )

    # Шаг 2: Получили текст промпта -> сохраняем
    elif action == "p_prompt":
        prompt_text = (message.text or "").strip()
        state["action"] = None
        user_prompts = config.get("prompts", {})

        if len(user_prompts) >= MAX_PROMPTS:
            return await bot.edit_message_text(
                text="🌸 Ой, ты превысил лимит промптов (максимум 8) nya~! Удали старые в настройках ✨",
                chat_id=state["chat_id"],
                message_id=state["message_id"],
                reply_markup=InlineKeyboardMarkup(
                    inline_keyboard=[
                        [InlineKeyboardButton(text="🌸 К моим промптам", callback_data=f"user_prompts%{user_id}")],
                    ]
                )
            )

        new_pid = "".join(choices(string.ascii_letters + string.digits, k=8))
        user_prompts[new_pid] = {
            "name": state.get("name", "Промпт"),
            "text": prompt_text,
            "filer": False,
            "public": False,
        }

        set_user_setting(user_id, prompts=user_prompts)
        del alo_command[int_uid]

        return await bot.edit_message_text(
            text=f"🌸 <b>Промпт «{state.get('name')}» успешно создан!</b> nya~ ✨",
            chat_id=state["chat_id"],
            message_id=state["message_id"],
            reply_markup=InlineKeyboardMarkup(
                inline_keyboard=[
                    [InlineKeyboardButton(text="💖 Посмотреть", callback_data=f"vp%{user_id}%{new_pid}")],
                    [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"user_prompts%{user_id}")],
                ]
            ),
            parse_mode="HTML"
        )

    return None
