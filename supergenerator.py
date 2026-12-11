# 🌸 FemboyGPT SuperGenerator 🌸
# Генератор ответов нейросеточек и мультимодальной обработки nya~ ✨

import ai
import aiohttp
import asyncio
import base64
import os
import re
import subprocess
import tempfile
from datetime import datetime
from statistics import *
from colors import *
from helpers import *
from config import *
from vars import *
from prompts import TOOLS_PROMPT, IMAGE_PROMPT, MEDIA_PROMPT, ADD_TO_PROMPT

from aiogram.exceptions import TelegramBadRequest

GEMINI_SAFETY_SETTINGS = [
    {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
    {"category": "HARM_CATEGORY_JAILBREAK", "threshold": "BLOCK_NONE"},
]



def model_supports_media(settings: dict, mime_type: str) -> bool:
    """Check capability for this media type, not just generic vision support."""
    if settings.get("multimodal"):
        return True
    if mime_type.startswith("image/"):
        return bool(settings.get("vision"))
    if mime_type.startswith("audio/"):
        return bool(settings.get("audio"))
    if mime_type.startswith("video/"):
        return bool(settings.get("video"))
    return False


async def adapt_media_messages(messages: list, settings: dict) -> list:
    """Replace media a fallback model cannot consume with a text description."""
    adapted = []
    for message in messages:
        copied = dict(message)
        content = copied.get("content")
        if isinstance(content, list):
            new_content = []
            for part in content:
                if not isinstance(part, dict) or part.get("type") != "media":
                    new_content.append(part)
                    continue
                media = part.get("media", {})
                mime_type = media.get("mime_type", "image/jpeg")
                if model_supports_media(settings, mime_type):
                    new_content.append(part)
                else:
                    description = await media2text(media.get("data", ""), mime_type)
                    new_content.append({
                        "type": "text",
                        "text": f"<распознанное медиа>\n{description}\n</распознанное медиа>",
                    })
            copied["content"] = new_content
        adapted.append(copied)
    return adapted


def add_current_datetime(system_text: str) -> str:
    now = datetime.now().astimezone()
    current = now.strftime("%d.%m.%Y %H:%M %Z")
    return (
        f"{system_text or ''}\n\nТекущая дата и время: {current}. "
        "Используй их, когда пользователь спрашивает о сегодняшней дате, текущем времени или текущем годе. "
        "Не подменяй их датой из обучающих данных."
    )


async def generate(
    prompt: str,
    bot=None,
    user_id=None,
    chat_id=None,
    message_id=None,
    images=None,
    media_items=None,
    msg=None,
    process=None,
    message=None,
    inline_id=None,
    system_prompt=None,
) -> str:
    prompt = apply_time_tags(prompt)
    
    # Объединяем media_items и устаревший images
    all_media = []
    if media_items:
        all_media.extend(media_items)
    if images:
        for img in images:
            all_media.append({
                "data": img["data"],
                "mime_type": img.get("mime_type", "image/jpeg"),
                "process": img.get("process", "photo")
            })

    if user_id:
        if user_id not in user_contexts:
            user_contexts[user_id] = []

        config = get_user_config(user_id)
        model_str = config.get("model", DEFAULT_MODEL)
        if "*" not in model_str:
            print(f"{RED} -- err model - failed to get prov&model in '{model_str}'{RESET}")
            model_str = DEFAULT_MODEL

        # Если модель в профиле устарела или отсутствует в списке MODELS
        if model_str != "all*auto":
            prov_test, mod_test = model_str.split("*", 1)
            if prov_test not in MODELS or mod_test not in MODELS.get(prov_test, {}):
                print(f"{YELLOW} -- Модель '{model_str}' не найдена, используем {DEFAULT_MODEL}{RESET}")
                model_str = DEFAULT_MODEL

        is_auto = model_str == "all*auto" and AUTO_MODEL and AUTO_MODELS
        model_parts = model_str.split("*")

        stream_cf = config.get("stream", "none")
        system_prompt_name = config.get("prompt", "standart")
        user_prompts = config.get("prompts", {})
        prompts = SYSTEM_PROMPTS | user_prompts

        if system_prompt_name in prompts:
            system_prompt = prompts[system_prompt_name]["text"]
        else:
            system_prompt = SYSTEM_PROMPTS.get("standart", {}).get("text", "")

        language_instruction = (
            "\n\nReply in English. Keep the selected persona and formatting, but write all explanations and user-facing text in natural English."
            if config.get("language", "ru") == "en" else ""
        )
        system_prompt = add_current_datetime((system_prompt or "") + ADD_TO_PROMPT + TOOLS_PROMPT + language_instruction)

        content = []

        # Мультимодальная обработка медиа (картинки, видео, аудио, кружочки, гифки)
        if all_media and not is_auto:
            provider_name = model_parts[0]
            model_name = model_parts[1]
            mod_settings = MODELS.get(provider_name, {}).get(model_name, {})
            for item in all_media:
                mime_type = item.get("mime_type", "image/jpeg")
                if model_supports_media(mod_settings, mime_type):
                    content.append({
                        "type": "media",
                        "media": {
                            "mime_type": mime_type,
                            "data": item["data"]
                        }
                    })
                else:
                    # Модель принимает не этот тип медиа: извлекаем его отдельно.
                    proc_key = item.get("process")
                    try:
                        if process and msg and message and proc_key:
                            process[proc_key] = "make"
                            await msg.edit_text(make_graph(message, process))
                        media_desc = await media2text(item["data"], item.get("mime_type", "image/jpeg"))
                        prompt = f"<распознанное медиа>\n{media_desc}\n</распознанное медиа>\n{prompt}"
                    except Exception as e:
                        if process and msg and message and proc_key:
                            process[proc_key] = "error"
                            await msg.edit_text(make_graph(message, process))
                        print(f"{RED} -- err media - {e}{RESET}")
                    else:
                        if process and msg and message and proc_key:
                            process[proc_key] = "done"
                            await msg.edit_text(make_graph(message, process))

        content.append({"type": "text", "text": prompt})

        # ЭКОНОМИЯ ТОКЕНОВ:
        # Для текущего запроса передаем всё, но в долговременную историю диалога сохраняем только чистый текст
        # без тяжелых base64 картинок/видео и без многотысячных файлов!
        user_contexts[user_id].append({
            "role": "user",
            "content": [{"type": "text", "text": prompt[:2500]}]
        })
        user_contexts[user_id] = user_contexts[user_id][-MAX_CONTEXT:]

        # Формируем контекст для запроса (в последнее сообщение кладем текущий content с медиа)
        context = list(user_contexts[user_id][:-1])
        context.append({"role": "user", "content": content})

        messages = [{"role": "system", "content": system_prompt}] + context
    else:
        is_auto = True
        model_parts = ["all", "auto"]
        stream_cf = "none"
        content = []
        if all_media:
            for item in all_media:
                content.append({
                    "type": "media",
                    "media": {
                        "mime_type": item.get("mime_type", "image/jpeg"),
                        "data": item["data"]
                    }
                })
        content.append({"type": "text", "text": prompt})
        sp = add_current_datetime((system_prompt or SYSTEM_PROMPTS["standart"]["text"]) + TOOLS_PROMPT)
        messages = [
            {"role": "system", "content": sp},
            {"role": "user", "content": content}
        ]

    text = ""
    total_in = 0
    total_out = 0
    tools_used = []

    if str(user_id) in temp_benned:
        return temp_benned[str(user_id)]

    add_one_to("stats/gens")

    provider = None
    key = None
    model_name = None
    settings = {}
    sent_messages = []

    if is_auto:
        expanded = expand_auto_models()
        last_type = ""
        for entry in expanded:
            if last_type == "da":
                break
            parts = entry.split("*")
            cur_provider_name = parts[0]
            cur_model_name = parts[1]
            cur_provider = PROVIDERS.get(cur_provider_name)
            if not cur_provider:
                continue
            cur_settings = MODELS.get(cur_provider_name, {}).get(cur_model_name, {})
            cur_key = get_key(cur_provider_name, entry)

            auto_content = []
            if all_media:
                for item in all_media:
                    mime_type = item.get("mime_type", "image/jpeg")
                    if model_supports_media(cur_settings, mime_type):
                        auto_content.append({
                            "type": "media",
                            "media": {"mime_type": mime_type, "data": item["data"]}
                        })
                    else:
                        proc_key = item.get("process")
                        try:
                            if process and msg and message and proc_key:
                                process[proc_key] = "make"
                                await msg.edit_text(make_graph(message, process))
                            desc = await media2text(item["data"], mime_type)
                            auto_content.append({"type": "text", "text": f"<распознанное медиа>\n{desc}\n</распознанное медиа>"})
                        except Exception as e:
                            print(f"{RED} -- err auto media - {e}{RESET}")
                            auto_content.append({"type": "text", "text": "Не удалось распознать прикреплённое медиа."})
                        else:
                            if process and msg and message and proc_key:
                                process[proc_key] = "done"
                                await msg.edit_text(make_graph(message, process))
                auto_content.append({"type": "text", "text": prompt})
            else:
                auto_content.append({"type": "text", "text": prompt})

            auto_messages = [
                {"role": "system", "content": messages[0]["content"]},
                {"role": "user", "content": auto_content},
            ] + messages[2:]

            text = await openai_generate_text(
                api=cur_provider,
                api_key=cur_key,
                bot=bot,
                model=cur_model_name,
                settings=cur_settings,
                messages=auto_messages,
                stream=False,
                stream_cf=stream_cf,
                chat_id=chat_id,
                draft_id=chat_id,
                message_id=message_id,
                inline_id=inline_id,
            )

            if isinstance(text, dict) and text.get("type") == "da":
                provider = cur_provider
                key = cur_key
                model_name = cur_model_name
                settings = cur_settings
                sent_messages = auto_messages

            if isinstance(text, dict):
                total_in += text.get("input") or 0
                total_out += text.get("output") or 0
                if text.get("type") == "error" and text.get("etype") in ["connection", "timeout", "int", "incomplete"]:
                    await alert_admin(bot, cur_provider_name, text.get("text", ""))
                last_type = text.get("type", "")

        if text == "" or (isinstance(text, dict) and text.get("type") != "da"):
            if text == "":
                text = {
                    "type": "error",
                    "text": "Ой, все модельки сейчас заняты или отдыхают nya~ Попробуй через минутку! 🐾",
                }
    else:
        provider_name = model_parts[0]
        model_name = model_parts[1]
        provider = PROVIDERS.get(provider_name)
        if not provider:
            return "🌸 Ой, выбранный провайдер недоступен! Пожалуйста, выбери модель Gemini в /settings nya~ ✨"
        settings = MODELS.get(provider_name, {}).get(model_name, {})
        key = get_key(provider_name, model_str)
        sent_messages = messages

        if stream_cf == "native" and user_id == chat_id and not settings.get("nostream", False):
            stream = True
        elif stream_cf == "edit" and chat_id and message_id and not settings.get("nostream", False):
            stream = True
        elif (stream_cf == "edit" or stream_cf == "native") and inline_id:
            stream = True
        else:
            stream = False

        if process and msg and message:
            process["text"] = "make"
            await msg.edit_text(make_graph(message, process))

        text = await openai_generate_text(
            api=provider,
            api_key=key,
            bot=bot,
            model=model_name,
            settings=settings,
            messages=messages,
            stream=stream,
            stream_cf=stream_cf,
            chat_id=chat_id,
            draft_id=chat_id,
            message_id=message_id,
            inline_id=inline_id,
        )

        if isinstance(text, dict):
            total_in += text.get("input") or 0
            total_out += text.get("output") or 0
            if text.get("type") == "error" and AUTO_FALLBACK:
                # Автоматический fallback на резервные модели
                error_text = str(text.get("text", "")).lower()
                is_retryable = text.get("etype") in {"connection", "timeout", "incomplete", "quota"} or any(
                    err_word in error_text
                    for err_word in ["timeout", "timed out", "connection", "cannot connect", "getaddrinfo", "dns", "429", "500", "502", "503", "504", "overloaded", "quota", "исчерпаны"]
                )
                for fb_entry in AUTO_MODELS if is_retryable else []:
                    fb_p = fb_entry.split("*", 1)
                    fb_prov, fb_mod = fb_p[0], fb_p[1]
                    if fb_prov == provider_name:
                        if fb_mod == model_name:
                            continue
                    fb_provider = PROVIDERS.get(fb_prov)
                    if not fb_provider:
                        continue
                    fb_key = get_key(fb_prov, fb_entry)
                    fb_settings = MODELS.get(fb_prov, {}).get(fb_mod, {})
                    print(f"{PINK}🌸 Основная модель не ответила, переключаюсь на {fb_prov}*{fb_mod}... nya~{RESET}")
                    fb_messages = await adapt_media_messages(messages, fb_settings)
                    fb_text = await openai_generate_text(
                        api=fb_provider,
                        api_key=fb_key,
                        bot=bot,
                        model=fb_mod,
                        settings=fb_settings,
                        messages=fb_messages,
                        stream=False,
                        stream_cf="none",
                        chat_id=chat_id,
                        draft_id=chat_id,
                        message_id=message_id,
                        inline_id=inline_id,
                    )
                    if isinstance(fb_text, dict) and fb_text.get("type") == "da":
                        text = fb_text
                        provider = fb_provider
                        key = fb_key
                        model_name = fb_mod
                        settings = fb_settings
                        break

            if text.get("type") == "error" and text.get("etype") in ["connection", "timeout", "int", "incomplete"]:
                await alert_admin(bot, provider_name, text.get("text", ""))

    # Вызовы поиска (инструменты)
    for _ in range(2):
        if not isinstance(text, dict) or text.get("type") != "da":
            break
        tool = extract_tool(text.get("text", ""))
        if not tool:
            break
        kind, query = tool
        try:
            if kind == "search":
                tool_result = await web_search(query)
            else:
                tool_result = await wiki_search(query)
            tools_used.append(kind)
        except Exception as e:
            print(f"{RED} -- tool {kind} - {e}{RESET}")
            tool_result = f"поиск временно недоступен ({e})"

        tool_exchange = [
            {
                "role": "assistant",
                "content": [{"type": "text", "text": text["text"]}],
            },
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": f"<результаты поиска>\n{tool_result[:1500]}\n</результаты>\nОтветь на вопрос пользователя, используя эти данные. Теги поиска больше не пиши.",
                    }
                ],
            },
        ]
        sent_messages += tool_exchange

        if provider and key and model_name:
            text = await openai_generate_text(
                api=provider,
                api_key=key,
                bot=bot,
                model=model_name,
                settings=settings,
                messages=sent_messages,
                stream=False,
                stream_cf=stream_cf,
                chat_id=chat_id,
                draft_id=chat_id,
                message_id=message_id,
                inline_id=inline_id,
            )
            if isinstance(text, dict):
                total_in += text.get("input") or 0
                total_out += text.get("output") or 0

    if tools_used and isinstance(text, dict) and text.get("type") == "da":
        tool_names = []
        if "search" in tools_used:
            tool_names.append("DuckDuckGo 🔍")
        if "wiki" in tools_used:
            tool_names.append("Википедия 📚")
        text["text"] = "🔍 *Использованы источники: " + ", ".join(tool_names) + "*\n\n" + text["text"]

    if user_id and isinstance(text, dict) and text.get("type") == "da":
        add_tokens(user_id, total_in, total_out)
        # Очищаем системные артефакты и скучные отказы цензуры
        clean_ans = handle_censorship_refusal(remove_think_tags(text["text"]))
        text["text"] = clean_ans
        user_contexts[user_id].append({
            "role": "assistant",
            "content": [{"type": "text", "text": clean_ans[:2500]}]
        })
        user_contexts[user_id] = user_contexts[user_id][-MAX_CONTEXT:]

    if isinstance(text, dict):
        raw_out = text.get("text", str(text))
        return handle_censorship_refusal(remove_think_tags(raw_out))
    return handle_censorship_refusal(remove_think_tags(str(text)))


