# 🌸 FemboyGPT Main Service 🌸
# Главный файл запуска и диспетчеризации nya~ ✨

import asyncio
import base64
import io
import sys
import time
from datetime import datetime

import gconfig
import input_msg

from aiogram import Bot, Dispatcher, F, BaseMiddleware
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.utils.backoff import BackoffConfig
from aiogram.enums import ChatType
from aiogram.exceptions import TelegramForbiddenError, TelegramBadRequest
from aiogram.types import (
    ChosenInlineResult,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InlineQuery,
    InlineQueryResultArticle,
    InputTextMessageContent,
    InputRichMessage,
    BufferedInputFile,
    Message,
)

from callbacks import *
from statistics import *
from colors import *
from helpers import *
from vars import *
from commands import *
from random import uniform, randint

try:
    from config import *
except Exception:
    gconfig.copy_config()
    from config import *

from supergenerator import *

print(f"{BOLD}{PINK}🌸 -- FemboyGPT успешно запущен! Мяу, как твои делишки? nya~ ✨{RESET}")

if not API_TOKEN:
    print(f"{RED}{BOLD}🐾 Укажи API_TOKEN в локальном config.py и перезапусти бота nya~ ✨{RESET}")
    sys.exit(1)

try:
    proxy_url = globals().get("PROXY", "")
    bot_session = AiohttpSession(proxy=proxy_url or None, timeout=90)
    bot = Bot(token=API_TOKEN, session=bot_session, default=DefaultBotProperties(parse_mode=None))
    dp = Dispatcher()
    dp.include_router(router)
except Exception as e:
    print(f"{RED}{BOLD}🐾 Ошибка инициализации бота: {e}{RESET}")
    sys.exit(1)


async def keep_typing(chat_id: int):
    """Непрерывно поддерживает статус 'печатает...' в Telegram во время генерации"""
    try:
        while True:
            await bot.send_chat_action(chat_id=chat_id, action="typing")
            await asyncio.sleep(4.5)
    except asyncio.CancelledError:
        pass
    except Exception:
        pass


async def send_formatted_reply(message: Message, text: str, stream_msg: Message = None):
    """
    Надёжная отправка сообщения с красивым форматированием (HTML).
    - Автоматически преобразует Markdown нейросети в валидный Telegram HTML.
    - Код с подсветкой синтаксиса и кнопкой копирования.
    - Жирный шрифт, курсив, списки и цитаты.
    - Если текст длинный — аккуратно делит на части без обрывов.
    - При сбое парсера Telegram безопасно откатывается на чистый текст.
    """
    if not text or not str(text).strip():
        text = "🌸 Ой, нейросеть прислала пустой ответ. Попробуй задать вопрос чуточку иначе nya~ ✨"

    chunks = split_long_message(str(text), max_len=3900)

    for i, chunk in enumerate(chunks):
        if not chunk or not chunk.strip():
            continue
        html_chunk = markdown_to_telegram_html(chunk)

        if i == 0 and stream_msg:
            try:
                await stream_msg.edit_text(html_chunk, parse_mode="HTML")
                continue
            except TelegramBadRequest:
                try:
                    await stream_msg.edit_text(chunk, parse_mode=None)
                    continue
                except Exception:
                    pass

        try:
            await message.reply(html_chunk, parse_mode="HTML")
        except TelegramBadRequest:
            # Fallback на чистый текст без разметки
            await message.reply(chunk, parse_mode=None)
        except Exception as e:
            print(f"{YELLOW} -- send chunk error: {e}{RESET}")


