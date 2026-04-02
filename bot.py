import os
import tempfile
from telegram import Update, constants
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from gtts import gTTS

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.TYPING)
    await update.message.reply_text(
        "Hello! I'm a Text-to-Voice bot.\n\n"
        "Just send me any text and I'll convert it to a voice message.\n\n"
        "You can also use: /lang <code> to set the language (default: en)\n"
        "Example: /lang km for Khmer, /lang fr for French, /lang es for Spanish"
    )

async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        lang = context.args[0].lower()
        context.user_data["lang"] = lang
        await update.message.reply_text(f"Language set to: {lang}")
    else:
        current = context.user_data.get("lang", "en")
        await update.message.reply_text(f"Current language: {current}\nUsage: /lang <code>  (e.g. en, km, fr, es, zh-cn)")

async def text_to_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    lang = context.user_data.get("lang", "en")

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        tts = gTTS(text=text, lang=lang)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tts.save(tmp.name)
            tmp_path = tmp.name

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(voice=audio_file)

        os.unlink(tmp_path)

    except ValueError as e:
        await update.message.reply_text(f"Language '{lang}' is not supported. Use /lang en to reset to English.")
    except Exception as e:
        await update.message.reply_text("Sorry, I couldn't convert that text. Please try again.")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("lang", set_language))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
app.run_polling()
