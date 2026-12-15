import os
import logging
import sqlite3
import datetime
import asyncio
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, ContextTypes

# ================== CONFIGURATION ==================
BOT_TOKEN = os.getenv("BOT_TOKEN", "9288501525:AAF5ygBKjrLF4HWEUCnzSNDyz010dV36WQQ")
ADMIN_ID = 8770641679
CHANNEL = "@romanhacker2"
GROUP = "@romanhackerchatgroup"
BUY_LINK = "https://t.me/blackhathacker404"
MENU_IMAGE = "https://files.catbox.moe/s0e8yh.png"
# ===================================================

logging.basicConfig(level=logging.INFO)

conn = sqlite3.connect('bot.db', check_same_thread=False)
c = conn.cursor()
c.execute('''CREATE TABLE IF NOT EXISTS users 
             (user_id INTEGER PRIMARY KEY, expiry TEXT, ref_count INTEGER DEFAULT 0, ref_by INTEGER, is_banned INTEGER DEFAULT 0)''')
c.execute('''CREATE TABLE IF NOT EXISTS admins (user_id INTEGER PRIMARY KEY)''')
c.execute('''CREATE TABLE IF NOT EXISTS broadcasts (id INTEGER PRIMARY KEY AUTOINCREMENT, msg TEXT, time TEXT)''')
conn.commit()

def is_prem(uid):
    if uid == ADMIN_ID or is_admin(uid):
        return True
    c.execute("SELECT expiry, is_banned FROM users WHERE user_id=?", (uid,))
    r = c.fetchone()
    if r:
        if r[1] == 1:
            return False
        if r[0]:
            return datetime.datetime.strptime(r[0], "%Y-%m-%d %H:%M:%S") > datetime.datetime.now()
    return False

def is_admin(uid):
    if uid == ADMIN_ID:
        return True
    c.execute("SELECT user_id FROM admins WHERE user_id=?", (uid,))
    return c.fetchone() is not None

def is_banned(uid):
    c.execute("SELECT is_banned FROM users WHERE user_id=?", (uid,))
    r = c.fetchone()
    return r and r[0] == 1

def add_user(uid, ref_by=None):
    c.execute("SELECT user_id FROM users WHERE user_id=?", (uid,))
    if not c.fetchone():
        c.execute("INSERT INTO users (user_id, ref_by) VALUES (?,?)", (uid, ref_by))
        conn.commit()
        if ref_by:
            c.execute("UPDATE users SET ref_count = ref_count + 1 WHERE user_id=?", (ref_by,))
            conn.commit()
            c.execute("SELECT ref_count, expiry FROM users WHERE user_id=?", (ref_by,))
            row = c.fetchone()
            if row and row[0] >= 5:
                exp = (datetime.datetime.now() + datetime.timedelta(days=30)).strftime("%Y-%m-%d %H:%M:%S")
                c.execute("UPDATE users SET expiry = ? WHERE user_id=?", (exp, ref_by))
                conn.commit()

async def check_join(update, context):
    uid = update.effective_user.id
    if uid == ADMIN_ID or is_admin(uid):
        return True
    try:
        m1 = await context.bot.get_chat_member(CHANNEL, uid)
        m2 = await context.bot.get_chat_member(GROUP, uid)
        return m1.status in ['member','administrator','creator'] and m2.status in ['member','administrator','creator']
    except:
        return False

