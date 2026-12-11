#!/usr/bin/env bash
# 🌸 FemboyGPT Installer для Linux nya~ ✨

set -e

echo "======================================================="
echo "   🌸 Установка зависимостей FemboyGPT nya~ ✨"
echo "======================================================="

if ! command -v python3 &>/dev/null; then
    echo "[!] python3 не найден! Установите python3"
    exit 1
fi

if [ ! -d "venv" ]; then
    echo "[*] Создание venv..."
    python3 -m venv venv
fi

source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ ! -f "config.py" ]; then
    cp config_def.py config.py
    echo "[*] Created config.py from config_def.py. Add your API_TOKEN and provider keys before starting."
fi

chmod +x start.sh cleardb.sh install.sh 2>/dev/null || true

echo ""
echo "💖 Установка завершена! Запустить бота можно через ./start.sh nya~ ✨"
