# 🌸 FemboyGPT AI Engine 🌸
# Модуль для общения с нейросеточками nya~ ✨

import aiohttp
import asyncio
import json
import re
import socket
import gconfig

try:
    from config import API_MAX_RETRIES, GEMINI_API_KEYS, GROQ_API_KEYS, MAX_TOKENS, PROVIDERS, PROXY
except Exception:
    gconfig.copy_config()
    from config import API_MAX_RETRIES, GEMINI_API_KEYS, GROQ_API_KEYS, MAX_TOKENS, PROVIDERS
    try:
        from config import PROXY
    except Exception:
        PROXY = ""

def retry_delay(attempt: int, retry_after: str | None = None) -> float:
    """Bounded exponential backoff for temporary provider/server failures."""
    if retry_after:
        try:
            return min(max(float(retry_after), 1.0), 30.0)
        except ValueError:
            pass
    return min(2 ** (attempt - 1), 30)


def parse_error_body(status: int, body: str) -> str:
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return f"{status} {err.get('message') or err.get('status') or err}"
            if err:
                return f"{status} {err}"
            return f"{status} {data.get('message') or body[:200]}"
        return f"{status} {body[:200]}"
    except Exception:
        pass
    clean = re.sub(r"<[^>]+>", " ", body).strip()
    return f"{status} {clean[:200]}"


dead_gemini_keys = set()
exhausted_gemini_keys = set()
current_gemini_index = 0

dead_groq_keys = set()
exhausted_groq_keys = set()
current_groq_index = 0


def get_working_key(custom_key=None):
    """Возвращает рабочий ключ Gemini из пула с авто-ротацией"""
    global current_gemini_index
    keys = [k for k in (GEMINI_API_KEYS or []) if k not in dead_gemini_keys]
    if not keys:
        return custom_key if (custom_key and custom_key not in dead_gemini_keys) else None

    # Если передан валидный custom_key, который ещё не в exhausted
    if custom_key and custom_key not in exhausted_gemini_keys and custom_key not in dead_gemini_keys:
        return custom_key

    # Ищем следующий рабочий ключ в списке
    for _ in range(len(keys)):
        if current_gemini_index >= len(keys):
            current_gemini_index = 0
        key = keys[current_gemini_index]
        current_gemini_index = (current_gemini_index + 1) % len(keys)
        if key not in exhausted_gemini_keys:
            return key

    return None


def get_working_groq_key(custom_key=None):
    """Возвращает рабочий ключ Groq из пула с авто-ротацией"""
    global current_groq_index
    keys = [k for k in (GROQ_API_KEYS or []) if k not in dead_groq_keys]
    if not keys:
        return custom_key if (custom_key and custom_key not in dead_groq_keys) else None

    # Если передан валидный custom_key, который ещё не в exhausted
    if custom_key and custom_key not in exhausted_groq_keys and custom_key not in dead_groq_keys:
        return custom_key

    # Ищем следующий рабочий ключ в списке
    for _ in range(len(keys)):
        if current_groq_index >= len(keys):
            current_groq_index = 0
        key = keys[current_groq_index]
        current_groq_index = (current_groq_index + 1) % len(keys)
        if key not in exhausted_groq_keys:
            return key

    return None


