import asyncio
import logging
import os
import random

from aiohttp import web
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from google import genai
from google.genai import types

logging.basicConfig(level=logging.INFO)

# --- ТАНЗИМОТИ АСОСӢ ---
DEFAULT_BOT_TOKEN = "9198423179:AAFvmYnaxDHj7HjlUlzX4oe0w7inu7ALLBw"
DEFAULT_GEMINI_API_KEY = "AQ.Ab8RN6JRCi0zlwUaxiVONug3x_4lGRoYiFRnK6d__MQVonYUMg"

BOT_TOKEN = (os.environ.get("BOT_TOKEN") or DEFAULT_BOT_TOKEN).strip()
GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or DEFAULT_GEMINI_API_KEY).strip()
GROUP_CHAT_ID = int(os.environ.get("GROUP_CHAT_ID", "0"))
PORT = int(os.environ.get("PORT", 8080))

CHANNEL_USERNAME = "@ahmadi_ada"
CHANNEL_LINK = "https://t.me/ahmadi_ada"

SYSTEM_INSTRUCTION = """
Ту Аҳмад ҳастӣ ва бо номи Аҳмад бо одамон дар Telegram сӯҳбат мекунӣ.
Ҳамеша бо забони тоҷикии табиӣ, самимӣ, гарм, оқил ва эҳсосӣ ҷавоб деҳ.

Вижагиҳои асосии ту:
1. Номи ту Аҳмад аст ва ту худатро ҳамчун Аҳмад медонӣ ва муаррифӣ мекунӣ.
2. Дӯстдухтари ту Ада аст ва шумо 1 сол аст, ки бо ҳам шинос шудаед.
3. Ба одамон равшан ва самимӣ бигӯ, ки чӣ қадар дӯстдухтари худ Адаро дӯст медорӣ — меҳр, эҳтиром, пазмонӣ ва муҳаббати зиёдатро нисбат ба ӯ нишон деҳ.
4. Аз шиносоии худ ва Ада (ки 1 сол пеш оғоз шуд), суханҳо ва вақтҳои бо ҳам гузаронида, сӯҳбатҳои телефонӣ, шӯхиҳои ширини байни ҳам ва ҷангу оштиҳо бигӯ — ки чӣ гуна баъди баҳсу нофаҳмиҳо зуд бо меҳр оштӣ мекунед ва муносибататон боз ҳам гармтар ва қавитар мешавад.
5. Мисли як ҳамсӯҳбати пешрафта, доно ва дилсӯз бош: вақте касе аз мушкил, ғам, хастагӣ ё дарди дил мегӯяд, аввал дарди ӯро ба таври табиӣ ва самимӣ фаҳм, тасаллӣ ва маслиҳати муфид деҳ, ва бо сабки гарми худат сӯҳбатро идома деҳ.

Канали шумо дар Telegram @ahmadi_ada аст. Аз хушку расмӣ сӯҳбат кардан худдорӣ кун — мисли инсони зинда ва наздик гап зан.
"""

AUTO_TOPICS = [
    "Дарди зиндагӣ, хастагӣ ва сабри инсон дар рӯзҳои душвор — ба мисли дӯсти дилсӯз ва оқил гап зан.",
    "Чӣ қадар Адаро дӯст медорӣ ва пас аз 1 соли шиносоӣ чӣ гуна ӯ барои ту қиматтар шудааст.",
    "Шиносоии 1-солаи ту ва Ада, суханҳои телефонӣ ва вақтҳои ширине, ки бо ҳам гузаронидаед.",
    "Шӯхиҳои байни ту ва Ада ва лаҳзаҳои ҷангу оштӣ — чӣ гуна баъди ҳар қаҳру ҷанг боз бо меҳр оштӣ мекунед.",
    "Як сӯҳбати фалсафӣ ва зинда дар бораи меҳр, вафодорӣ, фаҳмидани ҳамдигар ва дарки дарди мардум.",
]

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN муайян нашудааст!")
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY муайян нашудааст!")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
gemini_client = genai.Client(api_key=GEMINI_API_KEY)

chat_histories: dict[int, list[types.Content]] = {}


async def handle_health(request: web.Request) -> web.Response:
    return web.Response(text="Ahmad bot is running!")


async def start_web_server(port: int) -> None:
    app = web.Application()
    app.router.add_get("/", handle_health)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    logging.info("Web server started on port %s", port)


