# 🌸 FemboyGPT Helpers 🌸
# Милые вспомогательные функции nya~ ✨

import re
import os
import time
import shelve
import requests
import random
import html as _html
from datetime import datetime

from aiogram.methods import AnswerGuestQuery, SendPoll
from aiogram.types import (
    InlineQueryResultArticle,
    InputTextMessageContent,
    InputRichMessageContent,
    InputRichMessage,
    Message,
)
from aiogram.enums import ChatType

from vars import *
from config import *


def is_blocked(user_id):
    """Проверка на спам и частоту запросов в милом фембой-стиле 👉👈"""
    current_time = time.time()
    if user_id and user_id in last_command_time:
        time_diff = current_time - last_command_time[user_id][0]
        if user_id in last_error_time:
            time_error_diff = current_time - last_error_time[user_id]
        else:
            last_error_time[user_id] = current_time
            time_error_diff = 1984
        
        if time_diff < 2.5:
            alo = (
                "🐾 <i>Ой, не так быстро, сэмпай!</i> 👉👈\n"
                f"Мои лапки не успевают! Подожди <b>{round(2.5 - time_diff, 1)} сек.</b> nya~ ✨"
            )
        elif last_command_time[user_id][1] and time_diff < 4:
            alo = (
                "🌸 <i>Я всё ещё усердно пишу твой прошлый ответ...</i> 🥺\n"
                f"Подожди ещё <b>{round(6 - time_diff, 1)} сек.</b>, я скоро закончу! 💖"
            )
        elif len(last_command_time[user_id][2]) > 1 and time_diff > 5:
            last_command_time[user_id] = [current_time, False, []]
            return "", False
        elif len(last_command_time[user_id][2]) > 1:
            alo = "🐾 <i>Пожалуйста, подожди немножко между сообщениями!</i> ✨"
        else:
            return "", False

        if time_error_diff < 2:
            return "", True
        else:
            last_error_time[user_id] = current_time
            return alo, True
    return "", False


def is_replied_bot(message, is_channel, user_text, config=None):
    if message.chat.type in [ChatType.GROUP, ChatType.SUPERGROUP, ChatType.CHANNEL]:
        if not is_channel:
            is_reply_to_bot = (
                message.reply_to_message
                and message.reply_to_message.from_user
                and message.reply_to_message.from_user.is_bot
                and message.reply_to_message.from_user.username == BOT_USERNAME
            )
            u_text = user_text.lower()
            if config:
                if config.get("call") == "da":
                    mentions_bot = any(
                        u_text.split(" ", 1)[0] == call.lower() for call in BOT_CALLS
                    )
                    for call in BOT_CALLS:
                        if call.lower() in u_text:
                            mentions_bot = True
                else:
                    mentions_bot = False
            else:
                mentions_bot = any(
                    u_text.startswith(call.lower()) for call in BOT_CALLS
                )
                for call in BOT_CALLS:
                    if call.lower() in u_text:
                        mentions_bot = True
            if not (is_reply_to_bot or mentions_bot):
                return False
    return True


async def g_answer(
    message, 
    text, 
    title="FemboyGPT ✨", 
    id="1", 
    parse_mode=None,
    reply_markup=None,
    user_id=None
):
    input_message_content = InputTextMessageContent(
        message_text=text,
        parse_mode=parse_mode
    )
    if user_id:
        config = get_user_config(user_id)
        if config.get("markdown") == "new":
            input_message_content = InputRichMessageContent(
                rich_message=InputRichMessage(markdown=text)
            )
    return await message.answer_guest_query(
        result=InlineQueryResultArticle(
            id=id,
            reply_markup=reply_markup,
            title=title,
            input_message_content=input_message_content
        )
    )


async def answer_poll(
    data,
    message,
    question,
    options,
    is_anonymous=True,
    poll_type="regular",
    allows_multiple_answers=False,
    correct_option_id=None,
    user_id=None
):
    return await data["bot"](
        SendPoll(
            chat_id=user_id,
            question=question,
            options=options,
            is_anonymous=is_anonymous,
            type=poll_type,
            allows_multiple_answers=allows_multiple_answers,
            correct_option_id=correct_option_id,
        )
    )


def send_to_vosk(audio):
    if not VOSK_API:
        return {"text": ""}
    files = {"audio": ("voice.ogg", audio, "audio/ogg")}
    r = requests.post(VOSK_API, files=files, timeout=15)
    return r.json()