async def make_request(url, headers, payload, max_retries=None, stream=False, api_key=None):
    is_gemini = "googleapis" in url or "v1beta" in url
    is_groq = "groq.com" in url

    if is_gemini:
        active_keys = [k for k in (GEMINI_API_KEYS or []) if k not in dead_gemini_keys]
        keys_pool = active_keys or ([api_key] if api_key else [])
    elif is_groq:
        active_keys = [k for k in (GROQ_API_KEYS or []) if k not in dead_groq_keys]
        keys_pool = active_keys or ([api_key] if api_key else [])
    else:
        keys_pool = [api_key] if api_key else []

    # Cooldown действует до следующего запроса, но исчерпание пула не приводит
    # к повтору уже отклонённых ключей в рамках одного и того же запроса.
    if is_gemini and active_keys and all(k in exhausted_gemini_keys for k in active_keys):
        exhausted_gemini_keys.clear()
    elif is_groq and active_keys and all(k in exhausted_groq_keys for k in active_keys):
        exhausted_groq_keys.clear()
    
    if max_retries is None:
        max_retries = API_MAX_RETRIES

    # Некоторые медиа и длинные ответы обрабатываются дольше обычного текста.
    if is_gemini:
        request_timeout = aiohttp.ClientTimeout(total=120, connect=15, sock_read=105)
    else:
        request_timeout = aiohttp.ClientTimeout(total=90, connect=15, sock_read=75)
    last_error = None

    for attempt in range(1, max_retries + 1):
        if is_gemini:
            current_api_key = get_working_key(api_key if attempt == 1 else None)
            if not current_api_key:
                raise Exception(last_error or "Все API-ключи Gemini временно исчерпаны или недоступны nya~")
        elif is_groq:
            current_api_key = get_working_groq_key(api_key if attempt == 1 else None)
            if not current_api_key:
                raise Exception(last_error or "Все API-ключи Groq временно исчерпаны или недоступны nya~")
        else:
            current_api_key = api_key

        req_headers = dict(headers)
        if is_gemini:
            req_headers["x-goog-api-key"] = current_api_key
            req_headers.pop("Authorization", None)
        elif current_api_key:
            req_headers["Authorization"] = f"Bearer {current_api_key}"

        conn = None
        proxy_url = globals().get("PROXY", "")
        if proxy_url:
            try:
                from aiohttp_socks import ProxyConnector
                conn = ProxyConnector.from_url(proxy_url)
            except Exception:
                conn = None
        if not conn:
            conn = aiohttp.TCPConnector(family=socket.AF_INET)

        try:
            async with aiohttp.ClientSession(connector=conn, headers=req_headers, timeout=request_timeout) as session:
                async with session.post(url, json=payload) as response:
                    # 429 - Quota / Rate limit
                    if response.status == 429:
                        print("🐾 [429] API-ключ достиг лимита; пробую следующий ключ.")
                        if is_gemini and current_api_key:
                            exhausted_gemini_keys.add(current_api_key)
                        elif is_groq and current_api_key:
                            exhausted_groq_keys.add(current_api_key)
                        last_error = "429 Quota Exceeded"
                        await asyncio.sleep(0.1)
                        continue

                    # 401 - Invalid key / Disabled account
                    if response.status == 401:
                        print("😿 [401] API-ключ недействителен; исключаю его из пула.")
                        if is_gemini and current_api_key:
                            dead_gemini_keys.add(current_api_key)
                        elif is_groq and current_api_key:
                            dead_groq_keys.add(current_api_key)
                        last_error = "401 Unauthorized"
                        await asyncio.sleep(0.1)
                        continue

                    # 404 - Model not found for this account/project
                    if response.status == 404:
                        error_body = await response.text()
                        print(f"😿 [404] Модель недоступна: {error_body[:120]}")
                        last_error = f"404 Not Found: {error_body[:100]}"
                        raise Exception(last_error)

                    # Temporary server failures are retried with the same key.
                    if response.status in (408, 425, 500, 502, 503, 504):
                        error_body = await response.text()
                        last_error = f"Ошибка {response.status}: {error_body[:300]}"
                        if attempt < max_retries:
                            delay = retry_delay(attempt, response.headers.get("Retry-After"))
                            print(f"💤 [{response.status}] Временный сбой сервера; повтор {attempt + 1}/{max_retries} через {delay:g} сек.")
                            await asyncio.sleep(delay)
                            continue
                        raise Exception(last_error)

                    if response.status != 200:
                        error_body = await response.text()
                        last_error = f"Ошибка {response.status}: {error_body}"
                        raise Exception(last_error)

                    if stream:
                        async for line in response.content:
                            decoded_line = line.decode('utf-8', errors='ignore')
                            if decoded_line.strip():
                                yield decoded_line
                    else:
                        response_text = await response.text()
                        yield response_text
                    return

        except (aiohttp.ClientError, asyncio.TimeoutError) as ce:
            print(f"🐾 [Сетевая ошибка/таймаут]: {ce}")
            if is_gemini and current_api_key:
                exhausted_gemini_keys.add(current_api_key)
            elif is_groq and current_api_key:
                exhausted_groq_keys.add(current_api_key)
            last_error = str(ce) or "Network Timeout"
            # Retry transient network failures using the same configured budget.
            if attempt < max_retries:
                print(f"💤 Сетевой сбой; повтор {attempt + 1}/{max_retries} через {retry_delay(attempt):g} сек.")
                await asyncio.sleep(retry_delay(attempt))
                continue

    # Если все попытки завершились без успешного ответа
    raise Exception(last_error or "Сервер нейросети временно не отвечает. Попробуй ещё разок nya~ ✨")


