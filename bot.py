# -*- coding: utf-8 -*-
"""
Telegram-бот «Законка Majestic RP | Seattle»
Меню — reply-клавиатура под сообщением; ответы теста — inline на сообщении вопроса.
Запуск: BOT_TOKEN=... python bot.py
"""
import asyncio
import logging
import os
import random
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (CallbackQuery, FSInputFile, InlineKeyboardButton,
                           InlineKeyboardMarkup, KeyboardButton, Message,
                           ReplyKeyboardMarkup, ReplyKeyboardRemove)

from quiz_data import QUESTIONS

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬ_ТОКЕН_СЮДА")
LAWS_DIR = Path(__file__).parent / "laws"
QUESTIONS_PER_TEST = 20

SERVERS = {"seattle": "🏙 Seattle"}
STRUCTURES = {
    "🚔 LSPD": "LSPD",
    "🕵 FIB": "FIB",
    "🤠 Шерифы (LSCSD)": "LSCSD",
    "🚑 EMS": "EMS",
    "📰 Weazel News (WS)": "WN",
}
DOC_LABELS = {
    "📕 Устав": "ustav",
    "⚖ УК": "uk",
    "🚗 ДК": "dk",
    "🏛 ПГО": "pgo",
    "📋 ПК": "pk",
}

def kb_main() -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text="📌 Основания"), KeyboardButton(text="📚 Законка")],
        [KeyboardButton(text="📕 Устав"), KeyboardButton(text="⚖ УК"), KeyboardButton(text="🚗 ДК")],
        [KeyboardButton(text="🏛 ПГО"), KeyboardButton(text="📋 ПК")],
        [KeyboardButton(text="📝 Тест")],
        [KeyboardButton(text="🔄 Сменить структуру")],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True)

def kb_structures() -> ReplyKeyboardMarkup:
    rows = [[KeyboardButton(text=name)] for name in STRUCTURES]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)

def kb_test_docs() -> ReplyKeyboardMarkup:
    rows = [
        [KeyboardButton(text="⚖ УК"), KeyboardButton(text="📋 ПК"), KeyboardButton(text="🚗 ДК")],
        [KeyboardButton(text="🏛 ПГО"), KeyboardButton(text="📕 Устав")],
        [KeyboardButton(text="❌ Отмена")],
    ]
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, one_time_keyboard=True)

def kb_answers(test: dict) -> InlineKeyboardMarkup:
    q = test["questions"][test["idx"]]
    rows = [[InlineKeyboardButton(text=f"{chr(0x2460 + i)} {opt}", callback_data=f"ans:{i}")]
            for i, opt in enumerate(q["o"])]
    return InlineKeyboardMarkup(inline_keyboard=rows)

class TestState(StatesGroup):
    choosing_doc = State()
    answering = State()

tests: dict[int, dict] = {}

dp = Dispatcher()

