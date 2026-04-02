import os
import tempfile
from telegram import Update, constants
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from gtts import gTTS

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

def detect_language(text: str) -> str | None:
    for ch in text:
        cp = ord(ch)
        if 0x1780 <= cp <= 0x17FF:
            return "km"
        if 0x0E00 <= cp <= 0x0E7F:
            return "th"
        if 0x0600 <= cp <= 0x06FF:
            return "ar"
        if 0x4E00 <= cp <= 0x9FFF:
            return "zh-cn"
        if 0x3040 <= cp <= 0x30FF:
            return "ja"
        if 0xAC00 <= cp <= 0xD7AF:
            return "ko"
        if 0x0400 <= cp <= 0x04FF:
            return "ru"
    return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.TYPING)
    await update.message.reply_text(
        "Hello! I'm a Text-to-Voice bot.\n\n"
        "Just send me any text and I'll convert it to a voice message.\n\n"
        "I auto-detect Khmer, Thai, Arabic, Chinese, Japanese, Korean, and Russian.\n\n"
        "You can also manually set a language:\n"
        "/lang <code>  (e.g. /lang km, /lang en, /lang fr, /lang es)"
    )

async def set_language(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.args:
        lang = context.args[0].lower()
        context.user_data["lang"] = lang
        await update.message.reply_text(f"Language set to: {lang}")
    else:
        current = context.user_data.get("lang", "auto")
        await update.message.reply_text(
            f"Current language: {current}\n"
            "Usage: /lang <code>  (e.g. en, km, fr, es, zh-cn)\n"
            "Use /lang auto to re-enable auto-detection."
        )

async def text_to_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_lang = context.user_data.get("lang", "auto")

    if user_lang == "auto":
        lang = detect_language(text) or "en"
    else:
        lang = user_lang

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        tts = gTTS(text=text, lang=lang)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tts.save(tmp.name)
            tmp_path = tmp.name

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(voice=audio_file)

        os.unlink(tmp_path)

    except ValueError:
        await update.message.reply_text(f"Language '{lang}' is not supported. Use /lang en to reset to English.")
    except Exception:
        await update.message.reply_text("Sorry, I couldn't convert that text. Please try again.")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("lang", set_language))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
app.run_polling()
