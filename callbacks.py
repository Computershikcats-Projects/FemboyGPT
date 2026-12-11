# 🌸 FemboyGPT Callbacks 🌸
# Обработка инлайн-кнопок и настроек в милом фембой-стиле nya~ ✨

import random

from aiogram import F
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from commands import *
from config import *
from supergenerator import *


@router.callback_query(F.data.startswith("settings%"))
async def settings_callback(callback: CallbackQuery):
    user_id = callback.data.split("%", 1)[1]
    if user_id != str(callback.from_user.id):
        return await callback.answer("🐾 Эти настройки доступны только их владельцу.", show_alert=True)

    config = get_user_config(user_id)
    text = (
        "⚙️ <b>Настройки FemboyGPT</b> 🌸\n\n"
        f"• Модель: <code>{config.get('model', DEFAULT_MODEL)}</code>\n"
        f"• Стриминг: <code>{config.get('stream', 'none')}</code>\n"
        f"• Промпт: <code>{config.get('prompt', DEFAULT_PROMPT)}</code>\n\n"
        "Выбери параметр, который хочешь изменить:"
    )
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🤖 Модель", callback_data=f"models%{user_id}"), InlineKeyboardButton(text="📝 Промпты", callback_data=f"prompts%{user_id}")],
        [InlineKeyboardButton(text="🌊 Стриминг", callback_data=f"stream%{user_id}"), InlineKeyboardButton(text="🔔 Рассылка", callback_data=f"notify%{user_id}")],
        [InlineKeyboardButton(text="💖 Донат", callback_data=f"donate%{user_id}"), InlineKeyboardButton(text="ℹ️ О боте", callback_data=f"about%{user_id}")],
    ])
    await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("clear_ctx%"))
async def clear_ctx_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]
    if user_id != current_user_id:
        return await callback.answer("🐾 Это не твоя кнопочка nya~")

    int_uid = int(user_id)
    if int_uid in user_contexts:
        user_contexts[int_uid] = []

    await callback.answer("🌸 Память диалога очищена nya~ ✨")
    await callback.message.reply("🌸 <i>Я всё забыл и готов к новым интересным беседам с тобой, сэмпай!</i> 👉👈✨", parse_mode="HTML")


@router.callback_query(F.data.startswith("prov%"))
async def select_provider_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 3)
    user_id, provider = data[1], data[2]

    if user_id != current_user_id:
        await callback.answer("🐾 Кнопочка только для тебя, сэмпай!")
        return

    config = get_user_config(user_id)
    user_model = config.get("model", DEFAULT_MODEL)

    buttons = []
    i = 0
    shown = set()

    for model in MODELS.get(provider, {}):
        base_model = model.split("*")[0] if "*" in model else model
        if base_model in shown:
            continue
        shown.add(base_model)

        i += 1
        full_model = f"{provider}*{base_model}"
        alias = MODELS[provider][model].get("alias", base_model)
        if full_model == user_model:
            text = f"💖 {alias} ✅"
        else:
            text = f"🌸 {alias}"

        btn = InlineKeyboardButton(
            text=text, callback_data=f"set_model%{user_id}%{provider}*{base_model}"
        )

        if not i % 2:
            buttons[-1].append(btn)
        else:
            buttons.append([btn])

    if not buttons:
        buttons.append([InlineKeyboardButton(text="😿 Нет доступных моделей", callback_data=f"models%{user_id}")])

    buttons.append([InlineKeyboardButton(text="⬅️ Назад к провайдерам", callback_data=f"models%{user_id}")])

    prov_info = PROVIDERS.get(provider, {})
    await callback.message.edit_text(
        f"🌸 <b>Провайдер:</b> {prov_info.get('name', provider)}\nВыбери желаемую модельку nya~ ✨",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("models%"))
async def models_callback(callback: CallbackQuery, custom_data=""):
    current_user_id = str(callback.from_user.id)
    data = (custom_data or callback.data).split("%", 1)
    user_id = data[1]

    if user_id != current_user_id:
        return await callback.answer("🐾 Ой, это чужая кнопочка nya~")

    config = get_user_config(user_id)
    buttons = []

    if AUTO_MODEL and AUTO_MODELS:
        if config.get("model") == "all*auto":
            buttons.append([
                InlineKeyboardButton(text="💖 Автовыбор модели (ВКЛ) ✅", callback_data=f"set_model%{user_id}%{DEFAULT_MODEL}")
            ])
        else:
            buttons.append([
                InlineKeyboardButton(text="✨ Включить автовыбор модели", callback_data=f"set_model%{user_id}%all*auto")
            ])

    i = 0
    for provider in MODELS:
        i += 1
        prov_name = PROVIDERS.get(provider, {}).get("name", provider)
        btn = InlineKeyboardButton(text=f"🌸 {prov_name}", callback_data=f"prov%{user_id}%{provider}")
        if not i % 2:
            buttons[-1].append(btn)
        else:
            buttons.append([btn])

    buttons.append([InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")])

    await callback.message.edit_text(
        "🌸 <b>Выбор провайдера и моделей</b> ✨\nВыбери категорию, чтобы настроить нейросеть под себя nya~",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_model%"))
async def set_model_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 2)
    user_id, new_model = data[1], data[2]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не трогай чужие лапки nya~")

    set_user_setting(user_id, model=new_model)
    await callback.message.edit_text(
        f"🌸 <b>Моделька успешно установлена:</b> <code>{new_model}</code> nya~ ✨",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Назад к моделям", callback_data=f"models%{user_id}")]
        ]),
        parse_mode="HTML",
    )
    await callback.answer("💖 Модель сохранена!")


