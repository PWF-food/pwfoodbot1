import os
import csv
import random
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ================= CONFIG =================
TOKEN = "8192396728:AAF1SXoDWXTrqPT4csmE09rL_ZM00t9W6Zg"
DATA_FOLDER = "/home/PWF/dati_utilizzo"
USO_FILE = f"{DATA_FOLDER}/uso_bot.csv"
FEEDBACK_FILE = f"{DATA_FOLDER}/feedback.csv"

# ============== FILE SYSTEM ===============
if not os.path.exists(DATA_FOLDER):
    os.makedirs(DATA_FOLDER)

if not os.path.exists(USO_FILE):
    with open(USO_FILE, "w", encoding="utf-8") as f:
        f.write("chat_id,username,allenamento,ingredienti,quantita,data\n")

if not os.path.exists(FEEDBACK_FILE):
    with open(FEEDBACK_FILE, "w", encoding="utf-8") as f:
        f.write("chat_id,username,feedback,data\n")

user_state = {}

# ================= START ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    user_state[chat_id] = {
        "allenamento": None,
        "ingredienti": [],
        "fase": "allenamento",
    }

    keyboard = [
        [InlineKeyboardButton("🏋️ Palestra / Forza", callback_data="Palestra")],
        [InlineKeyboardButton("🏃 Cardio", callback_data="Cardio")],
        [InlineKeyboardButton("🤸 Corpo libero", callback_data="Corpo libero")],
        [InlineKeyboardButton("🧘 Funzionale / Pilates", callback_data="Funzionale")],
        [InlineKeyboardButton("😴 Riposo", callback_data="Riposo")],
    ]

    await update.message.reply_text(
        "Ciao! 👋\nChe tipo di allenamento hai fatto oggi?",
        reply_markup=InlineKeyboardMarkup(keyboard),
    )

# =============== BUTTON ===================
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    chat_id = query.from_user.id
    await query.answer()

    if query.data in ["Palestra", "Cardio", "Corpo libero", "Funzionale", "Riposo"]:
        user_state[chat_id]["allenamento"] = query.data
        user_state[chat_id]["fase"] = "ingrediente"
        await query.edit_message_text(
            "Perfetto 👍\nScrivi un ingrediente che hai in frigo:"
        )

    elif query.data in ["Molto", "Abbastanza", "Poco"]:
        with open(FEEDBACK_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(
                [
                    chat_id,
                    query.from_user.username,
                    query.data,
                    datetime.now(),
                ]
            )

        await query.edit_message_text(
            f"Grazie per il feedback! 🙏\nHai valutato la ricetta come: *{query.data}*",
            parse_mode="Markdown",
        )

# ============ MESSAGE HANDLER =============
async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    text = update.message.text.lower().strip()

    if chat_id not in user_state:
        await update.message.reply_text("Scrivi /start per iniziare.")
        return

    fase = user_state[chat_id]["fase"]

    if fase == "ingrediente":
        user_state[chat_id]["ingredienti"].append(text)
        user_state[chat_id]["fase"] = "altro"
        await update.message.reply_text("Hai un altro ingrediente? (sì / no)")

    elif fase == "altro":
        if text in ["sì", "si"]:
            user_state[chat_id]["fase"] = "ingrediente"
            await update.message.reply_text("Scrivi il prossimo ingrediente:")
        elif text == "no":
            allenamento = user_state[chat_id]["allenamento"]
            ingredienti = user_state[chat_id]["ingredienti"]

            ricetta, quantita = genera_ricetta(allenamento, ingredienti)

            salva_utilizzo(
                chat_id,
                update.message.from_user.username,
                allenamento,
                ingredienti,
                quantita,
            )

            await update.message.reply_text(ricetta)

            keyboard = [
                [InlineKeyboardButton("Molto", callback_data="Molto")],
                [InlineKeyboardButton("Abbastanza", callback_data="Abbastanza")],
                [InlineKeyboardButton("Poco", callback_data="Poco")],
            ]

            await update.message.reply_text(
                "👉 Quanto ti è stata utile la ricetta-consiglio fornita?",
                reply_markup=InlineKeyboardMarkup(keyboard),
            )

            user_state[chat_id]["fase"] = "feedback"
        else:
            await update.message.reply_text("Rispondi solo con sì o no 🙂")

# ============== SALVATAGGIO ===============
def salva_utilizzo(chat_id, username, allenamento, ingredienti, quantita):
    with open(USO_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                chat_id,
                username,
                allenamento,
                "|".join(ingredienti),
                "|".join(quantita),
                datetime.now(),
            ]
        )

# ============ LOGICA RICETTA ==============
def categoria(ingrediente):
    if ingrediente in ["uova", "pollo", "tonno", "yogurt", "legumi", "prosciutto"]:
        return "proteine"
    if ingrediente in ["riso", "pasta", "pane", "patate", "cous cous"]:
        return "carbo"
    if ingrediente in ["insalata", "verdure", "pomodori", "zucchine"]:
        return "verdure"
    if ingrediente in ["olio", "burro", "frutta secca"]:
        return "grassi"
    return "altro"

def genera_ricetta(allenamento, ingredienti):
    tabelle = {
        "Palestra": {
            "proteine": ["2 palmi", "1 palmo e mezzo"],
            "carbo": ["2 pugni", "1 pugno e mezzo"],
            "verdure": ["2 manciate"],
            "grassi": ["1 cucchiaio"],
        },
        "Cardio": {
            "proteine": ["1 palmo"],
            "carbo": ["2 pugni"],
            "verdure": ["2 manciate"],
            "grassi": ["1 cucchiaio"],
        },
        "Corpo libero": {
            "proteine": ["1 palmo e mezzo"],
            "carbo": ["1 pugno e mezzo"],
            "verdure": ["1 manciata e mezzo"],
            "grassi": ["1 cucchiaio"],
        },
        "Funzionale": {
            "proteine": ["1 palmo e mezzo"],
            "carbo": ["1 pugno"],
            "verdure": ["2 manciate"],
            "grassi": ["1 cucchiaio"],
        },
        "Riposo": {
            "proteine": ["1 palmo"],
            "carbo": ["1 pugno"],
            "verdure": ["2 manciate"],
            "grassi": ["1 cucchiaio"],
        },
    }

    testo = (
        f"🍽 **PASTO POST-ALLENAMENTO**\n"
        f"Allenamento: {allenamento}\n\n"
    )

    quantita = []

    for ing in ingredienti:
        cat = categoria(ing)
        q = random.choice(tabelle[allenamento].get(cat, ["1 porzione"]))
        testo += f"- {ing.capitalize()} → {q}\n"
        quantita.append(q)

    testo += (
        "\n⏱ **Consiglio pratico**\n"
        "Consuma questo pasto idealmente **entro 60–90 minuti dalla fine dell’allenamento** "
        "per favorire recupero ed energia.\n"
    )

    return testo, quantita

# ================= AVVIO ==================
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(button_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))

app.run_polling()