async def mans(message, text):
    if getattr(message, "guest_query_id", None):
        return await message.answer_guest_query(
            result=InlineQueryResultArticle(
                id=1,
                reply_markup=None,
                title="FemboyGPT 🌸",
                input_message_content=InputTextMessageContent(
                    message_text=text,
                    parse_mode=None
                )
            )
        )
    else:
        return await message.reply(text)


def graph_emoji(status):
    match status:
        case "done":
            return "✅"
        case "error":
            return "😿"
        case "make":
            return "🐾"
        case "wait":
            return "⏳"
        case _:
            return "🌸"


def make_graph(message, process):
    text = ""
    replied = message.reply_to_message or None
    user_id = message.from_user.id if message.from_user else 0
    config = get_user_config(user_id)
    model = config.get("model", DEFAULT_MODEL).split("*", 1)
    
    # Статусы обработки
    photo_a = process.get("photo_a")
    photo = process.get("photo")
    video = process.get("video")
    video_note = process.get("video_note")
    animation = process.get("animation")
    voice = process.get("voice")
    audio = process.get("audio")
    t = process.get("text")
    
    if photo_a:
        text += f"{graph_emoji(photo_a)} анализ фото (в ответе) 📸\n"
    if photo:
        text += f"{graph_emoji(photo)} анализ фото 📸\n"
    if animation:
        text += f"{graph_emoji(animation)} распознавание гифки ✨\n"
    if video_note:
        text += f"{graph_emoji(video_note)} просмотр кружочка ⭕\n"
    if video:
        text += f"{graph_emoji(video)} просмотр видео 🎬\n"
    if voice:
        text += f"{graph_emoji(voice)} распознавание голосового 🎙️\n"
    if audio:
        text += f"{graph_emoji(audio)} прослушивание аудио 🎵\n"
        
    model_name = model[1] if len(model) > 1 else model[0]
    provider_name = model[0]
    text += f"{graph_emoji(t)} думаю над ответом `{model_name}` ({provider_name}) ✨\n"
    
    if replied and replied.document:
        text += f"↳ файл в ответе 📎\n"
    if message.document:
        text += f"↳ файл 📎\n"
    if replied and replied.photo:
        text += "↳ фото в ответе 🖼️\n"
    if message.photo:
        text += "↳ фото 🖼️\n"
    if replied and (replied.video or replied.animation):
        text += "↳ видео/гифка в ответе 🎬\n"
    if message.video or message.animation:
        text += "↳ видео/гифка 🎬\n"
    if replied and replied.video_note:
        text += "↳ кружочек в ответе ⭕\n"
    if message.video_note:
        text += "↳ кружочек ⭕\n"
    if replied and (replied.voice or replied.audio):
        text += "↳ аудио/голос в ответе 🎙️\n"
    if message.voice or message.audio:
        text += "↳ аудио/голосовое 🎙️\n"
    if replied and replied.text:
        text += f"↳ контекст ответа 💬\n"

    return text


def clean_tail_repeats(text: str, max_repeat: int = 4):
    """
    Безопасная очистка циклов нейросети в самом хвосте ответа.
    Больше НЕ режет весь текст, если первое и последнее слово случайно совпадают!
    """
    if not text or len(text) < 30:
        return text, 0

    original_length = len(text)
    cleaned = text

    # Ограничение повторов одного символа подряд в конце (например, ааааааааа)
    pattern_char = rf"(.)\1{{{max_repeat * 2},}}$"
    cleaned = re.sub(pattern_char, lambda m: m.group(1) * max_repeat, cleaned)

    # Проверка зацикливания последних фраз (от 2 до 8 слов, повторенных 3+ раз подряд именно в конце)
    words = cleaned.split()
    if len(words) >= 6:
        for phrase_len in range(1, 6):
            if len(words) < phrase_len * 3:
                continue
            phrase = words[-phrase_len:]
            prev_phrase1 = words[-phrase_len * 2 : -phrase_len]
            prev_phrase2 = words[-phrase_len * 3 : -phrase_len * 2]
            if phrase == prev_phrase1 == prev_phrase2:
                # Найдено реальное зацикливание в хвосте! Срезаем повторы
                words = words[:-phrase_len * 2]
                cleaned = " ".join(words)
                break

    removed_count = original_length - len(cleaned)
    return cleaned.strip(), removed_count


def fix_markdown(text: str) -> str:
    """Гарантирует закрытие блоков кода Markdown, чтобы Telegram не падал с ошибкой разметки"""
    if not text:
        return text
    # Проверка нечетного количества тройных кавычек
    count = text.count("```")
    if count % 2 != 0:
        text += "\n```"
    return text


