# FemboyGPT

FemboyGPT is a Telegram assistant with support for text, images, video, audio, voice messages, animations, and other supported media. It can use Google Gemini, Groq, and a local Ollama endpoint.

## Features

- Multimodal input handling for supported image, video, and audio formats.
- Configurable provider and model selection, key rotation, and bounded retries for temporary network and server errors.
- Russian and English response languages (`/language ru` or `/language en`).
- Telegram Markdown formatting, conversation context, and optional web search.

## Requirements

- Python 3.10 or newer.
- Telegram bot token from [@BotFather](https://t.me/BotFather).
- API credentials for at least one configured provider.

## Setup

1. Install Python 3.10+.
2. On first launch, the launcher copies `config_def.py` to `config.py` if `config.py` does not exist. Both files define the same settings; `config_def.py` contains safe defaults, while `config.py` is your private configured copy. Existing `config.py` files are never overwritten.
3. Edit `config.py`: set `API_TOKEN`, at least one provider API key, and any optional settings. Keep `config.py` private; it is ignored by Git.
4. Start the bot:
   - Windows: run `start.bat`.
   - Linux/macOS: run `./start.sh`.

`config_def.py` contains safe defaults and bilingual comments. Never put credentials in README files, source examples, or commits. If a credential was ever published, revoke and replace it with the provider.

## Commands

- `/start` — welcome and main menu.
- `/help` — command list.
- `/settings` — model, prompt, and response options.
- `/language en` or `/language ru` — select the response language.
- `/clear` — clear conversation context.
- `/prompt` — manage prompts.
- `/cost` and `/stats` — usage statistics.

## Local and private files

Runtime databases, logs, sessions, `config.py`, and other local data are excluded by `.gitignore`. Keep `config_def.py`, source code, and documentation free of personal credentials and identifiers.
