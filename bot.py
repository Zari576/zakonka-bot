# -*- coding: utf-8 -*-
"""
Telegram-бот «Законка Majestic RP | Seattle»
Запуск: BOT_TOKEN=123:abc python bot.py
"""
import asyncio
import logging
import os
import random
from pathlib import Path

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.client.default import DefaultBotProperties
from aiogram.types import (CallbackQuery, FSInputFile, InlineKeyboardButton,
                           InlineKeyboardMarkup, Message)

from quiz_data import QUESTIONS

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬ_ТОКЕН_СЮДА")
LAWS_DIR = Path(__file__).parent / "laws"
QUESTIONS_PER_TEST = 20

SERVERS = {"seattle": "🏙 Seattle"}
STRUCTURES = {
    "lspd": "🚔 LSPD",
    "fib": "🕵 FIB",
    "sheriff": "🤠 Шерифы (LSCSD)",
    "ems": "🚑 EMS",
    "wn": "📰 Weazel News (WS)",
}
DOCS = {
    "ustav": "📕 Устав",
    "uk": "⚖ УК",
    "dk": "🚗 ДК",
    "pgo": "🏛 ПГО",
    "pk": "📋 ПК",
}
LAW_FILES = [
    ("ugolovnyi-kodeks-p1.txt", "Уголовный кодекс"),
    ("processualnyi.txt", "Процессуальный кодекс"),
    ("zakon-regionalnye-organy.txt", "Закон о региональных правоохранительных органах (устав-база)"),
    ("zakon-fib.txt", "Закон о ФИБ"),
    ("zakon-oruzhie.txt", "Закон об оружии"),
    ("zakon-ohota-rybalka.txt", "Закон об охоте и рыбалке"),
    ("administrativnyi.txt", "Административный кодекс"),
    ("dorozhnyi.txt", "Дорожный кодекс"),
    ("ooc-pravila-gosorg.txt", "ПГО (OOC правила госорганизаций)"),
    ("ooc-osnovnye-pravila.txt", "Основные правила проекта (OOC)"),
]

user_server: dict[int, str] = {}
user_structure: dict[int, str] = {}
# активные тесты: chat_id -> {doc, questions, idx, score, answered}
tests: dict[int, dict] = {}


def menu_kb() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="📌 Основания (задержание/документы)", callback_data="grounds")],
        [InlineKeyboardButton(text="📚 Законка (файлы)", callback_data="laws")],
        [InlineKeyboardButton(text=DOCS["ustav"], callback_data="doc:ustav"),
         InlineKeyboardButton(text=DOCS["uk"], callback_data="doc:uk"),
         InlineKeyboardButton(text=DOCS["dk"], callback_data="doc:dk")],
        [InlineKeyboardButton(text=DOCS["pgo"], callback_data="doc:pgo"),
         InlineKeyboardButton(text=DOCS["pk"], callback_data="doc:pk")],
        [InlineKeyboardButton(text="📝 Тест (20 вопросов)", callback_data="test")],
        [InlineKeyboardButton(text="🔄 Сменить структуру", callback_data="start")],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def structures_kb() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=name, callback_data=f"struct:{key}")]
            for key, name in STRUCTURES.items()]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def docs_kb() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=name, callback_data=f"testdoc:{key}")]
            for key, name in DOCS.items()]
    rows.append([InlineKeyboardButton(text="⬅ Назад", callback_data="menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def answers_kb(test: dict) -> InlineKeyboardMarkup:
    q = test["questions"][test["idx"]]
    rows = [[InlineKeyboardButton(text=f"{chr(0x2460 + i)} {opt}", callback_data=f"ans:{i}")]
            for i, opt in enumerate(q["o"])]
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def show_question(target, test: dict):
    q = test["questions"][test["idx"]]
    test["msg_id"] = getattr(target, "message_id", None)
    text = (f"📝 Вопрос {test['idx'] + 1}/{len(test['questions'])}\n"
            f"Счёт: {test['score']}\n\n"
            f"<b>{q['q']}</b>")
    try:
        await target.edit_text(text, reply_markup=answers_kb(test))
    except Exception:
        await target.answer(text, reply_markup=answers_kb(test))


dp = Dispatcher()


@dp.callback_query(F.data == "start")
@dp.message(CommandStart())
async def cmd_start(event: Message | CallbackQuery, state: FSMContext = None):
    tests.pop(event.chat.id if isinstance(event, Message) else event.message.chat.id, None)
    text = ("👋 Привет! Это бот по законодательству <b>Majestic RP</b>.\n\n"
            "Выбери сервер:")
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=SERVERS["seattle"], callback_data="server:seattle")],
    ])
    if isinstance(event, CallbackQuery):
        await event.message.edit_text(text, reply_markup=kb)
    else:
        await event.answer(text, reply_markup=kb)