async def transcribe_groq_audio(audio_base64: str, mime_type: str = "audio/ogg") -> str:
    """Резервная транскрипция голосовых и аудио через Groq Whisper (whisper-large-v3-turbo)"""
    groq_api = PROVIDERS.get("groq", {})
    if not groq_api.get("key") and not groq_api.get("keys"):
        return ""
    active_groq_keys = [k for k in (ai.GROQ_API_KEYS or []) if k not in ai.dead_groq_keys]
    if active_groq_keys and all(k in ai.exhausted_groq_keys for k in active_groq_keys):
        ai.exhausted_groq_keys.clear()
    try:
        import base64
        audio_bytes = base64.b64decode(audio_base64)
        ext = "ogg"
        if "mp3" in mime_type:
            ext = "mp3"
        elif "wav" in mime_type:
            ext = "wav"
        elif "m4a" in mime_type or "mp4" in mime_type:
            ext = "m4a"

        url = "https://api.groq.com/openai/v1/audio/transcriptions"
        timeout = aiohttp.ClientTimeout(total=120, connect=15, sock_read=105)
        for _ in range(max(1, len(groq_api.get("keys") or [groq_api.get("key")]))):
            key = ai.get_working_groq_key(groq_api.get("key"))
            if not key:
                break
            data = aiohttp.FormData()
            data.add_field("file", audio_bytes, filename=f"voice.{ext}", content_type=mime_type)
            data.add_field("model", "whisper-large-v3-turbo")
            data.add_field("response_format", "text")
            headers = {"Authorization": f"Bearer {key}"}
            async with aiohttp.ClientSession(connector=ai._make_connector(), headers=headers, timeout=timeout) as s:
                async with s.post(url, data=data) as r:
                    if r.status == 200:
                        return (await r.text()).strip()
                    body = await r.text()
                    if r.status == 429:
                        ai.exhausted_groq_keys.add(key)
                        continue
                    if r.status == 401:
                        ai.dead_groq_keys.add(key)
                        continue
                    if r.status == 403:
                        ai.exhausted_groq_keys.add(key)
                        continue
                    print(f" -- Groq Whisper API error ({r.status}): {body[:160]}")
                    break
    except Exception as e:
        print(f" -- Groq Whisper error: {e}")
    return ""


