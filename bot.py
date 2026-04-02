import os
import logging
import tempfile
from datetime import datetime
from telegram import Update, constants, ReplyParameters, BotCommand, ForceReply
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import edge_tts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

VOICE_MAP = {
    "male": {
        "km": "km-KH-PisethNeural",
        "en": "en-US-GuyNeural",
        "th": "th-TH-NiwatNeural",
        "ar": "ar-SA-HamedNeural",
        "zh": "zh-CN-YunxiNeural",
        "ja": "ja-JP-KeitaNeural",
        "ko": "ko-KR-InJoonNeural",
        "ru": "ru-RU-DmitryNeural",
        "fr": "fr-FR-HenriNeural",
        "es": "es-ES-AlvaroNeural",
        "vi": "vi-VN-NamMinhNeural",
    },
    "female": {
        "km": "km-KH-SreymomNeural",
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
    },
}

stats = {
    "started_at": datetime.now(),
    "total_voice": 0,
    "users": {},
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

async def post_init(application):
    await application.bot.set_my_commands([
        BotCommand("start", "ចាប់ផ្តើម / Start bot"),
        BotCommand("male", "ប្តូរទៅ សំឡេងប្រុស"),
        BotCommand("female", "ប្តូរទៅ សំឡេងស្រី"),
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    name = user.first_name
    stats["users"][user.id] = user.full_name or name
    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.TYPING)
    await update.message.reply_text(
        f"សួស្តី {name}\n\n"
        "ខ្ញុំជា Text to Voice Bot\n\n"
        "គ្រាន់តែ សរសេរអក្សរណាមួយ ហើយ ខ្ញុំនឹងបំប្លែងជាសំឡេងដោយស្វ័យប្រវត្តិ។",
        reply_markup=ForceReply(selective=True),
    )

async def set_male(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["gender"] = "male"
    await update.message.reply_text("✅ បានកំណត់ជា សំឡេងប្រុស")

async def set_female(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["gender"] = "female"
    await update.message.reply_text("✅ បានកំណត់ជា សំឡេងស្រី")

async def see(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id != ADMIN_ID:
        await update.message.reply_text("⛔ អ្នកមិនមានសិទ្ធិប្រើ command នេះទេ។")
        return

    total_users = len(stats["users"])

    if not stats["users"]:
        await update.message.reply_text("👥 គ្មានអ្នកប្រើប្រាស់នៅឡើយ។")
        return

    lines = [f"អ្នកប្រើប្រាស់សរុប: {total_users} នាក់\n"]
    lines.append("=" * 30)
    for i, (uid, name) in enumerate(stats["users"].items(), 1):
        lines.append(f"{i}. {name}")
        lines.append(f"   ID: {uid}")
    lines.append("=" * 30)

    content = "\n".join(lines).encode("utf-8")
    file_obj = tempfile.NamedTemporaryFile(suffix=".txt", delete=False)
    file_obj.write(content)
    file_obj.close()

    with open(file_obj.name, "rb") as f:
        await update.message.reply_document(
            document=f,
            filename="users.txt",
            caption=f"👥 អ្នកប្រើប្រាស់សរុប: {total_users} នាក់",
        )

    os.unlink(file_obj.name)

async def text_to_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    lang = detect_language(text)
    gender = context.user_data.get("gender", "female")
    voice = VOICE_MAP[gender].get(lang, VOICE_MAP[gender]["en"])

    stats["users"][user.id] = user.full_name or user.first_name

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        communicate = edge_tts.Communicate(text, voice)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name

        await communicate.save(tmp_path)

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(
                voice=audio_file,
                reply_parameters=ReplyParameters(
                    message_id=update.message.message_id,
                )
            )

        stats["total_voice"] += 1
        os.unlink(tmp_path)

    except Exception as e:
        logging.error(f"Error in text_to_voice: {e}", exc_info=True)
        await update.message.reply_text("មានបញ្ហា សូមសាកល្បងម្ដងទៀត។")

app = ApplicationBuilder().token(TOKEN).post_init(post_init).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("male", set_male))
app.add_handler(CommandHandler("female", set_female))
app.add_handler(CommandHandler("see", see))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
app.run_polling(drop_pending_updates=True, allowed_updates=Update.ALL_TYPES)