@router.callback_query(F.data.startswith("stream%"))
async def stream_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]
    if user_id != current_user_id:
        return await callback.answer("🐾 Не трогай чужие лапки nya~")

    config = get_user_config(user_id)
    cur_stream = config.get("stream", "none")

    buttons = [
        [
            InlineKeyboardButton(
                text=f"{'💖' if cur_stream == 'none' else '🌸'} Без стрима (целиком) {'✅' if cur_stream == 'none' else ''}",
                callback_data=f"set_stream%{user_id}%none"
            )
        ],
        [
            InlineKeyboardButton(
                text=f"{'💖' if cur_stream == 'edit' else '🌸'} Потоковый (edit) {'✅' if cur_stream == 'edit' else ''}",
                callback_data=f"set_stream%{user_id}%edit"
            )
        ],
        [
            InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")
        ]
    ]

    await callback.message.edit_text(
        "🌊 <b>Режим стриминга ответов</b> 🌸\n\n"
        "• <b>Без стрима</b> — ответ отправляется целиком после полной генерации (меньше спама).\n"
        "• <b>Потоковый</b> — ответ печатается на лету в реальном времени! ✨",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("set_stream%"))
async def set_stream_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 2)
    user_id, mode = data[1], data[2]
    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    set_user_setting(user_id, stream=mode)
    await callback.answer("✨ Режим стриминга обновлён!")
    config = get_user_config(user_id)
    cur_stream = config.get("stream", "none")
    buttons = [
        [InlineKeyboardButton(text=f"{'💖' if cur_stream == 'none' else '🌸'} Без стрима (целиком) {'✅' if cur_stream == 'none' else ''}", callback_data=f"set_stream%{user_id}%none")],
        [InlineKeyboardButton(text=f"{'💖' if cur_stream == 'edit' else '🌸'} Потоковый (edit) {'✅' if cur_stream == 'edit' else ''}", callback_data=f"set_stream%{user_id}%edit")],
        [InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")],
    ]
    await callback.message.edit_reply_markup(reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons))


@router.callback_query(F.data.startswith("notify%"))
async def notify_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]
    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    config = get_user_config(user_id)
    cur = config.get("notify", "da")
    new_val = "net" if cur == "da" else "da"

    set_user_setting(user_id, notify=new_val)
    status_text = "включены 🔔" if new_val == "da" else "отключены 🔕"
    await settings_callback(callback)


@router.callback_query(F.data.startswith("prompts%"))
async def prompts_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]
    if user_id != current_user_id:
        return await callback.answer("🐾 Не твои кнопочки nya~")

    config = get_user_config(user_id)
    user_p_cnt = len(config.get("prompts", {}))
    sys_p_cnt = len(SYSTEM_PROMPTS)

    buttons = [
        [InlineKeyboardButton(text=f"🌸 Стандартные образы ({sys_p_cnt})", callback_data=f"system_prompts%{user_id}")],
        [InlineKeyboardButton(text=f"✨ Твои персональные промпты ({user_p_cnt})", callback_data=f"user_prompts%{user_id}")],
        [InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")],
    ]

    await callback.message.edit_text(
        "📝 <b>Управление системными промптами</b> 🌸\nВыбери категорию nya~",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML",
    )
    await callback.answer()


@router.callback_query(F.data.startswith("system_prompts%"))
async def system_prompts_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]
    if user_id != current_user_id:
        return await callback.answer("🐾 Не твоя кнопочка nya~")

    config = get_user_config(user_id)
    cur_p = config.get("prompt", "standart")

    buttons = []
    for pid, pdata in SYSTEM_PROMPTS.items():
        pname = pdata.get("name", pid)
        is_cur = cur_p == pid
        text = f"💖 {pname} ✅" if is_cur else f"🌸 {pname}"
        buttons.append([InlineKeyboardButton(text=text, callback_data=f"vps%{user_id}%{pid}")])

    buttons.append([InlineKeyboardButton(text="⬅️ Назад", callback_data=f"prompts%{user_id}")])

    await callback.message.edit_text(
        "🌸 <b>Выбери стандартный образ фембойчика:</b>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vps%"))