async def groq_describe_image(media_base64: str, mime_type: str = "image/jpeg") -> str:
    """Describe images, GIF frames, or sampled video frames with Qwen Vision."""
    groq_api = PROVIDERS.get("groq", {})
    if not groq_api:
        return ""
    try:
        media_prompt = MEDIA_PROMPT if mime_type.startswith("video/") else IMAGE_PROMPT
        media_parts = [{"type": "text", "text": media_prompt}]
        if mime_type.startswith("video/"):
            frames, audio_data = await asyncio.to_thread(extract_video_frames, media_base64, mime_type)
            media_parts.extend({"type": "media", "media": {"mime_type": "image/jpeg", "data": frame}} for frame in frames)
            if audio_data:
                transcript = await transcribe_groq_audio(audio_data, "audio/wav")
                if transcript:
                    media_parts.append({"type": "text", "text": f"Речь из видео (расшифровка):\n{transcript}"})
        elif "gif" in mime_type:
            from PIL import Image
            import io
            gif = Image.open(io.BytesIO(base64.b64decode(media_base64)))
            frame_count = getattr(gif, "n_frames", 1)
            indices = sorted({0, frame_count // 2, frame_count - 1})
            for index in indices:
                gif.seek(index)
                frame = gif.convert("RGB")
                out = io.BytesIO()
                frame.save(out, format="JPEG", quality=85)
                media_parts.append({
                    "type": "media",
                    "media": {"mime_type": "image/jpeg", "data": base64.b64encode(out.getvalue()).decode("ascii")},
                })
        else:
            media_parts.append({"type": "media", "media": {"mime_type": mime_type, "data": media_base64}})

        if not any(part.get("type") == "media" for part in media_parts):
            return ""
        messages = [
            {
                "role": "user",
                "content": media_parts
            }
        ]
        alo = {
            "url": groq_api["url"],
            "api_key": groq_api.get("key"),
            "model": "qwen/qwen3.8-27b",
            "messages": messages,
            "stream": False,
            "max_tokens": 1500,
        }
        completion = None
        async for chunk in ai.completions(**alo):
            completion = chunk
        if completion and isinstance(completion, dict) and "choices" in completion:
            return completion["choices"][0].get("message", {}).get("content", "")
    except Exception as e:
        print(f" -- Groq Vision fallback error: {e}")
    return ""


def extract_video_frames(media_base64: str, mime_type: str) -> tuple[list, str]:
    """Sample up to three video frames and its audio track for Qwen/Whisper."""
    extension = ".webm" if "webm" in mime_type else ".mov" if "quicktime" in mime_type else ".mp4"
    raw_video = base64.b64decode(media_base64)
    frames = []
    audio_data = ""

    with tempfile.TemporaryDirectory(prefix="femboygpt-media-") as work_dir:
        video_path = os.path.join(work_dir, "input" + extension)
        with open(video_path, "wb") as video_file:
            video_file.write(raw_video)
        ffmpeg = __import__("imageio_ffmpeg").get_ffmpeg_exe()

        try:
            probe = subprocess.run(
                [ffmpeg, "-hide_banner", "-i", video_path],
                capture_output=True,
                text=True,
                timeout=20,
            )
            probe_text = probe.stderr or ""
        except (OSError, subprocess.SubprocessError):
            probe_text = ""
        duration_match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", probe_text)
        if duration_match:
            hours, minutes, seconds = duration_match.groups()
            duration = int(hours) * 3600 + int(minutes) * 60 + float(seconds)
            seeks = sorted({0.0, max(0.0, duration / 2), max(0.0, duration - 0.5)})
        else:
            seeks = [0.0]

        for index, seek in enumerate(seeks[:3]):
            frame_path = os.path.join(work_dir, f"frame-{index}.jpg")
            try:
                result = subprocess.run(
                    [ffmpeg, "-hide_banner", "-loglevel", "error", "-ss", str(seek), "-i", video_path,
                     "-frames:v", "1", "-vf", "scale=768:768:force_original_aspect_ratio=decrease", "-y", frame_path],
                    capture_output=True,
                    timeout=30,
                )
            except (OSError, subprocess.SubprocessError):
                continue
            if result.returncode == 0 and os.path.exists(frame_path):
                with open(frame_path, "rb") as frame_file:
                    frames.append(base64.b64encode(frame_file.read()).decode("ascii"))

        audio_path = os.path.join(work_dir, "audio.wav")
        try:
            audio_result = subprocess.run(
                [ffmpeg, "-hide_banner", "-loglevel", "error", "-i", video_path, "-vn", "-t", "120", "-ac", "1", "-ar", "16000", "-f", "wav", "-y", audio_path],
                capture_output=True,
                timeout=90,
            )
            if audio_result.returncode == 0 and os.path.exists(audio_path):
                with open(audio_path, "rb") as audio_file:
                    audio_data = base64.b64encode(audio_file.read()).decode("ascii")
        except (OSError, subprocess.SubprocessError):
            pass

    return frames, audio_data


async def media2text(media_base64: str, mime_type: str = "image/jpeg") -> str:
    """
    Универсальное распознавание медиа:
    1. Через Gemini API (фото, видео, аудио, кружочки, гифки)
    2. При сетевом сбое/недоступности Gemini:
       - Аудио и голосовые -> Groq Whisper API (whisper-large-v3-turbo)
       - Картинки и гифки -> Groq Qwen Vision (qwen/qwen3.8-27b)
    """
    model_str = IMAGE_MODEL or "gemini*gemini-3.5-flash"
    parts = model_str.split("*", 1)
    provider_name = parts[0]
    model_name = parts[1] if len(parts) > 1 else "gemini-3.5-flash"

    api = PROVIDERS.get(provider_name) or PROVIDERS.get("gemini")
    prompt_instruction = MEDIA_PROMPT if ("audio" in mime_type or "video" in mime_type) else IMAGE_PROMPT

    if api:
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_instruction},
                    {
                        "type": "media",
                        "media": {
                            "mime_type": mime_type,
                            "data": media_base64
                        }
                    }
                ]
            }
        ]

        alo = {
            "url": api["url"],
            "api_key": api.get("key"),
            "model": model_name,
            "messages": messages,
            "stream": False,
            "max_tokens": 1500,
            "extra": extra_body
        }

        try:
            completion = None
            async for chunk in ai.completions(**alo):
                completion = chunk

            if completion and isinstance(completion, dict) and "choices" in completion:
                choice = completion["choices"][0]
                if choice.get("finish_reason") == "content_filter: PROHIBITED_CONTENT":
                    return "Ой, это медиа содержит запрещённый контент по фильтрам Gemini nya~ 🐾"
                res_text = choice.get("message", {}).get("content", "")
                if res_text:
                    return res_text
        except Exception as e:
            print(f"{RED} -- Gemini media2text error: {e}, пробую резервный распознаватель...{RESET}")

    # =========================================================
    # Резервный fallback (Groq Whisper / Groq Qwen Vision)
    # =========================================================
    if "audio" in mime_type:
        text = await transcribe_groq_audio(media_base64, mime_type)
        if text:
            return f"Голосовое сообщение (расшифровка):\n«{text}»"
    elif "image" in mime_type or "gif" in mime_type:
        desc = await groq_describe_image(media_base64, mime_type)
        if desc:
            return desc
    elif "video" in mime_type:
        desc = await groq_describe_image(media_base64, mime_type)
        if desc:
            return desc

    return "Не удалось полностью распознать медиа-файл nya~ 😿"


