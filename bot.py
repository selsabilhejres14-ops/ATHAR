import os
import sqlite3
import logging
from datetime import time
from zoneinfo import ZoneInfo

from telegram import (
    Update, InlineKeyboardButton, InlineKeyboardMarkup,
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler, ContextTypes,
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
TIMEZONE = os.getenv("TIMEZONE", "Europe/Vienna")
DB_PATH = os.getenv("DB_PATH", "athar.sqlite3")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
log = logging.getLogger("athar")

# نصوص أذكار مختارة. يمكن توسيعها لاحقاً ومراجعتها قبل النشر.
ADHKAR = {
    "morning": [
        "أصبحنا وأصبح الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير.",
        "اللهم بك أصبحنا وبك أمسينا وبك نحيا وبك نموت وإليك النشور.",
        "رضيت بالله رباً، وبالإسلام ديناً، وبمحمد ﷺ نبياً.",
        "اللهم إني أسألك العفو والعافية في الدنيا والآخرة.",
    ],
    "evening": [
        "أمسينا وأمسى الملك لله، والحمد لله، لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير.",
        "اللهم بك أمسينا وبك أصبحنا وبك نحيا وبك نموت وإليك المصير.",
        "رضيت بالله رباً، وبالإسلام ديناً، وبمحمد ﷺ نبياً.",
        "اللهم إني أسألك العفو والعافية في الدنيا والآخرة.",
    ],
}

def db():
    con = sqlite3.connect(DB_PATH)
    con.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            reminders INTEGER NOT NULL DEFAULT 0
        )
    """)
    con.commit()
    return con

def remember_user(user_id: int):
    with db() as con:
        con.execute("INSERT OR IGNORE INTO users(user_id) VALUES (?)", (user_id,))

def set_reminders(user_id: int, enabled: bool):
    remember_user(user_id)
    with db() as con:
        con.execute("UPDATE users SET reminders=? WHERE user_id=?", (1 if enabled else 0, user_id))

def reminder_users():
    with db() as con:
        return [r[0] for r in con.execute("SELECT user_id FROM users WHERE reminders=1").fetchall()]

def home_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📿 المسبحة الإلكترونية", callback_data="tasbeeh"),
         InlineKeyboardButton("🤍 الاستغفار", callback_data="istighfar")],
        [InlineKeyboardButton("🌿 الصلاة على النبي ﷺ", callback_data="salawat")],
        [InlineKeyboardButton("🌅 أذكار الصباح", callback_data="morning"),
         InlineKeyboardButton("🌙 أذكار المساء", callback_data="evening")],
        [InlineKeyboardButton("🔔 التذكير اليومي", callback_data="reminders")],
        [InlineKeyboardButton("ℹ️ عن أَثَر", callback_data="about")],
    ])

WELCOME = (
    "أهلاً بك في أَثَر 🤍\n\n"
    "مساحة هادئة للذكر والاستغفار والصلاة على النبي ﷺ.\n"
    "اجعل لسانك رطباً بذكر الله، واترك أثراً طيباً أينما كنت.\n\n"
    "اختر ما تحب أن تبدأ به:"
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    remember_user(update.effective_user.id)
    context.user_data.setdefault("tasbeeh_count", 0)
    await update.message.reply_text(WELCOME, reply_markup=home_keyboard())

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "استخدم /start لفتح القائمة الرئيسية.\n"
        "من القائمة يمكنك التسبيح وقراءة الأذكار وتفعيل التذكير اليومي."
    )

async def send_reminder(context: ContextTypes.DEFAULT_TYPE):
    for uid in reminder_users():
        try:
            await context.bot.send_message(
                chat_id=uid,
                text="🤍 تذكير لطيف من أَثَر\nخذ لحظة لذكر الله والصلاة على النبي ﷺ."
            )
        except Exception as exc:
            log.warning("Could not send reminder to %s: %s", uid, exc)

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    remember_user(uid)
    data = q.data

    if data == "home":
        await q.edit_message_text(WELCOME, reply_markup=home_keyboard())
    elif data == "tasbeeh":
        context.user_data.setdefault("tasbeeh_count", 0)
        n = context.user_data["tasbeeh_count"]
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("سبحان الله 📿", callback_data="count")],
            [InlineKeyboardButton("إعادة العداد ↺", callback_data="reset")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text(f"📿 مسبحتك الإلكترونية\n\nعدد التسبيحات: {n}\n\nابدأ الذكر بهدوء 🤍", reply_markup=kb)
    elif data == "count":
        context.user_data["tasbeeh_count"] = context.user_data.get("tasbeeh_count", 0) + 1
        n = context.user_data["tasbeeh_count"]
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("سبحان الله 📿", callback_data="count")],
            [InlineKeyboardButton("إعادة العداد ↺", callback_data="reset")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text(f"📿 مسبحتك الإلكترونية\n\nعدد التسبيحات: {n}\n\nتقبّل الله ذكرك 🤍", reply_markup=kb)
    elif data == "reset":
        context.user_data["tasbeeh_count"] = 0
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("سبحان الله 📿", callback_data="count")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text("تم تصفير العداد.\n\nعدد التسبيحات: 0", reply_markup=kb)
    elif data == "istighfar":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("استغفر الله العظيم", callback_data="istighfar_count")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text("🤍 باب الاستغفار\n\nاستغفر الله العظيم وأتوب إليه.", reply_markup=kb)
    elif data == "istighfar_count":
        context.user_data["istighfar_count"] = context.user_data.get("istighfar_count", 0) + 1
        n = context.user_data["istighfar_count"]
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("استغفر الله العظيم", callback_data="istighfar_count")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text(f"🤍 استغفر الله العظيم وأتوب إليه\n\nعدد مرات الاستغفار: {n}", reply_markup=kb)
    elif data == "salawat":
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")]])
        await q.edit_message_text(
            "🌿 الصلاة على النبي ﷺ\n\nاللهم صلِّ وسلم وبارك على نبينا محمد.",
            reply_markup=kb
        )
    elif data in ("morning", "evening"):
        title = "🌅 أذكار الصباح" if data == "morning" else "🌙 أذكار المساء"
        entries = ADHKAR[data]
        body = title + "\n\n" + "\n\n".join(f"• {x}" for x in entries)
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")]])
        await q.edit_message_text(body, reply_markup=kb)
    elif data == "reminders":
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("تفعيل التذكير 🔔", callback_data="rem_on")],
            [InlineKeyboardButton("إيقاف التذكير", callback_data="rem_off")],
            [InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")],
        ])
        await q.edit_message_text(
            "🔔 التذكير اليومي\n\n"
            "عند التفعيل، يصلك تذكير من أَثَر مرتين يومياً: صباحاً ومساءً.\n"
            f"المنطقة الزمنية الحالية: {TIMEZONE}",
            reply_markup=kb
        )
    elif data == "rem_on":
        set_reminders(uid, True)
        await q.edit_message_text(
            "تم تفعيل التذكير اليومي 🤍\nسيصلك تذكير صباحاً ومساءً.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")]])
        )
    elif data == "rem_off":
        set_reminders(uid, False)
        await q.edit_message_text(
            "تم إيقاف التذكير اليومي.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")]])
        )
    elif data == "about":
        await q.edit_message_text(
            "أَثَر | ATHAR 🤍\n\n"
            "رفيق بسيط للذكر والاستغفار والصلاة على النبي ﷺ.\n"
            "نسأل الله أن يجعلنا وإياكم من الذاكرين.",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ القائمة الرئيسية", callback_data="home")]])
        )

def main():
    if not BOT_TOKEN:
        raise RuntimeError("يرجى إضافة BOT_TOKEN في متغيرات البيئة قبل التشغيل.")
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(button_handler))
    tz = ZoneInfo(TIMEZONE)
    app.job_queue.run_daily(send_reminder, time=time(hour=8, minute=0, tzinfo=tz), name="morning_reminder")
    app.job_queue.run_daily(send_reminder, time=time(hour=20, minute=0, tzinfo=tz), name="evening_reminder")
    log.info("ATHAR bot is running.")
    app.run_polling()

if __name__ == "__main__":
    main()