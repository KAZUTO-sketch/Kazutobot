import os
import logging
import asyncio
from telegram import Update, ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from groq import Groq
import nest_asyncio

nest_asyncio.apply()

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

TOKEN = os.getenv("TELEGRAM_TOKEN", "8971730271:AAGNYgccvo7-S7E2vB8SIdGzZ-nB93gD_e4")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

try:
    if GROQ_API_KEY:
        groq_client = Groq(api_key=GROQ_API_KEY)
    else:
        groq_client = None
except Exception as e:
    logger.error(f"Groq initialization error: {e}")
    groq_client = None

user_data_store = {}
leaderboard = {}
CHOOSING_CARD = 1

CARDS = {
    "Card 1: Cyber Ninja": "Abilities: Stealth, Hacking, Katana Mastery. Power: 85",
    "Card 2: Tech Mage": "Abilities: Spell Casting, Digital Manipulation, Shield. Power: 88",
    "Card 3: Bio Mech": "Abilities: Super Strength, Regeneration, Laser Cannon. Power: 92"
}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f"Hello {user.first_name}! Main ek AI-Powered Bot hoon.\n\n"
        "Commands:\n"
        "/ai [prompt] - Groq AI se baat karein\n"
        "/claim_card - Ek special card select karein\n"
        "/my_cards - Apne claimed cards dekhein\n"
        "/leaderboard - Top users ki list dekhein"
    )

async def ai_chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not groq_client:
        await update.message.reply_text("Groq AI configuration missing on server.")
        return
        
    prompt = " ".join(context.args)
    if not prompt:
        await update.message.reply_text("Kripya command ke saath apna sawal bhi likhein.\nExample: `/ai Taj Mahal kahan hai?`")
        return

    sending_msg = await update.message.reply_text("AI soch raha hai...")
    
    try:
        chat_completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama3-8b-8192",
        )
        reply = chat_completion.choices[0].message.content
        await sending_msg.edit_text(reply)
    except Exception as e:
        logger.error(f"Groq API Error: {e}")
        await sending_msg.edit_text("Sorry, AI response generate karne mein error aaya.")

async def claim_card_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    reply_keyboard = [[card] for card in CARDS.keys()]
    await update.message.reply_text(
        "Niche diye gaye cards mein se ek card chunein:",
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True, resize_keyboard=True)
    )
    return CHOOSING_CARD

async def claim_card_finish(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    selected_card = update.message.text

    if selected_card not in CARDS:
        await update.message.reply_text("Invalid selection. Kripya menu se hi chunein.", reply_markup=ReplyKeyboardRemove())
        return ConversationHandler.END

    if user_id not in user_data_store:
        user_data_store[user_id] = {"name": user_name, "cards": []}
    
    if selected_card in user_data_store[user_id]["cards"]:
        await update.message.reply_text(f"Aapke paas pehle se hi **{selected_card}** hai!", reply_markup=ReplyKeyboardRemove())
    else:
        user_data_store[user_id]["cards"].append(selected_card)
        leaderboard[user_name] = leaderboard.get(user_name, 0) + 10
        
        await update.message.reply_text(
            f"🎉 Success! Aapne **{selected_card}** claim kar liya hai!\n\n"
            f"ℹ️ {CARDS[selected_card]}\n"
            f"Score +10 added to Leaderboard!",
            reply_markup=ReplyKeyboardRemove()
        )

    return ConversationHandler.END

async def cancel_card(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Card selection cancelled.", reply_markup=ReplyKeyboardRemove())
    return ConversationHandler.END

async def my_cards(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in user_data_store or not user_data_store[user_id]["cards"]:
        await update.message.reply_text("Aapke paas abhi koi card nahi hai. /claim_card use karein.")
        return

    cards_list = "\n".join([f"🔹 {card}" for card in user_data_store[user_id]["cards"]])
    await update.message.reply_text(f"🃏 **Aapke Cards:**\n\n{cards_list}")

async def show_leaderboard(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not leaderboard:
        await update.message.reply_text("Leaderboard abhi khali hai. Pehle cards claim karein!")
        return

    sorted_lb = sorted(leaderboard.items(), key=lambda item: item[1], reverse=True)
    lb_text = "🏆 **Leaderboard Top Scores** 🏆\n\n"
    for index, (name, score) in enumerate(sorted_lb[:10], start=1):
        lb_text += f"{index}. {name} — {score} pts\n"
        
    await update.message.reply_text(lb_text)

def main():
    application = Application.builder().token(TOKEN).build()

    card_conv = ConversationHandler(
        entry_points=[CommandHandler("claim_card", claim_card_start)],
        states={CHOOSING_CARD: [MessageHandler(filters.TEXT & ~filters.COMMAND, claim_card_finish)]},
        fallbacks=[CommandHandler("cancel", cancel_card)]
    )

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("ai", ai_chat))
    application.add_handler(card_conv)
    application.add_handler(CommandHandler("my_cards", my_cards))
    application.add_handler(CommandHandler("leaderboard", show_leaderboard))

    logger.info("Bot starting...")
    application.run_polling(drop_pending_updates=True)

if __name__ == '__main__':
    main()