def _make_connector():
    proxy_url = globals().get("PROXY", "")
    if proxy_url:
        try:
            from aiohttp_socks import ProxyConnector
            return ProxyConnector.from_url(proxy_url)
        except Exception:
            pass
    return aiohttp.TCPConnector(family=socket.AF_INET)


async def upload_gemini_file(file_bytes: bytes, mime_type: str, api_key: str) -> dict:
    """Upload media through Gemini Files API (required for video input)."""
    active_keys = [k for k in (GEMINI_API_KEYS or []) if k not in dead_gemini_keys]
    if active_keys and all(k in exhausted_gemini_keys for k in active_keys):
        exhausted_gemini_keys.clear()
    key = get_working_key(api_key)
    if not key:
        raise Exception("Нет доступного ключа Gemini для загрузки медиа")

    timeout = aiohttp.ClientTimeout(total=240, connect=20, sock_read=210)
    headers = {
        "x-goog-api-key": key,
        "X-Goog-Upload-Protocol": "resumable",
        "X-Goog-Upload-Command": "start",
        "X-Goog-Upload-Header-Content-Length": str(len(file_bytes)),
        "X-Goog-Upload-Header-Content-Type": mime_type,
        "Content-Type": "application/json",
    }
    connector = _make_connector()
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        async with session.post(
            "https://generativelanguage.googleapis.com/upload/v1beta/files",
            headers=headers,
            json={"file": {"display_name": "femboygpt-media"}},
        ) as response:
            if response.status not in (200, 201):
                raise Exception(f"Gemini media upload init: {parse_error_body(response.status, await response.text())}")
            upload_url = response.headers.get("x-goog-upload-url")
            if not upload_url:
                raise Exception("Gemini media upload did not return an upload URL")

        upload_headers = {
            "X-Goog-Upload-Offset": "0",
            "X-Goog-Upload-Command": "upload, finalize",
            "Content-Length": str(len(file_bytes)),
        }
        async with session.post(upload_url, headers=upload_headers, data=file_bytes) as response:
            if response.status not in (200, 201):
                raise Exception(f"Gemini media upload: {parse_error_body(response.status, await response.text())}")
            result = await response.json(content_type=None)

        file_info = result.get("file", result)
        name = file_info.get("name")
        if not name or not file_info.get("uri"):
            raise Exception("Gemini media upload returned incomplete file metadata")

        deadline = asyncio.get_running_loop().time() + 180
        while file_info.get("state") == "PROCESSING":
            if asyncio.get_running_loop().time() >= deadline:
                raise Exception("Gemini media processing timed out")
            await asyncio.sleep(2)
            async with session.get(
                f"https://generativelanguage.googleapis.com/v1beta/{name}",
                headers={"x-goog-api-key": key},
            ) as response:
                if response.status != 200:
                    raise Exception(f"Gemini media status: {parse_error_body(response.status, await response.text())}")
                file_info = await response.json(content_type=None)

        if file_info.get("state") == "FAILED":
            raise Exception("Gemini failed to process the uploaded media")
        return {"name": name, "uri": file_info["uri"], "mime_type": file_info.get("mimeType", mime_type), "api_key": key}


