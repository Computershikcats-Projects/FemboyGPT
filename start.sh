#!/usr/bin/env bash
# 🌸 FemboyGPT - Запуск для Linux nya~ ✨

set -e

echo "======================================================="
echo "   🌸 FemboyGPT - Запуск и автоустановка nya~ ✨"
echo "======================================================="

# Проверка Python 3
if ! command -v python3 &>/dev/null; then
    echo "[!] python3 не найден! Установите python3 (sudo apt install python3 python3-venv python3-pip)"
    exit 1
fi

# Виртуальное окружение
if [ ! -d "venv" ]; then
    echo "[*] Создаю виртуальное окружение venv..."
    python3 -m venv venv
fi

echo "[*] Активирую venv..."
source venv/bin/activate

# Проверка локальной конфигурации
if [ ! -f "config.py" ]; then
    cp config_def.py config.py
    echo "[!] Created config.py. Add API_TOKEN and provider keys, then run start.sh again."
    exit 1
fi

echo "[*] Проверка и установка зависимостей..."
pip install --upgrade pip >/dev/null 2>&1 || true
pip install -r requirements.txt

echo ""
echo "🌸 Запускаю FemboyGPT... Мяу! ✨"
echo ""
python3 main.py