@dp.callback_query(F.data.startswith("server:"))
async def cb_server(cb: CallbackQuery):
    user_server[cb.from_user.id] = cb.data.split(":")[1]
    await cb.message.edit_text(
        f"Сервер: <b>{SERVERS['seattle']}</b>\n\nВыбери государственную структуру:",
        reply_markup=structures_kb())


@dp.callback_query(F.data.startswith("struct:"))
async def cb_struct(cb: CallbackQuery):
    key = cb.data.split(":")[1]
    user_structure[cb.from_user.id] = key
    await cb.message.edit_text(
        f"Сервер: <b>{SERVERS['seattle']}</b>\n"
        f"Структура: <b>{STRUCTURES[key]}</b>\n\n"
        "Главное меню 👇\n\n"
        "📚 <b>Законка</b> — файлы с полными текстами законов\n"
        "Кнопки с кодексами — краткая шпаргалка\n"
        "📝 <b>Тест</b> — 20 вопросов по выбранному кодексу",
        reply_markup=menu_kb())


@dp.callback_query(F.data == "menu")
async def cb_menu(cb: CallbackQuery):
    await cb.message.edit_text("Главное меню 👇", reply_markup=menu_kb())


@dp.callback_query(F.data == "grounds")
async def cb_grounds(cb: CallbackQuery):
    text = (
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
    await cb.message.edit_text(text, reply_markup=menu_kb())


@dp.callback_query(F.data == "laws")
async def cb_laws(cb: CallbackQuery):
    await cb.answer("Отправляю файлы…", show_alert=False)
    for fname, title in LAW_FILES:
        path = LAWS_DIR / fname
        if path.exists():
            await cb.message.answer_document(FSInputFile(path), caption=f"📗 {title}")


@dp.callback_query(F.data.startswith("doc:"))
async def cb_doc(cb: CallbackQuery):
    key = cb.data.split(":")[1]
    if key == "uk":
        text = ("⚖ <b>УК — популярные статьи</b>\n\n"
                "• 6.2 Убийство ★★★★ | 6.3 Тяжкое убийство ★★★★★\n"
                "• 6.4 Угроза убийством ★★★ (если реально опасаться)\n"
                "• 10.4 Разбой ★★★★ | 10.5 Угон ТС ★★★ | 10.5.1 угон гос. ТС ★★★★\n"
                "• 12.7 закрытая терр. ★★★ | 12.7.1 особо охраняемая ★★★★★\n"
                "• 12.8 ч.1 оборот гос. оружия ★★★★★ | ч.2 любые виды ★★★\n"
                "• 13.1 кустарное произв. ★★★★ | 13.3 от 5г ★★★★ | 13.4 от 20г ★★★★★ | 13.5 от 4г у госслужащего ★★★★★\n"
                "• 15.1 Превышение полномочий ★★★★★ | 15.6 Халатность ★★★★★\n"
                "• 17.1 Посягательство на жизнь копа ★★★★★ | 17.2 Насилие на копа ★★★★\n"
                "• 17.6 Неповиновение ★★★ | 12.14 Хулиганство ★★ | 19.1 Браконьерство ★★★\n"
                "• Уровень розыска: ★ = 1 год… ★★★★★ = 5 лет")
    elif key == "pk":
        text = ("📋 <b>ПК — шпаргалка</b>\n\n"
                "• Задержание до 1 часа (ст.15). Основания — ст.16 ч.2 (достаточно одного: застигнут/следы/3+ свидетеля/видео/ордер/ориентировка/боло)\n"
                "• Маска: отказ или игнор >10 сек → каф «Вы задержаны до установления Вашей личности» (ст.16 ч.3)\n"
                "• Миранда (ст.17 ч.4): молчание, слова против тебя, звонок 3 мин, адвокат\n"
                "• Госслужащий: уведомить руководство (рация) + прокурора (Правительство). Прокурор: 10 мин приём, 3 вызова, прибытие = приостановка до 15 мин. Не приехал → освобождение (ст.19)\n"
                "• Первичный обыск: НЕЛЬЗЯ изымать у госслужащих (ст.28 ч.6)\n"
                "• Вторичный обыск: всё нелегальное + оружие/спецсредства/боприпасы даже легальные (ст.28 ч.7)\n"
                "• Арест (ст.27): вторичный обыск → боло 1 год = 1 уровень → причина → КПЗ\n"
                "• Обыск ТС — ордер CS; без ордера только визуально (ст.29)\n"
                "• Стадии силы (ст.36): Присутствие → Приказ → Физсила → Спецсредства → Огнестрел. Предупредительные выстрелы запрещены. Свидетель преступления → сразу 4-я стадия; угроза жизни → 5-я")
    elif key == "dk":
        text = ("🚗 <b>ДК — шпаргалка</b>\n\n"
                "• Правостороннее движение (ст.3)\n"
                "• Остановка ≤5 мин, стоянка >5 мин (п.6.25-6.26)\n"
                "• Ст.7: водитель обязан предъявить лицензию → штраф до $20.000\n"
                "• Ст.9: обязан пройти освидетельствование на алкоголь/наркотики\n"
                "• Изъятие лицензии: смерть/травмы, 3+ нарушений ДК или 10+ неоплаченных штрафов (п.6.48)\n"
                "• Пикапы/фургоны/грузовики: проверка лицензий, накладной, осмотр кузова (п.6.50)\n"
                "• Санкции на месте — только региональные правоохранители (п.6.46)")
    elif key == "pgo":
        text = ("🏛 <b>ПГО — шпаргалка</b>\n\n"
                "• 1.2 Криминал запрещён | 1.2.2 взятка ≤100.000$, отпустить\n"
                "• 1.3 слив имущества: Ban/HardBan/Permban + обнуление\n"
                "• 1.4 не затягивать задержание\n"
                "• 1.6 изъятие только через функционал\n"
                "• 1.7 требования/права/статьи — в голосовой чат\n"
                "• 1.8 адвоката реализовать обязательно\n"
                "• 1.14 арест госслужащего — только по решению прокурора\n"
                "• 1.16 изъятие без причины: HardBan 15-30 + обнуление\n"
                "• 1.17 только фракционный гардероб")
    else:  # ustav
        text = ("📕 <b>Устав — шпаргалка</b>\n\n"
                "• Юрисдикция LSPD: ЛС, Чумаш, Кайо; Шерифы: Блейн (ст.4)\n"
                "• Чужая юрисдикция: свободно 22:00-12:00; иначе одобрение в рацию (12 ч). Погоня — можно без запроса (ст.5.1-5.5)\n"
                "• ЧП/ВП — юрисдикции не действуют (ст.6.1)\n"
                "• Вызовы: прибыть незамедлительно, пресечь, задокументировать, следы сохранить (ст.18)\n"
                "• Права: проверка доков, остановка ТС, допрос, видеосъёмка (ст.19)\n"
                "• Обед 1-2 ч (могут отозвать), доп. перерыв после 6 ч (ТК ст.25-26)")
    await cb.message.edit_text(text, reply_markup=menu_kb())


@dp.callback_query(F.data == "test")
async def cb_test(cb: CallbackQuery):
    await cb.message.edit_text("📝 Выбери кодекс для теста (20 вопросов):",
                               reply_markup=docs_kb())


@dp.callback_query(F.data.startswith("testdoc:"))
async def cb_testdoc(cb: CallbackQuery):
    chat_id = cb.message.chat.id
    key = cb.data.split(":")[1]
    pool = QUESTIONS[key][:]
    random.shuffle(pool)
    tests[chat_id] = {"doc": key, "questions": pool[:QUESTIONS_PER_TEST],
                      "idx": 0, "score": 0}
    await show_question(cb.message, tests[chat_id])


@dp.callback_query(F.data.startswith("ans:"))
async def cb_answer(cb: CallbackQuery):
    chat_id = cb.message.chat.id
    test = tests.get(chat_id)
    if not test:
        await cb.answer("Тест не активен. Нажми 📝 Тест заново.", show_alert=True)
        return
    # защита от повторного клика по старому вопросу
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
    icon = "✅" if correct else "❌"
    await cb.answer(f"{icon} Верно: {chr(0x2460 + q['a'])} {q['o'][q['a']]}\n{q['s']}",
                    show_alert=True)
    test["idx"] += 1
    if test["idx"] >= len(test["questions"]):
        if test.get("msg_id") and cb.message.message_id != test["msg_id"]:
            try:
                await cb.bot.delete_message(chat_id, cb.message.message_id)
            except Exception:
                pass
        score, total = test["score"], len(test["questions"])
        pct = round(score / total * 100)
        if pct >= 90:
            verdict = "🏆 Отлично! Ты готов к службе!"
        elif pct >= 70:
            verdict = "👍 Хорошо! Но загляни в шпаргалки."
        else:
            verdict = "📖 Слабо. Перечитай кодексы и приходи ещё."
        tests.pop(chat_id, None)
        await cb.message.edit_text(
            f"🏁 Тест завершён!\n\nРезультат: <b>{score}/{total}</b> ({pct}%)\n{verdict}",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="🔁 Ещё тест", callback_data="test")],
                [InlineKeyboardButton(text="🏠 Меню", callback_data="menu")]]))
    else:
        await show_question(cb.message, test)


async def keepalive_server():
    """Мини HTTP-сервер: отвечает на /ping, чтобы бесплатный инстанс Render не засыпал."""
    from aiohttp import web

    async def ping(request):
        return web.json_response({"ok": True, "bot": "zakonka"})

    app = web.Application()
    app.router.add_get("/", ping)
    app.router.add_get("/ping", ping)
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
            await dp.start_polling(bot)
        except Exception as e:
            logging.warning("Сбой (%s: %s). Перезапуск через %d сек...", type(e).__name__, str(e)[:150], backoff)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 60)  # растущая пауза, максимум минута


if __name__ == "__main__":
    asyncio.run(main())