# ================== START / HELP ==================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if is_banned(uid):
        await update.message.reply_text("❌ You are banned from using this bot.")
        return
    
    ref_by = None
    if context.args:
        try:
            ref_by = int(context.args[0])
        except:
            pass
    add_user(uid, ref_by)
    
    if not await check_join(update, context):
        kb = [[InlineKeyboardButton("📢 Join Channel", url="https://t.me/romanhacker2")],
              [InlineKeyboardButton("👥 Join Group", url="https://t.me/romanhackerchatgroup")],
              [InlineKeyboardButton("✅ Verify", callback_data="verify")]]
        await update.message.reply_text("⚠️ *JOIN REQUIRED*\n\nPehle channel aur group join karein.", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
        return
    
    caption = """╔══════════════════════════════╗
   🔥 *ROMAN OVERLORD BAN BOT* 🔥
╚══════════════════════════════╝

👑 *Welcome!*

🔹 /menu - All Commands
🔹 /refer - Referral Link
🔹 /owner - Contact Owner
🔹 /help - Help Menu"""
    
    kb = [[InlineKeyboardButton("💬 Buy Premium", url=BUY_LINK)],
          [InlineKeyboardButton("📢 Channel", url="https://t.me/romanhacker2"), InlineKeyboardButton("👥 Group", url="https://t.me/romanhackerchatgroup")]]
    
    try:
        await update.message.reply_photo(photo=MENU_IMAGE, caption=caption, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
    except:
        await update.message.reply_text(caption, reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")

async def verify(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if await check_join(update, context):
        await q.edit_message_text("✅ Verification Done! Ab /start dabayein.")
    else:
        await q.edit_message_text("❌ Pehle join karein.")

async def menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if is_banned(update.effective_user.id):
        return
    if not is_prem(update.effective_user.id):
        kb = [[InlineKeyboardButton("💬 Buy Premium", url=BUY_LINK)]]
        await update.message.reply_text("❌ *PREMIUM REQUIRED*\n\nContact Owner.", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
        return
    
    txt = """╔══════════════════════════════╗
   🔥 *ROMAN OVERLORD BAN BOT* 🔥
╚══════════════════════════════╝

*⚡ BAN COMMANDS:*
🔹 /ban <num> - Permanent Ban
🔹 /tban <num> - Temporary Ban
🔹 /unban <num> - Unban Account

*🔒 OTP COMMANDS:*
🔹 /otplock <num> - Lock OTP
🔹 /unlock <num> - Unlock OTP

*📊 USER COMMANDS:*
🔹 /profile - Your Profile
🔹 /myid - Your ID
🔹 /refer - Referral Link
🔹 /stats - Bot Stats
🔹 /help - Help

*💬 OTHER:*
🔹 /owner - Contact Owner"""
    await update.message.reply_text(txt, parse_mode="Markdown")

# ================== BAN / UNBAN ==================
async def execute_attack(update, context, action, target):
    if not is_prem(update.effective_user.id):
        kb = [[InlineKeyboardButton("💬 Buy Premium", url=BUY_LINK)]]
        await update.message.reply_text("❌ *PREMIUM REQUIRED*", reply_markup=InlineKeyboardMarkup(kb), parse_mode="Markdown")
        return
    
    m = await update.message.reply_text(f"`[~] INITIATING {action.upper()}...`", parse_mode="Markdown")
    await asyncio.sleep(0.8)
    await m.edit_text(f"`[~] Extracting data on {target}...`", parse_mode="Markdown")
    await asyncio.sleep(0.8)
    await m.edit_text(f"`[~] Bypassing security...`", parse_mode="Markdown")
    await asyncio.sleep(0.8)
    await m.edit_text(f"`[⚡] Injecting payload...`", parse_mode="Markdown")
    await asyncio.sleep(0.8)
    
    for i in range(1, 51):
        fake_ip = f"{random.randint(10,255)}.{random.randint(0,255)}.{random.randint(0,255)}.{random.randint(1,255)}"
        await m.edit_text(
            f"`[⚡] Sending Reports: {i*1000}/50000`\n"
            f"`[NODE] {fake_ip}`\n"
            f"`[TARGET] {target}`",
            parse_mode="Markdown"
        )
        await asyncio.sleep(0.25)
    
    await m.edit_text(
        f"✅ *{action.upper()} COMPLETED*\n\n"
        f"📱 Target: `{target}`\n"
        f"📊 Reports: `50,000`\n"
        f"⏳ Status: `PROCESSED`\n"
        f"🕒 Est. Time: `24-48 Hours`\n\n"
        f"⚠️ If not banned, try again.",
        parse_mode="Markdown"
    )

async def ban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /ban 923001234567")
        return
    await execute_attack(update, context, "Permanent Ban", context.args[0])

async def tban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /tban 923001234567")
        return
    await execute_attack(update, context, "Temporary Ban", context.args[0])

async def unban(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /unban 923001234567")
        return
    await execute_attack(update, context, "Unban Account", context.args[0])

async def otplock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /otplock 923001234567")
        return
    await execute_attack(update, context, "OTP Lock", context.args[0])

async def unlock(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usage: /unlock 923001234567")
        return
    await execute_attack(update, context, "OTP Unlock", context.args[0])

# ================== USER COMMANDS ==================
async def profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    c.execute("SELECT expiry, ref_count FROM users WHERE user_id=?", (uid,))
    r = c.fetchone()
    exp = r[0] if r and r[0] else "Not Premium"
    refs = r[1] if r else 0
    status = "✅ PREMIUM" if is_prem(uid) else "❌ FREE"
    await update.message.reply_text(
        f"👤 *Your Profile*\n\n"
        f"🆔 ID: `{uid}`\n"
        f"💎 Status: {status}\n"
        f"⏳ Expiry: `{exp}`\n"
        f"👥 Referrals: {refs}/5",
        parse_mode="Markdown"
    )

async def myid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(f"🆔 Your ID: `{update.effective_user.id}`", parse_mode="Markdown")

async def refer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    bot_username = context.bot.username
    link = f"https://t.me/{bot_username}?start={uid}"
    c.execute("SELECT ref_count FROM users WHERE user_id=?", (uid,))
    r = c.fetchone()
    count = r[0] if r else 0
    await update.message.reply_text(
        f"🔗 *Your Referral Link:*\n`{link}`\n\n"
        f"👥 *Referrals:* {count}/5\n"
        f"🎁 5 Referrals = 30 Days Free Access!",
        parse_mode="Markdown"
    )

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c.execute("SELECT COUNT(*) FROM users")
    total = c.fetchone()[0]
    c.execute("SELECT COUNT(*) FROM users WHERE expiry > ?", (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),))
    prem = c.fetchone()[0]
    await update.message.reply_text(
        f"📊 *Bot Statistics*\n\n"
        f"👥 Total Users: `{total}`\n"
        f"💎 Premium Users: `{prem}`\n"
        f"🔹 Status: `ONLINE`",
        parse_mode="Markdown"
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "❓ *Help*\n\n"
        "🔹 /start - Start bot\n"
        "🔹 /menu - All commands\n"
        "🔹 /refer - Get referral link\n"
        "🔹 /profile - Your profile\n"
        "🔹 /owner - Contact owner\n\n"
        "💬 Contact Owner for Premium: @blackhathacker404",
        parse_mode="Markdown"
    )

async def owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"👑 *Owner Info*\n\n"
        f"🔹 Telegram: @blackhathacker404\n"
        f"🔹 WhatsApp: +923037224620",
        parse_mode="Markdown"
    )

# ================== ADMIN COMMANDS ==================
async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    await update.message.reply_text(
        "👑 *ADMIN PANEL*\n\n"
        "🔹 /addprem <id> <days> - Grant Premium\n"
        "🔹 /delprem <id> - Revoke Premium\n"
        "🔹 /addadmin <id> - Add Admin\n"
        "🔹 /deladmin <id> - Remove Admin\n"
        "🔹 /banuser <id> - Ban user from bot\n"
        "🔹 /unbanuser <id> - Unban user\n"
        "🔹 /listusers - List all users\n"
        "🔹 /broadcast <msg> - Broadcast message\n"
        "🔹 /addref <id> <count> - Add referrals\n"
        "🔹 /checkuser <id> - Check user info",
        parse_mode="Markdown"
    )

async def addprem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        days = int(context.args[1])
        exp = (datetime.datetime.now() + datetime.timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
        c.execute("INSERT OR REPLACE INTO users (user_id, expiry) VALUES (?,?)", (uid, exp))
        conn.commit()
        await update.message.reply_text(f"✅ Premium granted to `{uid}` for {days} days", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /addprem <user_id> <days>")

async def delprem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("UPDATE users SET expiry = NULL WHERE user_id=?", (uid,))
        conn.commit()
        await update.message.reply_text(f"✅ Premium revoked for `{uid}`", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /delprem <user_id>")

async def addadmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("INSERT OR IGNORE INTO admins (user_id) VALUES (?)", (uid,))
        conn.commit()
        await update.message.reply_text(f"✅ `{uid}` is now an Admin", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /addadmin <user_id>")

async def deladmin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("DELETE FROM admins WHERE user_id=?", (uid,))
        conn.commit()
        await update.message.reply_text(f"✅ `{uid}` is no longer Admin", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /deladmin <user_id>")

async def banuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("INSERT OR IGNORE INTO users (user_id, is_banned) VALUES (?, 1)", (uid,))
        c.execute("UPDATE users SET is_banned = 1 WHERE user_id=?", (uid,))
        conn.commit()
        await update.message.reply_text(f"✅ User `{uid}` banned from bot", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /banuser <user_id>")

async def unbanuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("UPDATE users SET is_banned = 0 WHERE user_id=?", (uid,))
        conn.commit()
        await update.message.reply_text(f"✅ User `{uid}` unbanned", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /unbanuser <user_id>")

async def listusers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    c.execute("SELECT user_id, expiry, ref_count, is_banned FROM users")
    rows = c.fetchall()
    if not rows:
        await update.message.reply_text("No users yet.")
        return
    txt = "👥 *All Users:*\n\n"
    for r in rows:
        status = "🚫" if r[3] else ("✅" if is_prem(r[0]) else "❌")
        txt += f"{status} `{r[0]}` - Exp: `{r[1] or 'None'}` - Refs: {r[2]}\n"
    await update.message.reply_text(txt, parse_mode="Markdown")

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: /broadcast <message>")
        return
    msg = " ".join(context.args)
    c.execute("SELECT user_id FROM users")
    rows = c.fetchall()
    count = 0
    for r in rows:
        try:
            await context.bot.send_message(r[0], f"📢 *ANNOUNCEMENT*\n\n{msg}", parse_mode="Markdown")
            count += 1
            await asyncio.sleep(0.1)
        except:
            pass
    await update.message.reply_text(f"✅ Broadcast sent to {count} users")

async def addref(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        count = int(context.args[1])
        c.execute("UPDATE users SET ref_count = ref_count + ? WHERE user_id=?", (count, uid))
        conn.commit()
        await update.message.reply_text(f"✅ Added {count} referrals to `{uid}`", parse_mode="Markdown")
    except:
        await update.message.reply_text("Usage: /addref <user_id> <count>")

async def checkuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    try:
        uid = int(context.args[0])
        c.execute("SELECT expiry, ref_count, is_banned FROM users WHERE user_id=?", (uid,))
        r = c.fetchone()
        if not r:
            await update.message.reply_text("User not found.")
            return
        await update.message.reply_text(
            f"👤 *User Info*\n\n"
            f"🆔 ID: `{uid}`\n"
            f"⏳ Expiry: `{r[0] or 'None'}`\n"
            f"👥 Referrals: {r[1]}\n"
            f"🚫 Banned: {'Yes' if r[2] else 'No'}",
            parse_mode="Markdown"
        )
    except:
        await update.message.reply_text("Usage: /checkuser <user_id>")

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    # User Commands
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("menu", menu))
    app.add_handler(CommandHandler("ban", ban))
    app.add_handler(CommandHandler("tban", tban))
    app.add_handler(CommandHandler("unban", unban))
    app.add_handler(CommandHandler("otplock", otplock))
    app.add_handler(CommandHandler("unlock", unlock))
    app.add_handler(CommandHandler("profile", profile))
    app.add_handler(CommandHandler("myid", myid))
    app.add_handler(CommandHandler("refer", refer))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("owner", owner))
    
    # Admin Commands
    app.add_handler(CommandHandler("admin", admin_panel))
    app.add_handler(CommandHandler("addprem", addprem))
    app.add_handler(CommandHandler("delprem", delprem))
    app.add_handler(CommandHandler("addadmin", addadmin))
    app.add_handler(CommandHandler("deladmin", deladmin))
    app.add_handler(CommandHandler("banuser", banuser))
    app.add_handler(CommandHandler("unbanuser", unbanuser))
    app.add_handler(CommandHandler("listusers", listusers))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("addref", addref))
    app.add_handler(CommandHandler("checkuser", checkuser))
    
    app.add_handler(CallbackQueryHandler(verify, pattern="^verify$"))
    print("✅ ROMAN OVERLORD BAN BOT IS RUNNING...")
    app.run_polling()

if __name__ == "__main__":
    main()