async def delete_gemini_file(file_info: dict):
    """Best-effort cleanup of a temporary Gemini upload."""
    if not file_info or not file_info.get("name") or not file_info.get("api_key"):
        return
    timeout = aiohttp.ClientTimeout(total=15, connect=5, sock_read=10)
    try:
        async with aiohttp.ClientSession(connector=_make_connector(), timeout=timeout) as session:
            async with session.delete(
                f"https://generativelanguage.googleapis.com/v1beta/{file_info['name']}",
                headers={"x-goog-api-key": file_info["api_key"]},
            ):
                pass
    except Exception:
        pass


async def completions(url, api_key, model, messages, stream=False, max_tokens=MAX_TOKENS, extra=None):
    headers = {"Content-Type": "application/json"}
    is_gemini = "googleapis" in url or "v1beta" in url

    # =========================================================
    # ВЕТКА 1: Google Gemini API (v1beta native)
    # =========================================================
    if is_gemini:
        gemini_contents = []
        system_instruction = None
        uploaded_files = []

        for msg in messages:
            role = msg.get("role", "user")
            if role == "system":
                sys_text = msg.get("content", "")
                if isinstance(sys_text, list):
                    sys_text = " ".join(p.get("text", "") for p in sys_text if isinstance(p, dict))
                system_instruction = {"parts": [{"text": str(sys_text)}]}
                continue

            target_role = "user" if role in ["user", "system"] else "model"
            parts = []
            raw_content = msg.get("content", "")

            if isinstance(raw_content, str):
                if raw_content.strip():
                    parts.append({"text": raw_content})
            elif isinstance(raw_content, list):
                for part in raw_content:
                    if not isinstance(part, dict):
                        continue
                    p_type = part.get("type")
                    if p_type == "text":
                        parts.append({"text": part.get("text", "")})
                    elif p_type == "image_url":
                        url_data = part.get("image_url", {}).get("url", "")
                        if "," in url_data:
                            mime_header, b64_data = url_data.split(",", 1)
                            mime_type = mime_header.split(":")[1].split(";")[0]
                            parts.append({"inline_data": {"mime_type": mime_type, "data": b64_data}})
                    elif p_type == "media":
                        media_dict = part.get("media", {})
                        mime_type = media_dict.get("mime_type", "image/jpeg")
                        b64_data = media_dict.get("data", "")
                        if mime_type.startswith("video/"):
                            import base64
                            try:
                                uploaded = await upload_gemini_file(base64.b64decode(b64_data), mime_type, api_key)
                            except Exception:
                                for previous_upload in uploaded_files:
                                    await delete_gemini_file(previous_upload)
                                raise
                            uploaded_files.append(uploaded)
                            parts.append({"file_data": {"mime_type": uploaded["mime_type"], "file_uri": uploaded["uri"]}})
                        else:
                            parts.append({"inline_data": {"mime_type": mime_type, "data": b64_data}})

            if parts:
                gemini_contents.append({"role": target_role, "parts": parts})

        if not gemini_contents:
            gemini_contents.append({"role": "user", "parts": [{"text": "привет!"}]})

        payload = {
            "contents": gemini_contents,
            "generationConfig": {
                "maxOutputTokens": max_tokens,
                "temperature": 0.8,
            }
        }

        if system_instruction:
            payload["systemInstruction"] = system_instruction

        if extra and "safetySettings" in extra:
            payload["safetySettings"] = extra["safetySettings"]

        base_url = re.split(r'/v1beta|/v1|/openai|/chat', url)[0].rstrip("/")
        clean_model = model.replace("models/", "")

        if stream:
            req_url = f"{base_url}/v1beta/models/{clean_model}:streamGenerateContent?alt=sse"
        else:
            req_url = f"{base_url}/v1beta/models/{clean_model}:generateContent"

        try:
            async for data in make_request(req_url, headers, payload, stream=stream, api_key=api_key):
                if stream:
                    if data.startswith("data: "):
                        data = data[6:]
                    if data.strip() == "[DONE]":
                        continue
                try:
                    chunk = json.loads(data)
                    text = ""
                    finish_reason = "stop"

                    if "candidates" in chunk and chunk["candidates"]:
                        cand = chunk["candidates"][0]
                        if "content" in cand and "parts" in cand["content"]:
                            text = "".join(p.get("text", "") for p in cand["content"]["parts"] if "text" in p)

                        fr = cand.get("finishReason")
                        if fr == "SAFETY":
                            finish_reason = "content_filter: PROHIBITED_CONTENT"
                        elif fr == "MAX_TOKENS":
                            finish_reason = "length"

                    usage = {}
                    if "usageMetadata" in chunk:
                        u = chunk["usageMetadata"]
                        usage = {
                            "prompt_tokens": u.get("promptTokenCount", 0),
                            "completion_tokens": u.get("candidatesTokenCount", 0),
                            "total_tokens": u.get("totalTokenCount", 0),
                        }

                    if stream:
                        res = {"choices": [{"delta": {"content": text}, "finish_reason": finish_reason}]}
                        if usage:
                            res["usage"] = usage
                        yield res
                    else:
                        res = {"choices": [{"message": {"content": text}, "finish_reason": finish_reason}]}
                        if usage:
                            res["usage"] = usage
                        yield res
                except Exception:
                    yield data
        finally:
            for uploaded in uploaded_files:
                await delete_gemini_file(uploaded)

    # =========================================================
    # ВЕТКА 2: Стандартные OpenAI-совместимые API (Groq, Ollama и др.)
    # =========================================================
    else:
        openai_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if isinstance(content, list):
                parts = []
                for p in content:
                    if not isinstance(p, dict):
                        continue
                    p_type = p.get("type")
                    if p_type == "text":
                        parts.append({"type": "text", "text": str(p.get("text", ""))})
                    elif p_type == "image_url":
                        parts.append(p)
                    elif p_type == "media":
                        media_dict = p.get("media", {})
                        m_type = media_dict.get("mime_type", "image/jpeg")
                        b64_data = media_dict.get("data", "")
                        # Для GIF извлекаем первый кадр и конвертируем в JPEG через Pillow
                        if "gif" in m_type:
                            try:
                                import io, base64
                                from PIL import Image
                                gif_bytes = base64.b64decode(b64_data)
                                im = Image.open(io.BytesIO(gif_bytes))
                                im.seek(0)
                                rgb_im = im.convert("RGB")
                                out_buf = io.BytesIO()
                                rgb_im.save(out_buf, format="JPEG", quality=85)
                                b64_data = base64.b64encode(out_buf.getvalue()).decode()
                                m_type = "image/jpeg"
                            except Exception:
                                pass
                        if m_type.startswith("image/"):
                            parts.append({
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{m_type};base64,{b64_data}"
                                }
                            })
                openai_messages.append({"role": role, "content": parts})
            else:
                openai_messages.append({"role": role, "content": str(content)})

        payload = {
            "model": model,
            "messages": openai_messages,
            "stream": stream,
            "max_tokens": max_tokens,
            "temperature": 0.8,
        }
        if extra:
            for k, v in extra.items():
                if k != "safetySettings":
                    payload[k] = v

        base_url = url.rstrip("/")
        if not base_url.endswith("/chat/completions"):
            req_url = f"{base_url}/chat/completions"
        else:
            req_url = base_url

        async for data in make_request(req_url, headers, payload, stream=stream, api_key=api_key):
            if stream:
                for line in data.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    if line.startswith("data: "):
                        line = line[6:].strip()
                    if line == "[DONE]":
                        continue
                    try:
                        yield json.loads(line)
                    except Exception:
                        pass
            else:
                try:
                    yield json.loads(data)
                except Exception:
                    yield data


async def responses(url, api_key, model, input_text, stream=False, max_tokens=MAX_TOKENS, extra=None):
    headers = {"Content-Type": "application/json"}
    payload = {
        "model": model,
        "input": input_text,
        "stream": stream,
        "max_tokens": max_tokens,
    }
    if extra:
        payload = payload | extra

    req_url = url.rstrip("/") + "/chat/completions"
    async for data in make_request(req_url, headers, payload, stream=stream, api_key=api_key):
        try:
            yield json.loads(data)
        except Exception:
            yield data