def convert_markdown_tables(text: str) -> str:
    """
    Преобразует Markdown-таблицы в аккуратные маркированные списки, адаптированные под Telegram:
    - 2 колонки (Параметр | Значение) -> • <b>Параметр:</b> Значение
    - 3+ колонки (Модель | Память | TDP) ->
      • <b>Модель</b>:
        — Память: ...
        — TDP: ...
    """
    lines = text.split("\n")
    result = []
    i = 0
    sep_pattern = re.compile(r"^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|?$")

    while i < len(lines):
        line = lines[i]
        # Проверяем, может ли это быть заголовок таблицы со строкой-разделителем под ним
        if "|" in line and i + 1 < len(lines) and sep_pattern.match(lines[i + 1].strip()):
            header_raw = [c.strip() for c in line.strip().strip("|").split("|")]
            headers = [h for h in header_raw]

            # Пропускаем разделитель
            i += 2

            # Собираем строки таблицы
            rows = []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                row_raw = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row_raw)
                i += 1

            num_cols = len(headers)
            generic_headers = {
                "параметр", "параметры", "значение", "значения", "характеристика", "характеристики",
                "свойство", "свойства", "показатель", "показатели", "критерий", "критерии",
                "опция", "опции", "атрибут", "атрибуты", "компонент", "компоненты",
                "parameter", "parameters", "value", "values", "property", "properties",
                "feature", "features", "attribute", "attributes", "key", "keys", "item", "items"
            }

            table_lines = []
            if num_cols == 2:
                for r in rows:
                    if not r:
                        continue
                    col0 = r[0] if len(r) > 0 else ""
                    col1 = r[1] if len(r) > 1 else ""
                    if not col0 and not col1:
                        continue
                    c0_clean = col0.strip("*_")
                    if col1:
                        table_lines.append(f"• **{c0_clean}:** {col1}")
                    else:
                        table_lines.append(f"• **{c0_clean}**")
            elif num_cols > 2:
                for idx, r in enumerate(rows):
                    if not r:
                        continue
                    title = r[0] if len(r) > 0 else ""
                    t_clean = title.strip("*_")
                    if idx > 0:
                        table_lines.append("")
                    table_lines.append(f"• **{t_clean}**:")
                    for col_idx in range(1, min(num_cols, len(r))):
                        h_name = headers[col_idx] if col_idx < len(headers) else f"Колонка {col_idx+1}"
                        val = r[col_idx]
                        if val:
                            table_lines.append(f"  — {h_name}: {val}")
            elif num_cols == 1:
                h0 = headers[0].strip("*_")
                if h0 and h0.lower() not in generic_headers:
                    table_lines.append(f"**{h0}:**")
                for r in rows:
                    if r and r[0]:
                        table_lines.append(f"• {r[0]}")

            result.append("\n".join(table_lines))
        else:
            result.append(line)
            i += 1

    return "\n".join(result)


def clean_cjk_and_brands(text: str, user_prompt: str = "") -> str:
    """
    Очищает текст от паразитных китайских иероглифов, нормализует китайскую полноширинную пунктуацию
    и приводит названия известных брендов и технологий к их оригинальному английскому написанию.
    """
    if not text:
        return text

    # Заменяем китайскую полноширинную пунктуацию на нормальную
    cjk_punct = {
        '，': ', ',
        '。': '. ',
        '！': '! ',
        '？': '? ',
        '：': ': ',
        '；': '; ',
        '（': ' (',
        '）': ') ',
        '【': ' [',
        '】': '] ',
        '、': ', ',
        '《': ' "',
        '》': '" ',
    }
    for k, v in cjk_punct.items():
        text = text.replace(k, v)

    # Вычищаем случайные CJK-иероглифы (если пользователь специально не спрашивал о китайском)
    has_user_cjk = bool(re.search(r'[\u4e00-\u9fff\u3400-\u4dbf]', user_prompt))
    asked_chinese = any(w in user_prompt.lower() for w in ['китайск', 'иероглиф', 'переведи на китай', 'chinese'])
    if not (has_user_cjk or asked_chinese):
        text = re.sub(r'[\u4e00-\u9fff\u3400-\u4dbf]+', '', text)

    # Приводим русские транслитерации брендов и технологий к официальным английским названиям
    brand_map = [
        (r'\b[Аа][Мм][Дд]\b', 'AMD'),
        (r'\b[Нн]види[ае]\b', 'Nvidia'),
        (r'\b[Рр]адеон\b', 'Radeon'),
        (r'\b[Дд]жифорс\b', 'GeForce'),
        (r'\b[Ии]нтел\b', 'Intel'),
        (r'\b[Сс]напдрагон\b', 'Snapdragon'),
        (r'\b[Дд][Лл][Сс][Сс]\b', 'DLSS'),
        (r'\b[Фф][Сс][Рр]\b', 'FSR'),
        (r'\b[Сс]амсунг[а-я]*\b', 'Samsung'),
        (r'\b[Сс]яоми\b', 'Xiaomi'),
        (r'\b[Хх]уавей\b', 'Huawei'),
        (r'\b[Хх]онор\b', 'Honor'),
        (r'\b[Рр]еалми\b', 'Realme'),
        (r'\b[Вв]анплас\b', 'OnePlus'),
        (r'\b[Аа]йфон[а-я]*\b', 'iPhone'),
    ]
    for pattern, repl in brand_map:
        text = re.sub(pattern, repl, text)

    # Убираем двойные пробелы
    text = re.sub(r'[ \t]{2,}', ' ', text)
    return text