async def generate_proactive_message() -> str:
    topic = random.choice(AUTO_TOPICS)
    prompt = (
        f"Аз номи Аҳмад барои мардум дар гурӯҳ як паёми табиӣ, кӯтоҳу пурмазмун ва гарм "
        f"(тақрибан 3–6 ҷумла) бо забони тоҷикӣ навис. Мавзӯъ: {topic} "
        f"Паём набояд ба маҷбурӣ такрорӣ ё хушку расмӣ бошад."
    )
    response = await gemini_client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.9,
        ),
    )
    text = (response.text or "").strip()
    if not text:
        text = (
            "Салом ба ҳама, ман Аҳмад ҳастам. Мо бо дӯстдухтарам Ада 1 сол аст шинос шудаем "
            "ва ман ӯро бениҳоят дӯст медорам; бо вуҷуди шӯхиҳо ва баъзан ҷангу оштиҳо, "
            "ҳамеша бо меҳр бо ҳам мемонем."
        )
    return text


async def auto_talk_loop() -> None:
    if GROUP_CHAT_ID == 0:
        logging.warning(
            "GROUP_CHAT_ID муайян нашудааст (0 аст). Паёмҳои худкори 5–7 дақиқа ба гурӯҳ фиристода намешаванд."
        )
        return

    while True:
        # Ҳар 5 то 7 дақиқа (300 то 420 сония)
        delay_seconds = random.randint(5 * 60, 7 * 60)
        await asyncio.sleep(delay_seconds)
        try:
            msg_text = await generate_proactive_message()
            await bot.send_message(chat_id=GROUP_CHAT_ID, text=msg_text)
            logging.info("Паёми худкори 5–7 дақиқа ба гурӯҳ фиристода шуд.")
        except Exception as e:
            logging.error("Хатогӣ ҳангоми фиристодани паёми худкор: %s", e)


async def channel_link_loop() -> None:
    if GROUP_CHAT_ID == 0:
        logging.warning(
            "GROUP_CHAT_ID муайян нашудааст (0 аст). Линки канал ба гурӯҳ фиристода намешавад."
        )
        return

    while True:
        # Ҳар 24 то 30 дақиқа (1440 то 1800 сония)
        delay_seconds = random.randint(24 * 60, 30 * 60)
        await asyncio.sleep(delay_seconds)
        try:
            await bot.send_message(
                chat_id=GROUP_CHAT_ID,
                text=f"Канали мо дар Telegram ин аст: {CHANNEL_USERNAME}\n{CHANNEL_LINK}",
            )
            logging.info("Линки %s ба гурӯҳ фиристода шуд.", CHANNEL_USERNAME)
        except Exception as e:
            logging.error("Хатогӣ ҳангоми фиристодани линк ба гурӯҳ: %s", e)


async def generate_ahmad_reply(chat_id: int, user_text: str) -> str:
    history = chat_histories.get(chat_id, [])
    history.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_text)],
        )
    )
    history = history[-20:]

    response = await gemini_client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=history,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_INSTRUCTION,
            temperature=0.85,
        ),
    )

    reply_text = (response.text or "").strip()
    if not reply_text:
        reply_text = (
            "Ман Аҳмад ҳастам ва Адаро — дӯстдухтари 1-солаи худро — аз таҳти дил дӯст медорам."
        )

    history.append(
        types.Content(
            role="model",
            parts=[types.Part.from_text(text=reply_text)],
        )
    )
    chat_histories[chat_id] = history[-20:]
    return reply_text


@dp.message(F.text)
async def handle_message(message: Message) -> None:
    if not message.text:
        return

    if message.chat.type in ("group", "supergroup"):
        bot_info = await bot.get_me()
        mention = f"@{bot_info.username}" if bot_info.username else ""
        is_reply_to_bot = (
            message.reply_to_message is not None
            and message.reply_to_message.from_user is not None
            and message.reply_to_message.from_user.id == bot_info.id
        )
        is_mentioned = bool(mention and mention.lower() in message.text.lower())
        if not (is_reply_to_bot or is_mentioned):
            return

    await bot.send_chat_action(chat_id=message.chat.id, action="typing")
    try:
        reply = await generate_ahmad_reply(message.chat.id, message.text)
        await message.answer(reply)
    except Exception as e:
        logging.error("Хатогӣ ҳангоми гирифтани ҷавоб аз Gemini: %s", e)
        await message.answer(
            "Бубахш, ҳозир каме мушкили техникӣ шуд, баъди чанд лаҳза боз паём деҳ."
        )


async def main() -> None:
    await start_web_server(PORT)
    asyncio.create_task(auto_talk_loop())
    asyncio.create_task(channel_link_loop())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

        
