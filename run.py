# 🌸 FemboyGPT Auto-Launcher 🌸
# Кроссплатформенный скрипт автоустановки и запуска nya~ ✨

import os
import sys
import subprocess
import shutil

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT_DIR)

print("=" * 55)
print("   🌸 FemboyGPT - Запуск и автоустановка nya~ ✨")
print("=" * 55)

# 1. Проверка Python версии
if sys.version_info < (3, 10):
    print("😿 [Ошибка] Требуется Python версии 3.10 или новее!")
    print(f"Текущая версия: {sys.version}")
    input("\nНажмите Enter для выхода...")
    sys.exit(1)

# 2. Создание локальной конфигурации из безопасного шаблона
config_file = os.path.join(ROOT_DIR, "config.py")
if not os.path.exists(config_file):
    shutil.copy(os.path.join(ROOT_DIR, "config_def.py"), config_file)
    print("🌸 Создан config.py из шаблона. Добавьте API_TOKEN и ключи провайдеров, затем запустите снова.")
    sys.exit(0)

# 3. Проверка зависимостей
missing_deps = []
for pkg, mod in [("aiogram", "aiogram"), ("pillow", "PIL"), ("imageio-ffmpeg", "imageio_ffmpeg"), ("aiohttp", "aiohttp"), ("aiohttp-socks", "aiohttp_socks")]:
    try:
        __import__(mod)
    except ImportError:
        missing_deps.append(pkg)

if missing_deps:
    req_file = os.path.join(ROOT_DIR, "requirements.txt")
    print(f"🐾 [*] Установка недостающих зависимостей: {', '.join(missing_deps)}...")
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", req_file
        ])
        print("💖 [OK] Все библиотеки установлены и готовы! ✨")
    except subprocess.CalledProcessError as e:
        print(f"😿 [Ошибка] Не удалось установить зависимости: {e}")
        input("\nНажмите Enter для выхода...")
        sys.exit(1)
else:
    print("💖 [OK] Все библиотеки уже установлены и готовы к работе! ✨")

# 4. Запуск бота
main_file = os.path.join(ROOT_DIR, "main.py")
print("\n" + "=" * 55)
print("   🌸 Запускаю FemboyGPT... Мяу! nya~ 🐾")
print("=" * 55 + "\n")

try:
    subprocess.run([sys.executable, main_file], check=True)
except KeyboardInterrupt:
    print("\n🌸 Бот остановлен пользователем. Пока-пока nya~ ✨")
except subprocess.CalledProcessError as e:
    print(f"\n😿 [Ошибка] Бот завершился с кодом ошибки: {e.returncode}")
    input("\nНажмите Enter для выхода...")
    sys.exit(e.returncode)
except Exception as e:
    print(f"\n😿 [Непредвиденная ошибка]: {e}")
    input("\nНажмите Enter для выхода...")
    sys.exit(1)