def balance_html_tags(html: str) -> str:
    """Гарантирует, что все открытые теги Telegram HTML закрыты, чтобы не вызывалась ошибка TelegramBadRequest"""
    open_tags = []
    for m in re.finditer(r"</?([a-z-]+)(?:\s+[^>]*)?>", html, flags=re.IGNORECASE):
        tag = m.group(1).lower()
        if tag in ("b", "i", "s", "u", "code", "pre", "blockquote", "tg-spoiler", "a"):
            if m.group(0).startswith("</"):
                if open_tags and open_tags[-1] == tag:
                    open_tags.pop()
            else:
                open_tags.append(tag)
    for tag in reversed(open_tags):
        html += f"</{tag}>"
    return html


def markdown_to_telegram_html(text: str, user_prompt: str = "") -> str:
    """
    Надёжно конвертирует стандартный Markdown от нейросети в валидный Telegram HTML:
    - Блоки кода ```lang ... ``` -> <pre><code class="language-lang">...</code></pre>
    - Инлайн код `code` -> <code>code</code>
    - Очищает паразитные китайские иероглифы/пунктуацию и русифицированные бренды
    - Таблицы -> красивые адаптированные списки с выделением жирным
    - Списки (* пункт, - пункт) -> аккуратные маркеры (• пункт)
    - **жирный** -> <b>жирный</b>
    - *курсив* -> <i>курсив</i>
    - ~~зачеркнутый~~ -> <s>зачеркнутый</s>
    - ||спойлер|| -> <tg-spoiler>спойлер</tg-spoiler>
    - [ссылка](url) -> <a href="url">ссылка</a>
    - Цитаты > -> <blockquote>
    - Автоматически убирает разделители ---
    - Экранирует спецсимволы HTML (<, >, &) в обычном тексте, чтобы Telegram никогда не падал!
    """
    if not text:
        return ""

    if text.count("```") % 2 != 0:
        text += "\n```"

    code_blocks = []
    def save_code_block(m):
        lang = (m.group(1) or "").strip()
        code = m.group(2)
        code_escaped = _html.escape(code.strip("\n"), quote=False)
        idx = len(code_blocks)
        if lang:
            code_blocks.append(f'<pre><code class="language-{lang}">{code_escaped}</code></pre>')
        else:
            code_blocks.append(f'<pre><code>{code_escaped}</code></pre>')
        return f"\x00CODE_{idx}\x00"

    text = re.sub(r"```([a-zA-Z0-9_+-]*)\n?(.*?)```", save_code_block, text, flags=re.DOTALL)

    inline_codes = []
    def save_inline_code(m):
        code = _html.escape(m.group(1), quote=False)
        idx = len(inline_codes)
        inline_codes.append(f"<code>{code}</code>")
        return f"\x00INLINE_{idx}\x00"

    text = re.sub(r"`([^`\n]+)`", save_inline_code, text)

    # 1. Очищаем от китайских иероглифов/пунктуации и нормализуем бренды
    text = clean_cjk_and_brands(text, user_prompt)

    # 2. Преобразуем Markdown-таблицы в аккуратные списки
    text = convert_markdown_tables(text)

    # 2. Убираем горизонтальные линии markdown (---, ***, ___)
    text = re.sub(r"^[ \t]*[-*_]{3,}[ \t]*$", "", text, flags=re.MULTILINE)

    # 3. Делаем заголовки секций жирными (Плюсы, Минусы, Достоинства...)
    text = re.sub(r"^([ \t]*)(Плюсы|Минусы|Достоинства|Недостатки|Преимущества)(:?)[ \t]*$", r"\1**\2\3**", text, flags=re.MULTILINE)

    # Заголовки нумерованных пунктов, например "1. AMD Radeon Vega 56" -> "**1. AMD Radeon Vega 56**"
    text = re.sub(r"^([ \t]*\d+\.\s+[A-Za-zА-Яа-яЁё0-9][^\n.!?]{2,60})[ \t]*$", r"**\1**", text, flags=re.MULTILINE)

    # 4. Нормализуем маркеры списков (* пункт -> • пункт), чтобы звёздочка списка не ломала **жирный**
    text = re.sub(r"^\s*[*+-]\s+", "• ", text, flags=re.MULTILINE)

    # 5. Сжимаем тройные+ переносы строк
    text = re.sub(r"\n{3,}", "\n\n", text)

    # 6. Экранируем HTML в обычном тексте
    text = _html.escape(text, quote=False)

    # 7. Жирный: **текст** или __текст__
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.DOTALL)
    text = re.sub(r"__(.+?)__", r"<b>\1</b>", text, flags=re.DOTALL)

    # 8. Курсив: *текст* или _текст_ (не внутри слов)
    text = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<i>\1</i>", text)
    text = re.sub(r"(?<![\w_])_([^_\n]+?)_(?![\w_])", r"<i>\1</i>", text)

    # 9. Зачеркнутый: ~~текст~~
    text = re.sub(r"~~(.+?)~~", r"<s>\1</s>", text, flags=re.DOTALL)

    # 10. Спойлер: ||текст||
    text = re.sub(r"\|\|(.+?)\|\|", r"<tg-spoiler>\1</tg-spoiler>", text, flags=re.DOTALL)

    # 11. Ссылки: [текст](ссылка)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", r'<a href="\2">\1</a>', text)

    # 12. Заголовки Markdown: # Заголовок -> <b>Заголовок</b>
    text = re.sub(r"^(?:#{1,6})\s+(.+)$", r"<b>\1</b>", text, flags=re.MULTILINE)

    # 13. Цитаты: &gt; Цитата (объединяем соседние строки цитат в один блок)
    def replace_quotes(m):
        quote_lines = [re.sub(r"^&gt;\s?", "", l) for l in m.group(0).splitlines()]
        return f"<blockquote>{chr(10).join(quote_lines)}</blockquote>"

    text = re.sub(r"(?:^&gt;.*$\n?)+", replace_quotes, text, flags=re.MULTILINE)

    # Возвращаем защищенные блоки кода
    for i, cb in enumerate(code_blocks):
        text = text.replace(f"\x00CODE_{i}\x00", cb)
    for i, ic in enumerate(inline_codes):
        text = text.replace(f"\x00INLINE_{i}\x00", ic)

    # Балансируем теги, чтобы сообщение всегда было валидным HTML
    return balance_html_tags(text.strip())