@dp.update.outer_middleware()
async def guest_middleware(handler, event, data):
    if getattr(event, "guest_message", None):
        message = event.guest_message
    elif getattr(event, "message", None):
        if event.message.text and any(event.message.text.startswith(cmd) for cmd in commands):
            return await handler(event, data)
        message = event.message
    else:
        return await handler(event, data)

    bot_inst = data.get("bot")
    chat_type = message.sender_chat.type if message.sender_chat else ""
    user_id = message.sender_chat.id if message.sender_chat else (message.from_user.id if message.from_user else 0)
    config = get_user_config(user_id)
    prompts = SYSTEM_PROMPTS | config.get("prompts", {})
    prompt_cfg = prompts.get(config.get("prompt"), SYSTEM_PROMPTS["standart"])

    if await input_msg.da(bot_inst, message, user_id) is not None:
        return

    if prompt_cfg.get("filer"):
        if getattr(event, "guest_message", None):
            return await g_answer(message, "🌸 Извини, выбранный промпт с ответом в виде файла не поддерживает гостевой режим nya~", title="FemboyGPT")

    is_channel = (
        ChatType.CHANNEL == chat_type
        and message.from_user
        and message.from_user.id == 777000
    )
    current_time = time.time()
    stream = config.get("stream", "none")
    user_text = message.text or message.caption or ""

    if is_channel and get_group_config(message.chat.id).get("post_reply") == "net":
        return

    # Лог сообщений для групп
    if message.chat.type in [ChatType.GROUP, ChatType.SUPERGROUP] and user_text and not user_text.startswith("/"):
        if message.sender_chat:
            author = message.sender_chat.title or message.sender_chat.username or "канал"
        elif message.from_user:
            author = message.from_user.first_name or "кто-то"
        else:
            author = "кто-то"
        if message.chat.id not in group_last_messages:
            group_last_messages[message.chat.id] = []
        group_last_messages[message.chat.id] = (
            group_last_messages[message.chat.id] + [{"user": author, "text": user_text[:150]}]
        )[-6:]

    if not is_replied_bot(message, is_channel, user_text, config) and getattr(event, "message", None):
        if (
            message.chat.type in [ChatType.GROUP, ChatType.SUPERGROUP]
            and message.from_user
            and not message.from_user.is_bot
            and message.from_user.id != 777000
        ):
            g_config = get_group_config(message.chat.id)
            if g_config.get("lurk") == "da" and randint(1, 100) <= g_config.get("lurk_chance", 10):
                if randint(1, 100) <= g_config.get("lurk_reply_chance", 2):
                    history = group_last_messages.get(message.chat.id, [])[-5:]
                    if history:
                        chat_log = "\n".join(f"{m['user']}: {m['text']}" for m in history)
                        lurk_prompt = (
                            f"<переписка юзеров>\n{chat_log}\n</переписка>\n"
                            "Ты милый фембойчик FemboyGPT. Ты подглядел за этой перепиской в чате. "
                            "Напиши милое, короткое и забавное сообщение от себя в этот чат (1-2 предложения) nya~"
                        )
                        try:
                            lurk_result = await generate(
                                bot=bot_inst,
                                prompt=lurk_prompt,
                                chat_id=message.chat.id,
                                user_id=None
                            )
                            if lurk_result:
                                await message.reply(lurk_result)
                        except Exception as e:
                            print(f"{RED} -- lurk - {e}{RESET}")
        return

    if user_id:
        await asyncio.sleep(uniform(0, 0.15))
            
        warn_text, blocked = is_blocked(user_id)
        if not warn_text and blocked:
            return
        if blocked:
            if getattr(event, "guest_message", None):
                await g_answer(message, warn_text, title="FemboyGPT 🌸")
            elif getattr(event, "message", None):
                err_msg = await message.reply(warn_text, parse_mode="HTML")
                await asyncio.sleep(5)
                try:
                    await err_msg.delete()
                except Exception:
                    pass
            return

        ensure_user(user_id)
        
        if user_id not in last_command_time:
            last_command_time[user_id] = [current_time, True, [message.message_id]]
        elif len(last_command_time[user_id][2]) == 0:
            last_command_time[user_id] = [current_time, True, [message.message_id]]
        else:
            last_command_time[user_id][0] = current_time
            last_command_time[user_id][1] = True
            last_command_time[user_id][2].append(message.message_id)

        if getattr(event, "message", None):
            try:
                await bot_inst.send_chat_action(chat_id=message.chat.id, action="typing")
            except TelegramForbiddenError:
                return
            except Exception:
                pass

        msg = None
        gmsg = None
        replied = message.reply_to_message or None
        replied_text = replied.text or replied.caption if replied else None
            
        prompt = ""
        media_items = []
        process = {"text": "wait"}

        # ---------------------------------------------------------
        # РАСПОЗНАВАНИЕ МУЛЬТИМЕДИА (КАРТИНКИ, ВИДЕО, КРУЖОЧКИ, АУДИО, ГОЛОС, ГИФКИ)
        # ---------------------------------------------------------

        # 1. Голосовые сообщения (voice)
        voice_target = message.voice or (replied.voice if replied else None)
        if voice_target:
            process["voice"] = "wait"
            if voice_target.duration > 120:
                da = "🌸 Ой, голосовое сообщение слишком длинное (больше 2 минут)! Запиши, пожалуйста, покороче nya~ 👉👈"
                if getattr(event, "guest_message", None):
                    await g_answer(message, da)
                else:
                    await message.reply(da)
                return
            try:
                buf = io.BytesIO()
                await bot_inst.download(voice_target, destination=buf, timeout=120)
                buf.seek(0)
                v_bytes = buf.read()
                b64_voice = base64.b64encode(v_bytes).decode("utf-8")
                media_items.append({
                    "data": b64_voice,
                    "mime_type": "audio/ogg",
                    "process": "voice"
                })
            except Exception as e:
                process["voice"] = "error"
                print(f"{RED} -- voice download err: {e}{RESET}")

        # 2. Обычные аудиофайлы (audio)
        audio_target = message.audio or (replied.audio if replied else None)
        if audio_target:
            process["audio"] = "wait"
            try:
                if audio_target.file_size and audio_target.file_size > 20 * 1024 * 1024:
                    await message.reply("🌸 Аудиофайл слишком большой (больше 20 МБ)! Пришли файл поменьше nya~")
                    return
                buf = io.BytesIO()
                await bot_inst.download(audio_target, destination=buf, timeout=120)
                buf.seek(0)
                b64_audio = base64.b64encode(buf.read()).decode("utf-8")
                mime = audio_target.mime_type or "audio/mpeg"
                media_items.append({
                    "data": b64_audio,
                    "mime_type": mime,
                    "process": "audio"
                })
            except Exception as e:
                process["audio"] = "error"
                print(f"{RED} -- audio download err: {e}{RESET}")

        # 3. Кружочки (video_note)
        video_note_target = message.video_note or (replied.video_note if replied else None)
        if video_note_target:
            process["video_note"] = "wait"
            try:
                if video_note_target.file_size and video_note_target.file_size > 20 * 1024 * 1024:
                    await message.reply("🌸 Кружочек слишком тяжёлый (больше 20 МБ) nya~")
                    return
                buf = io.BytesIO()
                await bot_inst.download(video_note_target, destination=buf, timeout=120)
                buf.seek(0)
                b64_vn = base64.b64encode(buf.read()).decode("utf-8")
                media_items.append({
                    "data": b64_vn,
                    "mime_type": "video/mp4",
                    "process": "video_note"
                })
            except Exception as e:
                process["video_note"] = "error"
                print(f"{RED} -- video_note err: {e}{RESET}")

        # 4. Видео (video)
        video_target = message.video or (replied.video if replied else None)
        if video_target:
            process["video"] = "wait"
            try:
                if video_target.file_size and video_target.file_size > 20 * 1024 * 1024:
                    await message.reply("🌸 Видео слишком большое (больше 20 МБ)! Пришли видео поменьше nya~")
                    return
                buf = io.BytesIO()
                await bot_inst.download(video_target, destination=buf, timeout=120)
                buf.seek(0)
                b64_vid = base64.b64encode(buf.read()).decode("utf-8")
                mime = video_target.mime_type or "video/mp4"
                media_items.append({
                    "data": b64_vid,
                    "mime_type": mime,
                    "process": "video"
                })
            except Exception as e:
                process["video"] = "error"
                print(f"{RED} -- video err: {e}{RESET}")

        # 5. Гифки и анимации (animation)
        anim_target = message.animation or (replied.animation if replied else None)
        if anim_target:
            process["animation"] = "wait"
            try:
                if anim_target.file_size and anim_target.file_size > 20 * 1024 * 1024:
                    await message.reply("🌸 Гифка слишком большая (больше 20 МБ) nya~")
                    return
                buf = io.BytesIO()
                await bot_inst.download(anim_target, destination=buf, timeout=120)
                buf.seek(0)
                b64_anim = base64.b64encode(buf.read()).decode("utf-8")
                mime = anim_target.mime_type or "video/mp4"
                media_items.append({
                    "data": b64_anim,
                    "mime_type": mime,
                    "process": "animation"
                })
            except Exception as e:
                process["animation"] = "error"
                print(f"{RED} -- animation err: {e}{RESET}")

        # 6. Фотографии (photo)
        if replied and replied.photo:
            process["photo_a"] = "wait"
            try:
                photo_obj = replied.photo[-1]
                buf = io.BytesIO()
                await bot_inst.download(photo_obj, destination=buf, timeout=120)
                buf.seek(0)
                b64_img = base64.b64encode(buf.read()).decode("utf-8")
                media_items.append({
                    "data": b64_img,
                    "mime_type": "image/jpeg",
                    "process": "photo_a"
                })
            except Exception as e:
                process["photo_a"] = "error"
                print(f"{RED} -- photo_a err: {e}{RESET}")

        if message.photo:
            process["photo"] = "wait"
            try:
                photo_obj = message.photo[-1]
                buf = io.BytesIO()
                await bot_inst.download(photo_obj, destination=buf, timeout=120)
                buf.seek(0)
                b64_img = base64.b64encode(buf.read()).decode("utf-8")
                media_items.append({
                    "data": b64_img,
                    "mime_type": "image/jpeg",
                    "process": "photo"
                })
            except Exception as e:
                process["photo"] = "error"
                print(f"{RED} -- photo err: {e}{RESET}")

        # 7. Стикеры (sticker)
        sticker_target = message.sticker or (replied.sticker if replied else None)
        if sticker_target and sticker_target.is_video:
            process["video"] = "wait"
            try:
                buf = io.BytesIO()
                await bot_inst.download(sticker_target, destination=buf, timeout=120)
                media_items.append({
                    "data": base64.b64encode(buf.getvalue()).decode("utf-8"),
                    "mime_type": "video/webm",
                    "process": "video"
                })
            except Exception as e:
                process["video"] = "error"
                print(f"{YELLOW} -- video sticker err: {e}{RESET}")
        elif sticker_target and not sticker_target.is_animated:
            try:
                buf = io.BytesIO()
                await bot_inst.download(sticker_target, destination=buf, timeout=120)
                buf.seek(0)
                b64_stk = base64.b64encode(buf.read()).decode("utf-8")
                media_items.append({
                    "data": b64_stk,
                    "mime_type": "image/webp",
                    "process": "photo"
                })
            except Exception as e:
                print(f"{YELLOW} -- sticker err: {e}{RESET}")

        # 8. Документы (document)
        doc_target = message.document or (replied.document if replied else None)
        if doc_target:
            try:
                if doc_target.file_size and doc_target.file_size > 20 * 1024 * 1024:
                    await message.reply("🌸 Файл слишком большой! Лимит Telegram для ботов — 20 МБ nya~")
                    return
                buf = io.BytesIO()
                await bot_inst.download(doc_target, destination=buf, timeout=120)
                buf.seek(0)
                raw_bytes = buf.read()
                mime = doc_target.mime_type or ""

                if mime.startswith("image/"):
                    media_items.append({
                        "data": base64.b64encode(raw_bytes).decode("utf-8"),
                        "mime_type": mime,
                        "process": "photo"
                    })
                elif mime.startswith("video/"):
                    media_items.append({
                        "data": base64.b64encode(raw_bytes).decode("utf-8"),
                        "mime_type": mime,
                        "process": "video"
                    })
                elif mime.startswith("audio/"):
                    media_items.append({
                        "data": base64.b64encode(raw_bytes).decode("utf-8"),
                        "mime_type": mime,
                        "process": "audio"
                    })
                else:
                    # Текстовый документ
                    doc_text = raw_bytes.decode("utf-8", errors="ignore")[:MAX_PROMPT]
                    prompt = f"<файл: {doc_target.file_name}>\n{doc_text}\n</файл>\n{prompt}"
            except Exception as e:
                print(f"{YELLOW} -- doc err: {e}{RESET}")

        # Геолокация
        loc = message.location or (replied.location if replied else None)
        if loc:
            prompt += f"<геолокация>\n{loc.latitude}, {loc.longitude}\n</геолокация>\n"

        # Опросы
        poll_obj = message.poll or (replied.poll if replied else None)
        if poll_obj:
            prompt += f"<опрос: {poll_obj.question}>\n"
            for opt in poll_obj.options:
                prompt += f"- {opt.text}\n"
            prompt += "</опрос>\n"

        prompt = f"{prompt}\n{user_text[:MAX_PROMPT]}".strip()
        if replied_text:
            prompt = f"<ответ на сообщение>{replied_text[:800]}</ответ на сообщение>\n{prompt}"

        # Статус-сообщение
        if getattr(event, "message", None):
            if (config.get("stream") == "edit") or (config.get("stream") == "native" and user_id == message.chat.id):
                msg = await message.reply(make_graph(message, process))
        else:
            gmsg = await g_answer(message, make_graph(message, process))

        message_id = msg.message_id if msg else None

        # Генерация ответа с непрерывным статусом 'печатает...'
        typing_task = None
        result = ""
        try:
            if getattr(event, "message", None):
                typing_task = asyncio.create_task(keep_typing(message.chat.id))
            result = await generate(
                bot=bot_inst,
                prompt=prompt,
                chat_id=message.chat.id if getattr(event, "message", None) else None,
                user_id=user_id,
                message_id=message_id,
                media_items=media_items,
                msg=msg,
                process=process,
                message=message,
                inline_id=gmsg.inline_message_id if gmsg else None,
            )
        except Exception as e:
            print(f"{RED} -- generate exception: {e}{RESET}")
            result = f"🌸 Ой, возникла ошибочка при обращении к нейросети: {e} nya~"
        finally:
            if typing_task:
                typing_task.cancel()
            if user_id in last_command_time:
                last_command_time[user_id][1] = False
                last_command_time[user_id][2] = []

        if getattr(event, "guest_message", None):
            add_one_to("stats/guest")

    # Если включен режим отправки файлом
    if prompt_cfg.get("filer"):
        if msg:
            await msg.delete()
        file = BufferedInputFile(
            file=(result or " ").encode("utf-8"),
            filename="answer.txt"
        )
        return await message.reply_document(document=file)

    # Отправка результата с сохранением красивого форматирования и без обрывов
    try:
        if getattr(event, "guest_message", None):
            if len(result) > 4000:
                result = result[:3900] + "...\n\n<i>(сообщение сокращено для гостевого режима nya~)</i>"
            html_res = markdown_to_telegram_html(result)
            if gmsg:
                try:
                    await bot_inst.edit_message_text(text=html_res, inline_message_id=gmsg.inline_message_id, parse_mode="HTML")
                except Exception:
                    await bot_inst.edit_message_text(text=result, inline_message_id=gmsg.inline_message_id, parse_mode=None)
            else:
                await g_answer(message, html_res, user_id=user_id, parse_mode="HTML")
        elif getattr(event, "message", None):
            await send_formatted_reply(message=message, text=result, stream_msg=msg)
    except Exception as e:
        print(f"{RED} -- send result error: {e}{RESET}")
        try:
            await message.reply(result[:4000], parse_mode=None)
        except Exception:
            pass


