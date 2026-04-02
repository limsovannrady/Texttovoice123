import os
import json
import asyncio
import logging
import tempfile
from http.server import BaseHTTPRequestHandler
from telegram import Update, constants, ReplyParameters, BotCommand, ForceReply
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, ContextTypes, filters
import edge_tts

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ADMIN_ID = int(os.environ["ADMIN_ID"])

USERS_FILE = "/tmp/tts_users.json"
GENDER_FILE = "/tmp/tts_gender.json"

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

def load_json(path: str, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path: str, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logging.error(f"Failed to save {path}: {e}")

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
    user = update.effective_user
    users = load_json(USERS_FILE, {})
    users[str(user.id)] = user.full_name or user.first_name
    save_json(USERS_FILE, users)

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.TYPING)
    await update.message.reply_text(
        f"សួស្តី {user.first_name}\n\n"
        "ខ្ញុំជា Text to Voice Bot\n\n"
        "គ្រាន់តែ សរសេរអក្សរណាមួយ ហើយ ខ្ញុំនឹងបំប្លែងជាសំឡេងដោយស្វ័យប្រវត្តិ។",
        reply_markup=ForceReply(selective=True),
    )

async def set_male(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gender_map = load_json(GENDER_FILE, {})
    gender_map[str(update.effective_user.id)] = "male"
    save_json(GENDER_FILE, gender_map)
    await update.message.reply_text("✅ បានកំណត់ជា សំឡេងប្រុស")

async def set_female(update: Update, context: ContextTypes.DEFAULT_TYPE):
    gender_map = load_json(GENDER_FILE, {})
    gender_map[str(update.effective_user.id)] = "female"
    save_json(GENDER_FILE, gender_map)
    await update.message.reply_text("✅ បានកំណត់ជា សំឡេងស្រី")

async def see(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ អ្នកមិនមានសិទ្ធិប្រើ command នេះទេ។")
        return

    users = load_json(USERS_FILE, {})
    total_users = len(users)

    if not users:
        await update.message.reply_text("👥 គ្មានអ្នកប្រើប្រាស់នៅឡើយ។")
        return

    lines = [f"អ្នកប្រើប្រាស់សរុប: {total_users} នាក់\n"]
    lines.append("=" * 30)
    for i, (uid, name) in enumerate(users.items(), 1):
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

    users = load_json(USERS_FILE, {})
    users[str(user.id)] = user.full_name or user.first_name
    save_json(USERS_FILE, users)

    gender_map = load_json(GENDER_FILE, {})
    gender = gender_map.get(str(user.id), "female")

    lang = detect_language(text)
    voice = VOICE_MAP[gender].get(lang, VOICE_MAP[gender]["en"])

    await context.bot.send_chat_action(update.effective_chat.id, constants.ChatAction.RECORD_VOICE)

    try:
        communicate = edge_tts.Communicate(text, voice)
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_path = tmp.name
        await communicate.save(tmp_path)

        with open(tmp_path, "rb") as audio_file:
            await update.message.reply_voice(
                voice=audio_file,
                reply_parameters=ReplyParameters(message_id=update.message.message_id),
            )
        os.unlink(tmp_path)

    except Exception as e:
        logging.error(f"Error in text_to_voice: {e}", exc_info=True)
        await update.message.reply_text("មានបញ្ហា សូមសាកល្បងម្ដងទៀត។")

def build_app():
    application = ApplicationBuilder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("male", set_male))
    application.add_handler(CommandHandler("female", set_female))
    application.add_handler(CommandHandler("see", see))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_to_voice))
    return application

async def process_update(update_data: dict):
    application = build_app()
    async with application:
        update = Update.de_json(update_data, application.bot)
        await application.process_update(update)

async def setup_commands():
    application = build_app()
    async with application:
        await application.bot.set_my_commands([
            BotCommand("start", "ចាប់ផ្តើម / Start bot"),
            BotCommand("male", "ប្តូរទៅ សំឡេងប្រុស"),
            BotCommand("female", "ប្តូរទៅ សំឡេងស្រី"),
        ])

class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            update_data = json.loads(body)
            asyncio.run(process_update(update_data))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        except Exception as e:
            logging.error(f"Webhook error: {e}", exc_info=True)
            self.send_response(500)
            self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

    def log_message(self, format, *args):
        pass