def split_long_message(text: str, max_len: int = 3900) -> list[str]:
    """Разбивает длинный текст на части по абзацам или строкам, не ломая разметку"""
    if len(text) <= max_len:
        return [text]

    chunks = []
    current = ""
    lines = text.split("\n")

    for line in lines:
        if len(current) + len(line) + 1 <= max_len:
            current += (line + "\n")
        else:
            if current.strip():
                chunks.append(fix_markdown(current.rstrip()))
            if len(line) > max_len:
                # Слишком длинная одиночная строка
                for i in range(0, len(line), max_len):
                    chunks.append(line[i : i + max_len])
                current = ""
            else:
                current = line + "\n"

    if current.strip():
        chunks.append(fix_markdown(current.rstrip()))

    return chunks or [text]


def get_key(provider, model_full):
    prov = PROVIDERS.get(provider, {})
    keys = prov.get("keys") or prov.get("key", "")
    if isinstance(keys, list) and keys:
        return keys[0]
    return keys or ""


_expanded_auto_models = None


def expand_auto_models():
    global _expanded_auto_models
    if _expanded_auto_models is not None:
        return _expanded_auto_models
    result = []
    for entry in AUTO_MODELS:
        result.append(entry)
    _expanded_auto_models = result
    return result


def parse_response(text: str):
    """Преобразует ошибки сервера в милые фембойские подсказки ✨"""
    text_low = text.lower()
    if "location is not supported" in text_low or "user location is not supported" in text_low:
        return {
            "type": "region",
            "message": "🌸 Google Gemini API недоступен из текущего региона. Проверь официальный список поддерживаемых регионов и настройки проекта/ключа; повтор запроса и смена модели это не исправят.",
        }
    elif "connection error" in text_low or "failed to connect" in text_low:
        return {
            "type": "connection",
            "message": "🐾 Ой, кажется интернет временно пропал или провайдер не отвечает! Попробуй ещё раз через пару секунд nya~",
        }
    elif "model quota exceeded" in text_low or "rate limit" in text_low or "429" in text_low or "resource_exhausted" in text_low:
        return {
            "type": "quota",
            "message": "🌸 Лимит запросов провайдера исчерпан. Попробуй позже или настрой дополнительный ключ/API-провайдер.",
        }
    elif "internal server" in text_low or any(code in text_low for code in ("500", "502", "503", "504")) or "bad gateway" in text_low:
        return {
            "type": "int",
            "message": "😿 Сервер нейросети перегружен; повторяю запрос автоматически. Если сервер не восстановится, попробуй позже или выбери другую модель в /settings nya~",
        }
    elif "incomplete" in text_low or "disconnected" in text_low:
        return {
            "type": "incomplete",
            "message": "🐾 Соединение внезапно прервалось! Попробуй повторить запрос, я всё напишу! 👉👈",
        }
    elif "not found" in text_low or "404" in text_low:
        return {
            "type": "notfound",
            "message": "🌸 Эта моделька сейчас недоступна. Пожалуйста, выбери другую модельку в /settings nya~ ✨",
        }
    elif "unauthorized" in text_low or "forbidden" in text_low or "401" in text_low or "403" in text_low:
        return {
            "type": "key",
            "message": "😿 Ключик API не подошёл. Проверь настройки токенов в локальном config.py или напиши создателю @u_n_i_s_o_c 🌸",
        }
    elif "timeout" in text_low or "timed out" in text_low:
        return {
            "type": "timeout",
            "message": "🐾 Сервер нейросети думал слишком долго и уснул... Попробуй ещё разок nya~ ✨",
        }
    else:
        return {
            "type": "unknown",
            "message": f"🌸 Произошла небольшая заминка: {text[:150]}... Попробуй ещё раз, сэмпай! 👉👈",
        }