async def view_system_prompt_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 2)
    user_id, prompt_id = data[1], data[2]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    p = SYSTEM_PROMPTS.get(prompt_id)
    if not p:
        return await callback.answer("😿 Образ не найден!")

    config = get_user_config(user_id)
    is_active = config.get("prompt") == prompt_id

    buttons = [
        [
            InlineKeyboardButton(
                text="💖 Уже активен ✨" if is_active else "🌸 Выбрать этот образ ✅",
                callback_data=f"sp%{user_id}%0%{prompt_id}%3"
            )
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"system_prompts%{user_id}")]
    ]

    await callback.message.edit_text(
        f"🌸 <b>Образ:</b> {p.get('name')}\n\n<code>{p.get('text')[:350]}...</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("sp%"))
async def set_prompt_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 4)
    user_id = data[1]
    new_prompt = data[3]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    set_user_setting(user_id, prompt=new_prompt)
    await system_prompts_callback(callback)


@router.callback_query(F.data.startswith("user_prompts%"))
async def user_prompts_callback(callback: CallbackQuery, custom_data=""):
    current_user_id = str(callback.from_user.id)
    data = (custom_data or callback.data).split("%", 1)
    user_id = data[1]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    config = get_user_config(user_id)
    user_prompts = config.get("prompts", {})

    buttons = []
    for pid, pdata in user_prompts.items():
        pname = pdata.get("name", pid)
        buttons.append([InlineKeyboardButton(text=f"📝 {pname}", callback_data=f"vp%{user_id}%{pid}")])

    buttons.append([
        InlineKeyboardButton(text="➕ Создать новый", callback_data=f"create%{user_id}"),
        InlineKeyboardButton(text="⬅️ Назад", callback_data=f"prompts%{user_id}")
    ])

    await callback.message.edit_text(
        "✨ <b>Твои персональные промпты</b> 🌸\nЗдесь ты можешь добавить уникальные правила для общения nya~",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vp%"))
async def view_user_prompt_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 2)
    user_id, prompt_id = data[1], data[2]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не твоя кнопочка nya~")

    config = get_user_config(user_id)
    p = config.get("prompts", {}).get(prompt_id)
    if not p:
        return await callback.answer("😿 Промпт не найден!")

    buttons = [
        [
            InlineKeyboardButton(text="🌸 Активировать ✅", callback_data=f"sp%{user_id}%0%{prompt_id}%1"),
            InlineKeyboardButton(text="🗑️ Удалить ❌", callback_data=f"dp%{user_id}%{prompt_id}")
        ],
        [InlineKeyboardButton(text="⬅️ Назад", callback_data=f"user_prompts%{user_id}")]
    ]

    await callback.message.edit_text(
        f"📝 <b>Промпт:</b> {p.get('name')}\n\n<code>{p.get('text')[:400]}...</code>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("dp%"))
async def delete_prompt_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    data = callback.data.split("%", 2)
    user_id, prompt_id = data[1], data[2]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    config = get_user_config(user_id)
    prompts = config.get("prompts", {})
    if prompt_id in prompts:
        del prompts[prompt_id]
        set_user_setting(user_id, prompts=prompts, prompt=DEFAULT_PROMPT)

    await user_prompts_callback(callback)


@router.callback_query(F.data.startswith("create%"))
async def create_prompt_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    config = get_user_config(user_id)
    if len(config.get("prompts", {})) >= MAX_PROMPTS:
        return await callback.answer("🌸 Превышен лимит собственных промптов (макс. 8) nya~")

    alo_command[int(user_id)] = {
        "action": "p_name",
        "chat_id": callback.message.chat.id,
        "message_id": callback.message.message_id
    }

    buttons = [[InlineKeyboardButton(text="❌ Отмена", callback_data=f"p_cancel%{user_id}")]]
    await callback.message.edit_text(
        "🌸 <b>Создание нового промпта</b> ✨\nНапиши в чат название для своего промпта nya~:",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("p_cancel%"))
async def cancel_prompt_callback(callback: CallbackQuery):
    user_id = callback.data.split("%", 1)[1]
    int_uid = int(user_id)
    if int_uid in alo_command:
        del alo_command[int_uid]
    await user_prompts_callback(callback)


@router.callback_query(F.data.startswith("donate%"))
async def donate_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    buttons = [[InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")]]

    text = (
        "💖 <b>Поддержи милого фембойчика!</b> 👉🥺👈\n\n"
        "Если тебе нравится общаться со мной и ты хочешь подарить радость автору:\n"
        f"<b>{DONATE_LINK}</b>\n\n"
        "Мур! Любая поддержка очень греет сердечко! 🌸✨"
    )

    await callback.message.edit_text(
        text,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("about%"))
async def about_callback(callback: CallbackQuery):
    current_user_id = str(callback.from_user.id)
    user_id = callback.data.split("%", 1)[1]

    if user_id != current_user_id:
        return await callback.answer("🐾 Не для тебя nya~")

    buttons = [[InlineKeyboardButton(text="⬅️ Назад в настройки", callback_data=f"settings%{user_id}")]]
    await callback.message.edit_text(
        ABOUT_BOT,
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await callback.answer()
