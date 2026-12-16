# 🤖 Telegram-бот «Законка Majestic RP | Seattle»

## ☁️ Деплой на Render (24/7, рекомендую)

1. Создай аккаунт на [github.com](https://github.com) и [render.com](https://render.com) (вход через GitHub).
2. На GitHub: New repository → назови `zakonka-bot` → Public → Create.
3. На странице репозитория: **Add file → Upload files** → перетащи ВСЕ файлы из папки `tgbot`
   (bot.py, quiz_data.py, requirements.txt, README.md и папку laws с файлами) → **Commit changes**.
4. На Render: **New → Background Worker** → подключи репозиторий `zakonka-bot`.
5. Настройки:
   - Runtime: **Python 3**
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python bot.py`
   - Instance type: **Free**
6. Вкладка **Environment** → Add Environment Variable:
   - Key: `BOT_TOKEN`
   - Value: твой токен от BotFather
7. **Create Background Worker** — через минуту бот онлайн 24/7.

Важно: положи токен ТОЛЬКО в переменную окружения Render, не в файлы.

## Локальный запуск

## Запуск

1. Получи токен у [@BotFather](https://t.me/BotFather) → `/newbot`
2. Установи зависимости (один раз):
   ```
   pip install aiogram
   ```
3. Запусти бота (Windows PowerShell):
   ```
   $env:BOT_TOKEN="123456:ABC-твой-токен"
   python bot.py
   ```
   или (cmd):
   ```
   set BOT_TOKEN=123456:ABC-твой-токен
   python bot.py
   ```

## Что умеет

- **/start** → выбор сервера (Seattle) → выбор госструктуры (LSPD / FIB / Шерифы / EMS / Weazel News)
- **📚 Законка** — отправляет файлы с полными текстами законов (УК, ПК, ДК, АК, законы, ПГО, OOC правила)
- **Шпаргалки по кодексам** — кнопки Устав / УК / ДК / ПГО / ПК
- **📝 Тест** — выбор кодекса (Устав / УК / ДК / ПГО / ПК) → 20 случайных вопросов, объяснение после каждого ответа, итог с процентом

## Файлы

| Файл | Что это |
|---|---|
| `bot.py` | логика бота (aiogram 3) |
| `quiz_data.py` | база вопросов (УК 28, ПК 31, ДК 23, ПГО 20, Устав 20) |
| `laws/` | тексты законов, которые бот рассылает |

## Как добавить вопросы

Открой `quiz_data.py`, добавь в нужный словарь:
```python
{"q":"Текст вопроса","o":["вариант1","вариант2","вариант3","вариант4"],"a":0,"s":"Пояснение со статьёй"},
```
`a` — номер правильного варианта (0-3). Тест всегда берёт 20 случайных — чем больше пул, тем интереснее.