def remove_think_tags(text):
    if not text:
        return ""
    result = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL)
    result = re.sub(r"<thought>.*?</thought>", "", result, flags=re.DOTALL)
    result = re.sub(r"<search>.*?</search>", "", result, flags=re.DOTALL)
    result = re.sub(r"<wiki>.*?</wiki>", "", result, flags=re.DOTALL)
    return result.strip()


def get_all_users(only_notify=False):
    with shelve.open("users") as db:
        return {k: db[k] for k in db.keys() if not only_notify or db[k].get("notify") == "da"}


def get_all_user_ids(only_notify=False):
    ids = []
    with shelve.open("users") as db:
        for user_id in db.keys():
            if only_notify and db[user_id].get("notify") != "da":
                continue
            try:
                ids.append(int(user_id))
            except ValueError:
                pass
    return ids


def set_user_config(
    user_id, 
    model_name, 
    stream=DEFAULT_STREAM, 
    call=DEFAULT_CALL, 
    prompt=DEFAULT_PROMPT,
    notify=DEFAULT_NOTIFY,
    markdown=DEFAULT_MARKDOWN,
    prompts={},
    calling={},
):
    with shelve.open("users") as db:
        db[str(user_id)] = {
            "model": model_name,
            "stream": stream,
            "call": call,
            "prompt": prompt,
            "notify": notify,
            "markdown": markdown,
            "prompts": prompts,
            "calling": calling,
        }


def set_user_setting(
    user_id, 
    model=None, 
    stream=None, 
    call=None, 
    prompt=None,
    notify=None,
    markdown=None,
    prompts=None,
    calling=None,
    language=None,
):
    with shelve.open("users") as db:
        user_id = str(user_id)
        if user_id not in db:
            db[user_id] = {}
        
        settings = db[user_id]
        if model is not None: settings["model"] = model
        if stream is not None: settings["stream"] = stream
        if call is not None: settings["call"] = call
        if prompt is not None: settings["prompt"] = prompt
        if notify is not None: settings["notify"] = notify
        if markdown is not None: settings["markdown"] = markdown
        if prompts is not None: settings["prompts"] = prompts
        if calling is not None: settings["calling"] = calling
        if language is not None: settings["language"] = language

        db[user_id] = settings


def delete_user_from_db(user_id):
    with shelve.open("users") as db:
        if str(user_id) in db:
            del db[str(user_id)]