DOC_TEXTS = {
    "uk": ("⚖ <b>УК — популярные статьи</b>\n\n"
           "• 6.2 Убийство ★★★★ | 6.3 Тяжкое убийство ★★★★★\n"
           "• 6.4 Угроза убийством ★★★ (если реально опасаться)\n"
           "• 10.4 Разбой ★★★★ | 10.5 Угон ТС ★★★ | 10.5.1 угон гос. ТС ★★★★\n"
           "• 12.7 закрытая терр. ★★★ | 12.7.1 особо охраняемая ★★★★★\n"
           "• 12.8 ч.1 оборот гос. оружия ★★★★★ | ч.2 любые виды ★★★\n"
           "• 13.1 кустарное произв. ★★★★ | 13.3 от 5г ★★★★ | 13.4 от 20г ★★★★★ | 13.5 от 4г у госслужащего ★★★★★\n"
           "• 15.1 Превышение полномочий ★★★★★ | 15.6 Халатность ★★★★★\n"
           "• 17.1 Посягательство на жизнь копа ★★★★★ | 17.2 Насилие на копа ★★★★\n"
           "• 17.6 Неповиновение ★★★ | 12.14 Хулиганство ★★ | 19.1 Браконьерство ★★★\n"
           "• Уровень розыска: ★ = 1 год… ★★★★★ = 5 лет"),
    "pk": ("📋 <b>ПК — шпаргалка</b>\n\n"
           "• Задержание до 1 часа (ст.15). Основания — ст.16 ч.2 (достаточно одного: застигнут/следы/3+ свидетеля/видео/ордер/ориентировка/боло)\n"
           "• Маска: отказ или игнор >10 сек → каф «Вы задержаны до установления Вашей личности» (ст.16 ч.3)\n"
           "• Миранда (ст.17 ч.4): молчание, слова против тебя, звонок 3 мин, адвокат\n"
           "• Госслужащий: уведомить руководство (рация) + прокурора (Правительство). Прокурор: 10 мин приём, 3 вызова, прибытие = приостановка до 15 мин. Не приехал → освобождение (ст.19)\n"
           "• Первичный обыск: НЕЛЬЗЯ изымать у госслужащих (ст.28 ч.6)\n"
           "• Вторичный обыск: всё нелегальное + оружие/спецсредства/боприпасы даже легальные (ст.28 ч.7)\n"
           "• Арест (ст.27): вторичный обыск → боло 1 год = 1 уровень → причина → КПЗ\n"
           "• Обыск ТС — ордер CS; без ордера только визуально (ст.29)\n"
           "• Стадии силы (ст.36): Присутствие → Приказ → Физсила → Спецсредства → Огнестрел. Предупредительные выстрелы запрещены. Свидетель преступления → сразу 4-я стадия; угроза жизни → 5-я"),
    "dk": ("🚗 <b>ДК — шпаргалка</b>\n\n"
           "• Правостороннее движение (ст.3)\n"
           "• Остановка ≤5 мин, стоянка >5 мин (п.6.25-6.26)\n"
           "• Ст.7: водитель обязан предъявить лицензию → штраф до $20.000\n"
           "• Ст.9: обязан пройти освидетельствование на алкоголь/наркотики\n"
           "• Изъятие лицензии: смерть/травмы, 3+ нарушений ДК или 10+ неоплаченных штрафов (п.6.48)\n"
           "• Пикапы/фургоны/грузовики: проверка лицензий, накладной, осмотр кузова (п.6.50)\n"
           "• Санкции на месте — только региональные правоохранители (п.6.46)"),
    "pgo": ("🏛 <b>ПГО — шпаргалка</b>\n\n"
            "• 1.2 Криминал запрещён | 1.2.2 взятка ≤100.000$, отпустить\n"
            "• 1.3 слив имущества: Ban/HardBan/Permban + обнуление\n"
            "• 1.4 не затягивать задержание\n"
            "• 1.6 изъятие только через функционал\n"
            "• 1.7 требования/права/статьи — в голосовой чат\n"
            "• 1.8 адвоката реализовать обязательно\n"
            "• 1.14 арест госслужащего — только по решению прокурора\n"
            "• 1.16 изъятие без причины: HardBan 15-30 + обнуление\n"
            "• 1.17 только фракционный гардероб"),
    "ustav": ("📕 <b>Устав — шпаргалка</b>\n\n"
              "• Юрисдикция LSPD: ЛС, Чумаш, Кайо; Шерифы: Блейн (ст.4)\n"
              "• Чужая юрисдикция: свободно 22:00-12:00; иначе одобрение в рацию (12 ч). Погоня — можно без запроса (ст.5.1-5.5)\n"
              "• ЧП/ВП — юрисдикции не действуют (ст.6.1)\n"
              "• Вызовы: прибыть незамедлительно, пресечь, задокументировать, следы сохранить (ст.18)\n"
              "• Права: проверка доков, остановка ТС, допрос, видеосъёмка (ст.19)\n"
              "• Обед 1-2 ч (могут отозвать), доп. перерыв после 6 ч (ТК ст.25-26)"),
}