@router.inline_query()
async def inline_handler(inline_query: InlineQuery):
    user_id = inline_query.from_user.id
    ensure_user(user_id)
    config = get_user_config(user_id)

    if inline_query.query == "clear":
        result = [
            InlineQueryResultArticle(
                id="1",
                title="Очистить память 🌸",
                description="Очистить контекст диалога с FemboyGPT ✨",
                input_message_content=InputTextMessageContent(
                    message_text="🌸 Моя память успешно очищена nya~! Жду новых сообщений 👉👈"
                ),
            )
        ]
    else:
        q = inline_query.query.strip() or "привет"
        button = InlineKeyboardButton(text="Думаю лапками... 🐾", callback_data="wait")
        result = [
            InlineQueryResultArticle(
                id="1",
                title="Спросить FemboyGPT ✨",
                description=f'Спросить: "{q[:40]}"',
                input_message_content=InputTextMessageContent(
                    message_text=f"🌸 <i>Фембойчик думает над запросом:</i> <b>{q}</b>... ✨",
                    parse_mode="HTML"
                ),
                reply_markup=InlineKeyboardMarkup(inline_keyboard=[[button]]),
            )
        ]

    await inline_query.answer(results=result, cache_time=0)


@router.chosen_inline_result()
async def chosen_inline_result_handler(chosen_result: ChosenInlineResult):
    inline_message_id = chosen_result.inline_message_id
    user_id = chosen_result.from_user.id
    config = get_user_config(user_id)
    
    if chosen_result.query == "clear":
        user_contexts[user_id] = []
        return

    current_time = time.time()
    warn_text, blocked = is_blocked(user_id)
    if blocked:
        if warn_text:
            await bot.edit_message_text(text=warn_text, inline_message_id=inline_message_id, parse_mode="HTML")
        return

    add_one_to("stats/inline")
    last_command_time[user_id] = [current_time, True, [inline_message_id]]

    if inline_message_id:
        try:
            res = await generate(
                prompt=chosen_result.query[:MAX_PROMPT],
                user_id=user_id,
            )
            last_command_time[user_id] = [current_time, False, []]
            if res:
                html_res = markdown_to_telegram_html(res[:3900])
                try:
                    await bot.edit_message_text(text=html_res, inline_message_id=inline_message_id, parse_mode="HTML")
                except Exception:
                    await bot.edit_message_text(text=res[:4000], inline_message_id=inline_message_id, parse_mode=None)
        except Exception as e:
            err = parse_response(str(e))
            await bot.edit_message_text(text=err["message"], inline_message_id=inline_message_id, parse_mode=None)