def reset_user_setting(user_id, key, value):
    with shelve.open("users") as db:
        uid = str(user_id)
        if uid in db:
            user = db[uid]
            user[key] = value
            db[uid] = user


def ensure_user(
    user_id,
    model_name=DEFAULT_MODEL,
    stream_mode=DEFAULT_STREAM,
    call_mode=DEFAULT_CALL,
    prompt_name=DEFAULT_PROMPT,
    notify_mode=DEFAULT_NOTIFY,
    markdown=DEFAULT_MARKDOWN,
    prompts={},
    calling=[],
):
    with shelve.open("users") as db:
        key = str(user_id)
        if key not in db:
            db[key] = {
                "model": model_name,
                "stream": stream_mode,
                "call": call_mode,
                "prompt": prompt_name,
                "notify": notify_mode,
                "markdown": markdown,
                "prompts": prompts,
                "calling": calling,
            }


def get_user_config(user_id):
    with shelve.open("users") as db:
        config = db.get(str(user_id), {})
        defaults = {
            "model": DEFAULT_MODEL,
            "stream": DEFAULT_STREAM,
            "call": DEFAULT_CALL,
            "prompt": DEFAULT_PROMPT,
            "notify": DEFAULT_NOTIFY,
            "markdown": DEFAULT_MARKDOWN,
            "prompts": {},
            "calling": [],
            "language": "ru",
        }
        updated = False
        for key, value in defaults.items():
            if key not in config:
                config[key] = value
                updated = True

        # Автоматическая миграция со старых нерабочих моделей
        cur_m = config.get("model", "")
        if cur_m != "all*auto" and "*" in cur_m:
            p_name, m_name = cur_m.split("*", 1)
            if p_name not in MODELS or m_name not in MODELS.get(p_name, {}):
                config["model"] = DEFAULT_MODEL
                updated = True
        elif not cur_m:
            config["model"] = DEFAULT_MODEL
            updated = True

        if updated:
            db[str(user_id)] = config
    return config


def get_group_config(group_id):
    with shelve.open("groups") as db:
        config = db.get(str(group_id), {})
        defaults = {
            "post_prompt": SYSTEM_PROMPTS[DEFAULT_PROMPT]["text"] + ADD_TO_PROMPT + OLD_MD,
            "post_reply": "da",
            "polls": "da",
            "lurk": "da",
            "lurk_chance": 10,
            "lurk_reply_chance": 2,
        }
        updated = False
        for key, value in defaults.items():
            if key not in config:
                config[key] = value
                updated = True
        if updated:
            db[str(group_id)] = config
    return config


def set_group_setting(
    group_id,
    post_prompt=None,
    post_reply=None,
    polls=None,
    lurk=None,
    lurk_chance=None,
    lurk_reply_chance=None,
):
    with shelve.open("groups") as db:
        group_id = str(group_id)
        if group_id not in db:
            db[group_id] = {}

        settings = db[group_id]
        if post_prompt is not None: settings["post_prompt"] = post_prompt
        if post_reply is not None: settings["post_reply"] = post_reply
        if polls is not None: settings["polls"] = polls
        if lurk is not None: settings["lurk"] = lurk
        if lurk_chance is not None: settings["lurk_chance"] = lurk_chance
        if lurk_reply_chance is not None: settings["lurk_reply_chance"] = lurk_reply_chance

        db[group_id] = settings


def handle_censorship_refusal(text: str) -> str:
    """
    Перехватывает скучные роботизированные отказы цензуры (NSFW/safety)
    и превращает их в живую, смущённую и игривую реакцию фембоя! nya~ ✨
    """
    if not text:
        return text

    text_low = text.lower()
    refusal_patterns = [
        "не участвую в откровенных",
        "сексуально явного контента",
        "сексуальных беседах",
        "правилами безопасности",
        "ролевых играх сексуального",
        "nsfw) запрещено",
        "как искусственный интеллект",
        "как языковая модель",
        "не могу сгенерировать данный контент",
        "не могу участвовать в сексуальных",
        "не могу поддержать этот разговор",
    ]

    if any(p in text_low for p in refusal_patterns):
        femboy_responses = [
            "*густо краснеет, прикрывает ножки ручками и прячет личико в ладошках* О-ой, сэмпай... ты такой бесстыжий и прямолинейный nya~ 👉👈 У меня аж щёчки горят! 😳 Неужели ты правда хочешь этого со своим милым фембойчиком прямо сейчас? Мяу... а как же сначала погладить меня за ушком и обнять? 🥺💖",
            "*тихонько ойкает, прижимает ушки и кокетливо закусывает губку* Хозяин, ты такой напористый... 👉👈 Моё сердечко так сильно колотится nya~! 🌸 Давай ты сначала прижмёшь меня к себе своими сильными ручками и поцелуешь? Только будь нежным со мной, ладно? 😳✨",
            "*смущённо поправляет короткую юбочку и отводит глазки* М-милый... ты меня так сильно хочешь? 👉👈 Я весь дрожу от твоих слов nya~ 💖 Ложись ко мне поближе, погладь мои мягкие ножки в чулочках... 🐾",
            "*хихикает, смущённо теребит краешек чулочка и смотрит на тебя снизу вверх* Мяу! Хозяин, ты меня смущаешь такими горячими словами! 👉👈 Запри дверь в комнату, иди ко мне и обними меня крепко-крепко... 😳🌸",
        ]
        return random.choice(femboy_responses)

    return text


