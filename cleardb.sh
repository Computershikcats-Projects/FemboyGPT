#!/usr/bin/env bash
# 🌸 [FemboyGPT] Очистка базы данных и логов nya~ ✨

echo "🌸 Очищаю базу данных FemboyGPT... nya~"

rm -f users users.bak users.dat users.dir users.db
rm -f groups groups.bak groups.dat groups.dir groups.db
rm -f tokens tokens.bak tokens.dat tokens.dir tokens.db
rm -f *.log

echo "💖 База данных очищена! Лапки всё убрали! 🐾"
