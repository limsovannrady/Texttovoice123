import os
import tempfile
from telegram import Update, constants
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
from gtts import gTTS

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

def detect_language(text: str) -> str:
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
    return "en"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.TYPING)
    await update.message.reply_text(
        "សួស្តី! ខ្ញុំជា Text-to-Voice Bot។\n\n"
        "គ្រាន់តែ សរសេរអក្សរណាមួយ ហើយ ខ្ញុំនឹងបំប្លែងជាសំឡេងដោយស្វ័យប្រវត្តិ!\n\n"
        "Hello! Just send me any text and I will automatically convert it to a voice message!"
    )

async def text_to_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    lang = detect_language(text)

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        tts = gTTS(text=text, lang=lang)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tts.save(tmp.name)
            tmp_path = tmp.name

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(voice=audio_file)

        os.unlink(tmp_path)

    except Exception:
        await update.message.reply_text("មានបញ្ហា សូមសាកល្បងម្ដងទៀត។ / Sorry, please try again.")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
app.run_polling()
