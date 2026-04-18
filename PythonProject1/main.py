from google import genai
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

TOKEN = "8744544600:AAHyvaITCZA_8j_32-J6aaQnSj6neM2y6wU"
GEMINI_KEY = "AIzaSyDvTjxbms0SgBBrcGU-uOXJqfIbOw44ofs"

client = genai.Client(api_key=GEMINI_KEY)
users = {}

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [["▶️ Старт"]],
    resize_keyboard=True
)

WORK_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["🤝 Ввічливіше", "🔥 Впевненіше"],
        ["⚡ Quick Fix", "🌐 Переклад"],
        ["📝 Нове повідомлення"]
    ],
    resize_keyboard=True
)


def get_user(user_id):
    if user_id not in users:
        users[user_id] = {
            "last_text": "",
            "waiting_new": False
        }
    return users[user_id]


def ask_ai(prompt):
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt
        )
        return response.text if response.text else "Немає відповіді."
    except Exception as e:
        return f"Помилка: {e}"


async def send_long_message(update, text, reply_markup=None):
    limit = 3500
    parts = [text[i:i + limit] for i in range(0, len(text), limit)]

    for i, part in enumerate(parts):
        if i == len(parts) - 1:
            await update.message.reply_text(part, reply_markup=reply_markup)
        else:
            await update.message.reply_text(part)


def build_analysis_prompt(text):
    return f"""
You are TalkBoost, an AI communication coach.

Analyze the user's message and reply ONLY in Ukrainian.
Keep the answer practical, not too long, and easy to understand.

Your task:
1. Give a short general score.
2. Show what is good.
3. Show what is weak.
4. Explain sentence by sentence or phrase by phrase what sounds weak, awkward, unclear, too soft, or not confident enough.
5. Explain why your improved version is better.
6. Rewrite the message in a stronger, clearer, more natural way.
7. If the message is written on 9/10 then write that the user is well done

Use this structure:

1. Оцінка:
- Впевненість: X/10
- Ясність: X/10
- Ввічливість: X/10

2. Що добре:
- ...

3. Що слабке:
- ...

4. Розбір:
- "..." — чому це слабко / не дуже вдало
- "..." — чому краще змінити

5. Чому кращий варіант сильніший:
- ...

6. Кращий варіант:
...

Message:
{text}
""".strip()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = get_user(update.effective_user.id)
    user["waiting_new"] = False
    await update.message.reply_text(
        "Привіт! Я TalkBoost 🤖\nНатисни «Старт», щоб почати.",
        reply_markup=MAIN_KEYBOARD
    )


async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    user = get_user(update.effective_user.id)

    if text == "▶️ Старт":
        user["waiting_new"] = True
        await update.message.reply_text(
            "Надішли повідомлення, яке треба проаналізувати ✍️",
            reply_markup=WORK_KEYBOARD
        )
        return

    if text == "📝 Нове повідомлення":
        user["waiting_new"] = True
        user["last_text"] = ""
        await update.message.reply_text(
            "Добре, надсилай нове повідомлення ✍️",
            reply_markup=WORK_KEYBOARD
        )
        return

    if text in ["🤝 Ввічливіше", "🔥 Впевненіше", "⚡ Quick Fix", "🌐 Переклад"]:
        last = user["last_text"]

        if not last:
            await update.message.reply_text(
                "Спочатку натисни «Старт» і надішли текст.",
                reply_markup=WORK_KEYBOARD
            )
            return

        if text == "🤝 Ввічливіше":
            prompt = f"Перепиши це повідомлення українською більш ввічливо, природно і коротко:\n\n{last}"
        elif text == "🔥 Впевненіше":
            prompt = f"Перепиши це повідомлення українською більш впевнено, чітко і природно, але не грубо:\n\n{last}"
        elif text == "🌐 Переклад":
            prompt = f"Переклади цей текст між українською та англійською. Якщо текст українською — переклади англійською. Якщо англійською — переклади українською:\n\n{last}"
        else:
            prompt = f"Швидко покращ це повідомлення українською: зроби його яснішим, природнішим і сильнішим:\n\n{last}"

        result = ask_ai(prompt)
        await send_long_message(update, result, reply_markup=WORK_KEYBOARD)
        return

    if not user["waiting_new"] and not user["last_text"]:
        await update.message.reply_text(
            "Спочатку натисни «Старт».",
            reply_markup=MAIN_KEYBOARD
        )
        return

    user["last_text"] = text
    user["waiting_new"] = False

    await update.message.reply_text("Аналізую...")

    prompt = build_analysis_prompt(text)
    result = ask_ai(prompt)

    await send_long_message(update, result, reply_markup=WORK_KEYBOARD)


def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))

    print("Бот запущений")
    app.run_polling()


if __name__ == "__main__":
    main()