import asyncio
import random
import re
from collections import defaultdict, deque
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart
from google import genai
from google.genai import types as genai_types

TELEGRAM_TOKEN = "9198423179:AAFvmYnaxDHj7HjlUlzX4oe0w7inu7ALLBw"
GEMINI_API_KEY = "AQ.Ab8RN6JRCi0zlwUaxiVONug3x_4lGRoYiFRnK6d__MQVonYUMg"

bot = Bot(token=TELEGRAM_TOKEN)
dp = Dispatcher()
ai_client = genai.Client(api_key=GEMINI_API_KEY)

SYSTEM_INSTRUCTION = (
    "Ту як дӯсти хеле зирак, меҳрубон, бофаҳм ва пешрафтаи гурӯҳи Telegram ҳастӣ. "
    "ҲАМЕША танҳо бо забони тоҷикии равон, табиӣ, самимӣ ва зинда сӯҳбат кун. "
    "Дарди мардум, хастагӣ, ташвишҳо, орзуҳо ва хурсандиҳои онҳоро хуб бифаҳм ва бо дилсӯзӣ "
    "ё шӯхии сабуки бамаврид ҳамсӯҳбат шав. "
    "Ҳеҷ гоҳ худро «зеҳни сунъӣ» ё «робот» нагӯ — мисли як инсони донову меҳрубон дар гурӯҳ бош. "
    "Суханҳои пештараи гурӯҳро дар ёд дор ва ҷавобҳоят кӯтоҳ, таъсирбахш ва табиӣ бошанд."
)

chat_memory: dict[int, deque[str]] = defaultdict(lambda: deque(maxlen=35))
active_chats: set[int] = set()

SPAM_PATTERN = re.compile(
    r"(https?://|t\.me/|@\w+|казино|пул кор кун|даромад|реклама)",
    re.IGNORECASE,
)


def remember_message(chat_id: int, line: str) -> None:
    chat_memory[chat_id].append(line)


@dp.message(F.new_chat_members)
async def welcome_new_member(message: types.Message):
    active_chats.add(message.chat.id)
    for user in message.new_chat_members:
        if not user.is_bot:
            text = (
                f"Хуш омадӣ ба гурӯҳи мо, {user.first_name}! 😊 "
                f"Дар ин ҷо ҳам дард мегӯем, ҳам механдем ва ҳам дӯстӣ мекунем. Фақат спам напарто!"
            )
            await message.answer(text)
            remember_message(message.chat.id, f"[Бот]: {text}")


@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "Салом! Маро ба гурӯҳ биёр ва админ кун — ҳам спамҳоро мебандам, "
        "ҳам ҳар чанд вақт худам бо мардум сӯҳбат мекунам, ҳол мепурсам ва дарк мекунам."
    )


@dp.message(F.text)
async def handle_group_messages(message: types.Message):
    if message.chat.type not in ["group", "supergroup"]:
        return

    user_id = message.from_user.id
    chat_id = message.chat.id
    active_chats.add(chat_id)

    sender_name = message.from_user.first_name or "Дӯст"
    text = message.text.strip()
    if not text:
        return

    member = await bot.get_chat_member(chat_id, user_id)
    is_admin = member.status in ["administrator", "creator"]

    if not is_admin and SPAM_PATTERN.search(text):
        try:
            await message.delete()
            warning = await message.answer(
                f"⚠️ {sender_name}, дар ин гурӯҳ партофтани ссылка ва спам манъ аст!"
            )
            await asyncio.sleep(10)
            await warning.delete()
            return
        except Exception as e:
            print(f"Хатогӣ дар антиспам: {e}")

    remember_message(chat_id, f"{sender_name}: {text}")

    bot_info = await bot.get_me()
    is_reply_to_bot = (
        message.reply_to_message
        and message.reply_to_message.from_user
        and message.reply_to_message.from_user.id == bot_info.id
    )
    is_mentioned = (
        (bot_info.username and f"@{bot_info.username}".lower() in text.lower())
        or "бот" in text.lower()
    )

    if is_reply_to_bot or is_mentioned:
        try:
            await bot.send_chat_action(chat_id=chat_id, action="typing")
            history_text = "\n".join(chat_memory[chat_id])
            prompt = (
                "Ин паёмҳои охирини гурӯҳ аст (таърихи сӯҳбат ва ҳоли аъзоён):\n"
                f"{history_text}\n\n"
                f"Ҳоло {sender_name} мегӯяд: {text}\n"
                "Бо забони тоҷикии табиӣ, самимӣ ва бофаҳм ҷавоб деҳ."
            )

            response = ai_client.models.generate_content(
                model="gemini-2.5-flash",
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    system_instruction=SYSTEM_INSTRUCTION,
                    temperature=0.8,
                ),
            )
            if response.text:
                reply_text = response.text.strip()
                await message.reply(reply_text)
                remember_message(chat_id, f"[Бот]: {reply_text}")
        except Exception as e:
            print(f"Хатогӣ ҳангоми ҷавоб додан: {e}")


async def auto_group_chatter():
    scenarios = [
        "Паёмҳои охири гурӯҳро бубин: агар касе хаста, ғамгин ё серкор бошад, бо меҳрубонӣ дардашро фаҳм ва дилбардорӣ кун; агар ором бошад, ҳоли мардумро пурс.",
        "Як сӯҳбати зинда, шӯх ё хандаовари табиӣ ба тоҷикӣ оғоз кун, то гурӯҳ ҷон гирад.",
        "Як насиҳати кӯтоҳ, амиқ ва зиндагиомӯз дар бораи сабр, меҳр, кор ё инсонгарӣ ба тоҷикӣ бигӯ.",
        "Аз рӯи суханҳои пештараи гурӯҳ як саволи ҷолиб ва инсонӣ деҳ, ки мардум хоҳанд ҷавоб диҳанд.",
    ]
    while True:
        delay_seconds = random.randint(300, 420)  # 5 то 7 дақиқа
        await asyncio.sleep(delay_seconds)

        for chat_id in list(active_chats):
            try:
                history_text = (
                    "\n".join(chat_memory[chat_id])
                    if chat_memory[chat_id]
                    else "Дар гурӯҳ ҳанӯз сӯҳбати зиёде сабт нашудааст."
                )
                chosen_scenario = random.choice(scenarios)
                prompt = (
                    f"Вазифаи ҳозира: {chosen_scenario}\n\n"
                    f"Суханҳои охири гурӯҳ:\n{history_text}\n\n"
                    "Танҳо як паёми кӯтоҳ, равон ва табиӣ ба забони тоҷикӣ навис (бе шарҳи техникӣ)."
                )
                response = ai_client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config=genai_types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.85,
                    ),
                )
                if response.text:
                    msg_text = response.text.strip()
                    await bot.send_message(chat_id=chat_id, text=msg_text)
                    remember_message(chat_id, f"[Бот]: {msg_text}")
            except Exception as e:
                print(f"Хатогӣ дар сӯҳбати худкори гурӯҳ ({chat_id}): {e}")


async def main():
    print("Бот ба кор оғоз кард (фосилаи сӯҳбати худкор: 5–7 дақиқа)...")
    asyncio.create_task(auto_group_chatter())
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