GROUNDS_TEXT = (
    "📌 <b>ОСНОВАНИЯ ДЛЯ ЗАДЕРЖАНИЯ</b> (ППК ст.16 ч.2 — достаточно ОДНОГО)\n\n"
    "а) Лицо застигнуто в момент преступления или сразу после — госслужащим\n"
    "б) Явные следы преступления на нём/одежде/при нём/в жилище\n"
    "в) 3+ свидетеля указывают на лицо (родня/знакомые/коллеги НЕ считаются)\n"
    "г) Фото/видеофиксация преступления этим лицом (включая боло от CAM-систем)\n"
    "д) Ордер на задержание\n"
    "е) Требование Генпрокурора / его заместителей\n"
    "ж) Ориентировка на ТС или лицо\n"
    "з) Лицо находится в боло-розыске (проверь актуальность!)\n\n"
    "🚫 НЕЛЬЗЯ задерживать: по данным электронной базы о госслужащих без иных доказательств (ст.11 ч.4); по надзорным материалам без ордера прокуратуры/суда (ст.11 ч.3)\n\n"
    "📌 <b>ПРОВЕРКА ДОКУМЕНТОВ</b>\n\n"
    "1️⃣ Право требовать доки/снять маску — у любого сотрудника при исполнении (ППК ст.16 ч.3)\n"
    "2️⃣ Отказ (устный/письменный) или игнорирование >10 секунд = отказ → каф + «Вы задержаны до установления Вашей личности» (ППК ст.16 ч.3)\n"
    "3️⃣ Порядок установки личности: каф → представиться → снять маску → документы + фоторобот → первичный обыск (ППК ст.16 ч.3 п.1-5)\n\n"
    "📌 <b>СПЕЦИАЛЬНЫЕ ОСНОВАНИЯ ПРОВЕРОК</b>\n\n"
    "• Охота/рыбалка — лицензия «Fishing»: Закон об охоте и рыбалке ст.24 (контроль LSPD/Sheriff)\n"
    "• Пикапы/фургоны/грузовики — лицензии, накладная, осмотр кузова: ДК п.6.50\n"
    "• Водитель обязан предъявить лицензию: ДК ст.7; пройти освидетельствование: ДК ст.9\n"
    "• Оружие: проверка мест хранения и доков при подозрении — Рег.органы ст.19 п.к\n"
    "• Документы при подозрении в преступлении/розыске: Рег.органы ст.19 п.б\n\n"
    "⚠️ После проверки: чист → отпустил немедленно; основание есть → задержание по ст.16 ч.2, арест по ст.27"
)


@dp.message(CommandStart())
async def cmd_start(m: Message, state: FSMContext):
    await state.clear()
    tests.pop(m.chat.id, None)
    await m.answer(
        "👋 <b>Законка Majestic RP | Seattle</b>\n\n"
        "Выбери сервер: Seattle — единственный доступный ✅\n\n"
        "Теперь выбери государственную структуру кнопкой ниже 👇",
        reply_markup=kb_structures(),
    )


@dp.message(F.text.in_(STRUCTURES))
async def choose_structure(m: Message, state: FSMContext):
    await m.answer(
        "Структура: <b>" + m.text + "</b>\n\n"
        "Меню всегда под клавиатурой 👇\n"
        "📌 <b>Основания</b> — задержание/документы\n"
        "📚 <b>Законка</b> — полные тексты законов файлами\n"
        "📕⚖🚗🏛📋 — шпаргалки по кодексам\n"
        "📝 <b>Тест</b> — 20 случайных вопросов",
        reply_markup=kb_main(),
    )


@dp.message(F.text == "📌 Основания")
async def txt_grounds(m: Message):
    await m.answer(GROUNDS_TEXT)


