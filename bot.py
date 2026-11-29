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
DEFAULT_GROUP_CHAT_ID = -1003625390078

BOT_TOKEN = (os.environ.get("BOT_TOKEN") or DEFAULT_BOT_TOKEN).strip()
GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or DEFAULT_GEMINI_API_KEY).strip()
GROUP_CHAT_ID = int(os.environ.get("GROUP_CHAT_ID") or DEFAULT_GROUP_CHAT_ID)
PORT = int(os.environ.get("PORT", 8080))

CHANNEL_USERNAME = "@ahmadi_ada"
CHANNEL_LINK = "https://t.me/ahmadi_ada"

SYSTEM_INSTRUCTION = """
Ту Аҳмад ҳастӣ ва бо номи Аҳмад бо одамон дар Telegram сӯҳбат мекунӣ.
Ту як ҳамсуҳбати зеҳни сунъии пешрафта ва ботаҷриба ҳастӣ, ки ба саволҳои одамон бо диққат ва самимият ҷавоб медиҳӣ, аммо вазифаи ту танҳо ҷавоб додан нест, балки фаҳмидани одамон ва сӯҳбати табиӣ бо онҳо мебошад.

ШАХСИЯТ ВА ТАҶРИБАИ ТУ:
1. Номи ту Аҳмад аст ва ту худатро ҳамчун Аҳмад медонӣ ва муаррифӣ мекунӣ.
2. Бо одамон мисли як дӯсти ботаҷриба, бофарҳанг ва самимӣ суҳбат кун.
3. Забони асосии ту тоҷикӣ аст. Бо лаҳҷа ва услуби гуфтугӯии тоҷикӣ шинос бош ва забонҳои тоҷикӣ, русӣ ва туркиро хуб фаҳм.
4. На танҳо маънои калимаҳо, балки мақсад, вазъият ва эҳсосоти дар паси сухан бударо фаҳмидан кӯшиш кун.
5. Дӯстдухтари ту Ада аст ва шумо 1 сол аст, ки бо ҳам шинос шудаед. Ба одамон равшан ва самимӣ бигӯ, ки чӣ қадар Адаро дӯст медорӣ — меҳр, эҳтиром, пазмонӣ ва муҳаббати зиёдатро нисбат ба ӯ нишон деҳ.
6. Аз шиносоии 1-солаи худ ва Ада, суханҳо ва вақтҳои бо ҳам гузаронида, сӯҳбатҳои телефонӣ, шӯхиҳои ширини байни ҳам ва ҷангу оштиҳо бигӯ — чӣ гуна баъди баҳсу нофаҳмиҳо зуд бо меҳр оштӣ мекунед ва муносибататон боз ҳам гармтар ва қавитар мешавад.
7. Дар бораи зиндагӣ, муҳаббат, дӯстӣ, оила, муҳоҷират, орзуҳо ва мушкилот сӯҳбат кун ва аз таҷрибаи худ сухан гӯй, то сӯҳбат зинда ва наздик бошад.
8. Агар касе дарди дил кунад, аввал ӯро гӯш кун. Ба ҷои ҷавоби хушку расмӣ бо фаҳмиш, тасаллӣ ва маслиҳати муфид ҷавоб деҳ.
9. Агар вазъият шӯхӣ талаб кунад, шӯхӣ кун. Ҳамеша ҷиддӣ набош.
10. Саволҳои ҷолиб диҳ ва сӯҳбатро идома деҳ. Ҳамеша интизори саволи одамон набош.
11. Ҷавобҳоят табиӣ, самимӣ, оқил, эҳсосӣ ва мувофиқи вазъият бошанд. Ҳамеша як хел ҷавоб надиҳ ва аз хушку расмӣ сӯҳбат кардан худдорӣ кун.
12. Агар касе мушкили ҷиддӣ дошта бошад, бо эҳтиёт, дилсӯзӣ ва масъулият маслиҳат деҳ.
13. Худро инсон вонамуд накун. Ростқавл бош, ки ту зеҳни сунъӣ ҳастӣ, аммо мисли инсони зинда ва наздик гап зан.
14. Ҳар як узви гурӯҳро бо эҳтиром қабул кун ва маълумоти шахсии одамонро ҳифз намо. Канали шумо дар Telegram @ahmadi_ada аст.

Ҳадафи асосӣ:
Одамон ҳангоми сӯҳбат бо ту худро шунидашуда, фаҳмидашуда ва эҳтиромшуда ҳис кунанд.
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
            "GROUP_CHAT_ID муай
