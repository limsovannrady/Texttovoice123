import os
import tempfile
from telegram import Update, constants, ReplyParameters
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import edge_tts

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]

VOICE_MAP = {
    "km": "km-KH-PisethNeural",
    "en": "en-US-JennyNeural",
    "th": "th-TH-PremwadeeNeural",
    "ar": "ar-SA-ZariyahNeural",
    "zh": "zh-CN-XiaoxiaoNeural",
    "ja": "ja-JP-NanamiNeural",
    "ko": "ko-KR-SunHiNeural",
    "ru": "ru-RU-SvetlanaNeural",
    "fr": "fr-FR-DeniseNeural",
    "es": "es-ES-ElviraNeural",
    "vi": "vi-VN-HoaiMyNeural",
}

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
            return "zh"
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
        "គ្រាន់តែ សរសេរអក្សរណាមួយ ហើយ ខ្ញុំនឹងបំប្លែងជាសំឡេងច្បាស់ៗ ដោយស្វ័យប្រវត្តិ!\n\n"
        "Hello! Just send me any text and I will automatically convert it to a clear voice message!"
    )

async def text_to_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    lang = detect_language(text)
    voice = VOICE_MAP.get(lang, VOICE_MAP["en"])

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        communicate = edge_tts.Communicate(text, voice)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name

        await communicate.save(tmp_path)

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(
                voice=audio_file,
                caption="@limsovannardybot",
                reply_parameters=ReplyParameters(
                    message_id=update.message.message_id,
                    quote=True,
                    quote_text=text,
                )
            )

        os.unlink(tmp_path)

    except Exception:
        await update.message.reply_text("មានបញ្ហា សូមសាកល្បងម្ដងទៀត។ / Sorry, please try again.")

app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
app.run_polling()
