# 🌸 статистика фембойгпт 🌸

import os


def ensure_path(path, default="0"):
    """создаёт файл статистики если его нет nya~"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if not os.path.exists(path):
        with open(path, "w") as f:
            f.write(default)


def add_one_to(path):
    """плюс один к счётчику ✨"""
    try:
        with open(path, "r") as f:
            total = int(f.read().strip())
    except Exception:
        total = 0
    total += 1
    with open(path, "w") as f:
        f.write(str(total))


def get_stats(path):
    """получить значение счётчика 📊"""
    try:
        with open(path) as f:
            return int(f.read().strip())
    except Exception:
        return 0