@dp.message(F.text == "📚 Законка")
async def txt_laws(m: Message):
    files = [
        ("ugolovnyi-kodeks-p1.txt", "Уголовный кодекс"),
        ("processualnyi.txt", "Процессуальный кодекс"),
        ("zakon-regionalnye-organy.txt", "Закон о региональных правоохранительных органах"),
        ("zakon-fib.txt", "Закон о ФИБ"),
        ("zakon-oruzhie.txt", "Закон об оружии"),
        ("zakon-ohota-rybalka.txt", "Закон об охоте и рыбалке"),
        ("administrativnyi.txt", "Административный кодекс"),
        ("dorozhnyi.txt", "Дорожный кодекс"),
        ("ooc-pravila-gosorg.txt", "ПГО (OOC правила госорганизаций)"),
        ("ooc-osnovnye-pravila.txt", "Основные правила проекта (OOC)"),
    ]
    await m.answer("📗 Отправляю файлы законов…")
    for fname, title in files:
        path = LAWS_DIR / fname
        if path.exists():
            try:
                await m.answer_document(FSInputFile(path), caption=f"📗 {title}")
            except Exception as e:
                logging.warning("Не отправил %s: %s", fname, e)


@dp.message(F.text.in_(DOC_LABELS))
async def txt_doc(m: Message):
    await m.answer(DOC_TEXTS[DOC_LABELS[m.text]])


@dp.message(F.text == "🔄 Сменить структуру")
async def txt_change_structure(m: Message, state: FSMContext):
    await state.clear()
    tests.pop(m.chat.id, None)
    await m.answer("Выбери структуру заново 👇", reply_markup=kb_structures())


@dp.message(F.text == "📝 Тест")
async def txt_test(m: Message, state: FSMContext):
    await state.set_state(TestState.choosing_doc)
    await m.answer("📝 Выбери кодекс для теста (20 вопросов) 👇\n\n❌ Отмена — вернуться в меню",
                   reply_markup=kb_test_docs())


def show_question_kb(test: dict) -> InlineKeyboardMarkup:
    q = test["questions"][test["idx"]]
    rows = [[InlineKeyboardButton(text=f"{chr(0x2460 + i)} {opt}", callback_data=f"ans:{i}")]
            for i, opt in enumerate(q["o"])]
    return InlineKeyboardMarkup(inline_keyboard=rows)


@dp.message(TestState.choosing_doc, F.text.in_(DOC_LABELS))
async def txt_test_doc(m: Message, state: FSMContext):
    key = DOC_LABELS[m.text]
    pool = QUESTIONS[key][:]
    random.shuffle(pool)
    test = {"doc": key, "questions": pool[:QUESTIONS_PER_TEST], "idx": 0, "score": 0, "msg_id": None}
    tests[m.chat.id] = test
    await state.set_state(TestState.answering)
    q = test["questions"][0]
    msg = await m.answer(
        f"📝 Вопрос 1/{len(test['questions'])}\nСчёт: 0\n\n<b>{q['q']}</b>",
        reply_markup=show_question_kb(test))
    test["msg_id"] = msg.message_id


@dp.callback_query(F.data.startswith("ans:"))
async def cb_answer(cb: CallbackQuery, state: FSMContext):
    chat_id = cb.message.chat.id
    test = tests.get(chat_id)
    if not test:
        await cb.answer("Тест не активен. Нажми 📝 Тест заново.", show_alert=True)
        return
    try:
        q_num = int(cb.message.text.split("\n")[0].split()[1].split("/")[0])
    except Exception:
        q_num = None
    if q_num is not None and q_num != test["idx"] + 1:
        await cb.answer("Это старый вопрос. Отвечай на актуальный 👆", show_alert=True)
        return
    choice = int(cb.data.split(":")[1])
    q = test["questions"][test["idx"]]
    correct = choice == q["a"]
    if correct:
        test["score"] += 1
    await cb.answer(("✅ Верно: " + chr(0x2460 + q["a"]) + " " + q["o"][q["a"]] + "\n" + q["s"])
                    if correct else ("❌ Верно: " + chr(0x2460 + q["a"]) + " " + q["o"][q["a"]] + "\n" + q["s"]),
                    show_alert=True)
    test["idx"] += 1
    if test["idx"] >= len(test["questions"]):
        score, total = test["score"], len(test["questions"])
        pct = round(score / total * 100)
        verdict = "🏆 Отлично! Ты готов к службе!" if pct >= 90 else ("👍 Хорошо! Но загляни в шпаргалки." if pct >= 70 else "📖 Слабо. Перечитай кодексы и приходи ещё.")
        tests.pop(chat_id, None)
        await state.clear()
        try:
            await cb.message.edit_text(
                f"🏁 Тест завершён!\n\nРезультат: <b>{score}/{total}</b> ({pct}%)\n{verdict}\n\nНажми 📝 Тест, чтобы сыграть ещё раз.",
                reply_markup=None)
        except Exception:
            await cb.message.answer(f"🏁 Тест завершён! Результат: <b>{score}/{total}</b> ({pct}%)\n{verdict}")
    else:
        q2 = test["questions"][test["idx"]]
        text = (f"📝 Вопрос {test['idx'] + 1}/{len(test['questions'])}\n"
                f"Счёт: {test['score']}\n\n<b>{q2['q']}</b>")
        try:
            await cb.message.edit_text(text, reply_markup=show_question_kb(test))
        except Exception:
            msg = await cb.message.answer(text, reply_markup=show_question_kb(test))
            test["msg_id"] = msg.message_id