# Обратная совместимость для старого image2text
async def image2text(image: str) -> str:
    return await media2text(image, "image/jpeg")


def extract_error(resp):
    if isinstance(resp, dict):
        err = resp.get("error")
        if isinstance(err, dict):
            return str(err.get("message") or err)
        elif err:
            return str(err)
        return str(resp.get("message") or "") if "message" in resp else ""
    return ""


async def openai_generate_text(
    api,
    bot,
    model,
    settings,
    messages,
    stream,
    stream_cf,
    chat_id=None,
    draft_id=None,
    message_id=None,
    inline_id=None,
    api_key=None,
) -> dict:
    usage_in = 0
    usage_out = 0

    try:
        user_prompt = ""
        if messages:
            for m in reversed(messages):
                if isinstance(m, dict) and m.get("role") == "user":
                    c = m.get("content", "")
                    if isinstance(c, list):
                        user_prompt = " ".join(p.get("text", "") for p in c if isinstance(p, dict) and p.get("type") == "text")
                    else:
                        user_prompt = str(c)
                    break
        extra = dict(extra_body)
        extra["safetySettings"] = GEMINI_SAFETY_SETTINGS

        # Ограничиваем глубину сообщений, чтобы не жечь токены
        limited_messages = []
        if messages and isinstance(messages[0], dict) and messages[0].get("role") == "system":
            limited_messages.append(messages[0])
            tail = messages[1:][-MAX_CONTEXT * 2 :]
            limited_messages.extend(tail)
        else:
            limited_messages = messages[-MAX_CONTEXT * 2 :]

        alo = {
            "url": api["url"],
            "api_key": api_key or api.get("key"),
            "model": model,
            "messages": limited_messages,
            "stream": stream,
            "max_tokens": MAX_TOKENS,
            "extra": extra
        }

        if stream:
            message_text = ""
            stream_error = ""
            counter = 0
            counter_split = STREAMING_SPLIT_SYMBOLS or 300
            last_sent_len = 0

            if not draft_id:
                draft_id = chat_id

            async for chunk in ai.completions(**alo):
                try:
                    if isinstance(chunk, dict) and "choices" in chunk and chunk["choices"]:
                        choice = chunk["choices"][0]
                        finish_reason = choice.get("finish_reason")
                        if finish_reason == "content_filter: PROHIBITED_CONTENT":
                            return {
                                "type": "da",
                                "text": handle_censorship_refusal("сексуальных беседах"),
                                "input": 0,
                                "output": 0,
                            }
                        delta = choice.get("delta", {})
                        content_piece = delta.get("content", "") if isinstance(delta, dict) else ""
                    else:
                        content_piece = ""
                except Exception:
                    if isinstance(chunk, dict) and chunk.get("usage"):
                        u = chunk["usage"]
                        usage_in = u.get("prompt_tokens", 0) or 0
                        usage_out = u.get("completion_tokens", 0) or 0
                        continue
                    err_text = extract_error(chunk)
                    if err_text:
                        err_parsed = parse_response(err_text)
                        return {"type": "error", "text": err_parsed["message"], "etype": err_parsed["type"]}
                    continue

                if content_piece:
                    message_text += content_piece
                    counter += len(content_piece)

                    # Обновляем стриминг каждые counter_split символов
                    if counter - last_sent_len >= counter_split:
                        last_sent_len = counter
                        display_text, _ = clean_tail_repeats(message_text)
                        display_text = fix_markdown(display_text)

                        if len(display_text) > 3800:
                            display_text = display_text[:3790].rsplit("\n", 1)[0] + "\n…"
                        else:
                            display_text += " ▋"

                        try:
                            if stream_cf == "native" and chat_id and draft_id:
                                await bot.send_message_draft(chat_id=chat_id, draft_id=draft_id, text=display_text)
                            elif stream_cf == "edit" and chat_id and message_id:
                                await bot.edit_message_text(chat_id=chat_id, message_id=message_id, text=display_text)
                            elif (stream_cf == "edit" or stream_cf == "native") and inline_id:
                                await bot.edit_message_text(inline_message_id=inline_id, text=display_text)
                        except TelegramBadRequest:
                            pass
                        except Exception:
                            pass

            text_result, _ = clean_tail_repeats(message_text)
            text_result = clean_cjk_and_brands(text_result, user_prompt)
            text_result = fix_markdown(text_result)
            text_result = handle_censorship_refusal(text_result)
            if not text_result.strip():
                return {
                    "type": "error",
                    "text": "🌸 Моделька вернула пустой ответ. Попробуй задать вопрос чуточку иначе nya~",
                    "etype": "empty",
                }
            return {
                "type": "da",
                "text": text_result,
                "input": usage_in,
                "output": usage_out,
            }

        else:
            completion = None
            text_out = ""

            try:
                async for item in ai.completions(**alo):
                    completion = item

                if completion is None:
                    return {
                        "type": "error",
                        "text": "🌸 Серверы нейросети сейчас не отвечают. Подожди секундочку и повтори nya~ ✨",
                        "etype": "empty",
                    }

                err_msg = extract_error(completion)
                if err_msg:
                    err_parsed = parse_response(err_msg)
                    return {"type": "error", "text": err_parsed["message"], "etype": err_parsed["type"]}

                if isinstance(completion, dict) and "choices" in completion and completion["choices"]:
                    choice = completion["choices"][0]
                    if choice.get("finish_reason") == "content_filter: PROHIBITED_CONTENT":
                        return {
                            "type": "da",
                            "text": handle_censorship_refusal("сексуальных беседах"),
                            "input": 0,
                            "output": 0,
                        }
                    text_out = choice.get("message", {}).get("content", "")

                    if completion.get("usage"):
                        u = completion["usage"]
                        usage_in = u.get("prompt_tokens", 0) or 0
                        usage_out = u.get("completion_tokens", 0) or 0

            except Exception as e:
                print(f"{RED} -- generate error: {e}{RESET}")
                err_parsed = parse_response(str(e))
                return {
                    "type": "error",
                    "text": err_parsed["message"],
                    "etype": "exception",
                }

            text_out, _ = clean_tail_repeats(text_out)
            text_out = clean_cjk_and_brands(text_out, user_prompt)
            text_out = fix_markdown(text_out)
            text_out = handle_censorship_refusal(text_out)
            if not text_out.strip():
                return {
                    "type": "error",
                    "text": "🌸 Моделька не смогла составить ответ. Попробуй ещё раз nya~ ✨",
                    "etype": "empty",
                }

            return {
                "type": "da",
                "text": text_out,
                "input": usage_in,
                "output": usage_out,
            }

    except Exception as e:
        print(f"{RED} -- openai_generate_text global error: {e}{RESET}")
        return {
            "type": "error",
            "text": f"🌸 Ой, возникла заминка: {e}",
            "etype": "exception",
        }