async def main():
    ensure_path("stats/gens")
    ensure_path("stats/inline")
    ensure_path("stats/guest")
    ensure_path("stats/ben")
    ensure_path("stats/reporn")

    # Попытка подключиться к Telegram с автоповтором при сбоях сети
    for attempt in range(1, 6):
        try:
            await bot.delete_webhook(drop_pending_updates=True)
            break
        except Exception as e:
            if attempt == 5:
                print(f"{RED}{BOLD}🐾 Не удалось подключиться к Telegram API: {e}{RESET}")
                print(f"{YELLOW}💡 Подсказка: возможно, соединение с api.telegram.org блокируется провайдером.{RESET}")
                print(f"{YELLOW}💡 Проверьте соединение или укажите PROXY в локальном config.py (например PROXY=socks5://127.0.0.1:10808){RESET}")
                raise
            print(f"{YELLOW}🐾 Сбой сети при подключении к Telegram ({e}). Повторная попытка {attempt}/5 через 3 сек...{RESET}")
            await asyncio.sleep(3)

    print(f"{PINK}{BOLD}🌸 FemboyGPT готов принимать сообщения и дарить радость! ✨{RESET}")
    try:
        await dp.start_polling(
            bot,
            polling_timeout=30,
            backoff_config=BackoffConfig(min_delay=2, max_delay=30, factor=2, jitter=0.2),
            skip_updates=True,
            allowed_updates=[
                "message",
                "callback_query",
                "guest_message",
                "inline_query",
                "chosen_inline_result",
            ],
        )
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