@dp.message(TestState.answering, F.text)
async def txt_during_test(m: Message, state: FSMContext):
    await m.answer("⚠️ Идёт тест — отвечай кнопками ①②③④ на сообщении вопроса.\n"
                   "❌ Отмена — прервать тест.")


@dp.message(F.text == "❌ Отмена")
async def txt_cancel(m: Message, state: FSMContext):
    await state.clear()
    tests.pop(m.chat.id, None)
    await m.answer("Возвращаемся в меню 👇", reply_markup=kb_main())


@dp.callback_query()
async def cb_stale(cb: CallbackQuery):
    await cb.answer("Эта кнопка из старого сообщения и больше не работает. Нажми /start и используй клавиатуру снизу 👇", show_alert=True)


async def keepalive_server():
    """Мини HTTP-сервер: отвечает на /ping, чтобы бесплатный инстанс Render не засыпал."""
    from aiohttp import web

    async def ping(request):
        return web.json_response({"ok": True, "bot": "zakonka", "v": 3})

    async def diag(request):
        """Диагностика: связность с Telegram изнутри сервера + статус токена.
        ?token=... — проверить произвольный токен вместо установленного."""
        import json as _json
        import urllib.request
        token = request.query.get("token") or BOT_TOKEN
        test = "custom" if request.query.get("token") else "installed"
        try:
            req = urllib.request.Request(
                f"https://api.telegram.org/bot{token}/getMe")
            with urllib.request.urlopen(req, timeout=10) as resp:
                me = _json.loads(resp.read())
            req2 = urllib.request.Request(
                f"https://api.telegram.org/bot{token}/getWebhookInfo")
            with urllib.request.urlopen(req2, timeout=10) as resp:
                wh = _json.loads(resp.read())
            return web.json_response({
                "tested": test,
                "telegram": "reachable",
                "token_ok": me.get("ok"),
                "bot_username": me.get("result", {}).get("username"),
                "webhook_url": wh.get("result", {}).get("url"),
                "pending_updates": wh.get("result", {}).get("pending_update_count"),
                "last_error": wh.get("result", {}).get("last_error_message"),
            })
        except Exception as e:
            return web.json_response({"tested": test, "telegram": "UNREACHABLE", "error": str(e)[:200]})

    app = web.Application()
    app.router.add_get("/", ping)
    app.router.add_get("/ping", ping)
    app.router.add_get("/diag", diag)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT", "8080")))
    await site.start()
    logging.info("Keep-alive HTTP server on port %s", os.getenv("PORT", "8080"))


async def main():
    logging.basicConfig(level=logging.INFO)
    if "ВСТАВЬ" in BOT_TOKEN:
        logging.critical("BOT_TOKEN не задан!")
        return
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    asyncio.create_task(keepalive_server())
    backoff = 5
    while True:
        try:
            await dp.start_polling(bot, allowed_updates=["message", "callback_query"])
            backoff = 5
        except Exception as e:
            logging.warning("Сбой (%s: %s). Перезапуск через %d сек...", type(e).__name__, str(e)[:150], backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)


if __name__ == "__main__":
    asyncio.run(main())