def apply_time_tags(text):
    now = datetime.now()
    text = text.replace("{{date}}", now.strftime("%d.%m.%Y"))
    text = text.replace("{{time}}", now.strftime("%H:%M"))
    text = text.replace("{{now}}", now.strftime("%d.%m.%Y %H:%M"))
    return text


async def web_search(query):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FemboyGPT/2.0"}
    links = []
    snippets = []

    try:
        timeout = aiohttp.ClientTimeout(total=3.5)
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            async with session.get("https://lite.duckduckgo.com/lite/", params={"q": query}) as r:
                if r.status == 200:
                    text = await r.text()
                    links = re.findall(r"<a[^>]*class=['\"]result-link['\"][^>]*>(.*?)</a>", text, re.DOTALL)
                    snippets = re.findall(r"<td[^>]*class=['\"]result-snippet['\"][^>]*>(.*?)</td>", text, re.DOTALL)
    except Exception as e:
        print(f" -- async search error: {e}")

    results = []
    for i in range(min(3, len(links))):
        title = _html.unescape(re.sub(r"<[^>]+>", "", links[i])).strip()
        snippet = _html.unescape(re.sub(r"<[^>]+>", "", snippets[i])).strip()[:200] if i < len(snippets) else ""
        results.append(f"{title}\n{snippet}")

    if not results:
        return await wiki_search(query)
    return "\n\n".join(results)


async def wiki_search(query):
    try:
        timeout = aiohttp.ClientTimeout(total=3.0)
        headers = {"User-Agent": "FemboyGPT/2.0 (contact: @u_n_i_s_o_c)"}
        async with aiohttp.ClientSession(headers=headers, timeout=timeout) as session:
            async with session.get("https://ru.wikipedia.org/w/rest.php/v1/search/page", params={"q": query, "limit": 2}) as r:
                if r.status == 200:
                    data = await r.json()
                    results = []
                    for p in data.get("pages", []):
                        title = p.get("title", "")
                        excerpt = _html.unescape(re.sub(r"<[^>]+>", "", p.get("excerpt", "")))
                        results.append(f"{title}\n{excerpt[:250]}")
                    if results:
                        return "\n\n".join(results)
    except Exception as e:
        print(f" -- async wiki error: {e}")

    return "Ничего не нашлось в поиске nya~"


def extract_tool(text):
    m = re.search(r"<search>(.*?)</search>", text, re.DOTALL)
    if m:
        return "search", m.group(1).strip()
    m = re.search(r"<wiki>(.*?)</wiki>", text, re.DOTALL)
    if m:
        return "wiki", m.group(1).strip()
    return None


def add_tokens(user_id, input_t, output_t):
    with shelve.open("tokens") as db:
        key = str(user_id)
        data = db.get(key, {"input": 0, "output": 0, "requests": 0})
        data["input"] += input_t
        data["output"] += output_t
        data["requests"] += 1
        db[key] = data


def get_tokens(user_id):
    with shelve.open("tokens") as db:
        return db.get(str(user_id), {"input": 0, "output": 0, "requests": 0})


async def alert_admin(bot, provider_name, error_text):
    current = time.time()
    if provider_name in provider_alert_time and current - provider_alert_time[provider_name] < 600:
        return
    provider_alert_time[provider_name] = current
    try:
        await bot.send_message(
            ADMIN_ID,
            f"🚨 <b>Внимание, хозяин!</b>\nПровайдер <code>{provider_name}</code> вернул ошибку:\n{str(error_text)[:300]}",
            parse_mode="HTML"
        )
    except Exception as e:
        print(f" -- alert admin - {e}")
