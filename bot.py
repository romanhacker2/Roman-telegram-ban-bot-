import os
import re
import json
import time
import requests
from datetime import datetime, timedelta
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes, CallbackQueryHandler
)

# ===== CONFIG =====
BOT_TOKEN = os.environ.get("BOT_TOKEN", "9288501525:AAF5ygBKjrLF4HWEUCnzSNDyz010dV36WQQ")
ADMIN_ID = 8770641679
OWNER_LINK = "https://t.me/blackhathacker404"
MENU_IMAGE = "https://files.catbox.moe/s0e8yh.png"
CHANNEL = "https://t.me/romanhacker2"
GROUP = "https://t.me/romanhackerchatgroup"
CHANNEL_ID = "@romanhacker2"
GROUP_ID = "@romanhackerchatgroup"

USERS_FILE = "users.json"
PREMIUM_FILE = "premium.json"
STATS_FILE = "stats.json"
BANNED_FILE = "banned.json"
MAINT_FILE = "maintenance.txt"

# ===== HELPERS =====
def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def is_maintenance():
    return os.path.exists(MAINT_FILE)

def set_maintenance(on):
    if on:
        open(MAINT_FILE, "w").write("1")
    elif os.path.exists(MAINT_FILE):
        os.remove(MAINT_FILE)

users = load_json(USERS_FILE, {})
premium = load_json(PREMIUM_FILE, {})
stats = load_json(STATS_FILE, {"total_bans": 0})
banned = load_json(BANNED_FILE, [])
cooldown = {}

def is_premium(uid):
    uid = str(uid)
    if uid in premium:
        if premium[uid] > time.time():
            return True
        else:
            del premium[uid]
            save_json(PREMIUM_FILE, premium)
    return False

def add_premium(uid, days):
    premium[str(uid)] = time.time() + days * 86400
    save_json(PREMIUM_FILE, premium)

def is_banned(uid):
    return str(uid) in banned

def register_user(uid, username, first_name):
    uid = str(uid)
    if uid not in users:
        users[uid] = {
            "username": username or "",
            "first_name": first_name or "",
            "joined": time.time(),
            "bans": 0,
            "refs": [],
            "ref_by": None,
        }
        save_json(USERS_FILE, users)

# ===== FORCE JOIN =====
async def check_join(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    try:
        ch = await context.bot.get_chat_member(CHANNEL_ID, uid)
        gr = await context.bot.get_chat_member(GROUP_ID, uid)
        ch_ok = ch.status in ("member", "administrator", "creator")
        gr_ok = gr.status in ("member", "administrator", "creator")
        return ch_ok and gr_ok
    except:
        return False

def join_kb():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("📢 Join Channel", url=CHANNEL)],
        [InlineKeyboardButton("👥 Join Group", url=GROUP)],
        [InlineKeyboardButton("✅ Joined - Verify", callback_data="verify")],
    ])

# ===== MENUS =====
def main_menu():
    kb = [
        [InlineKeyboardButton("🔥 Ban Number", callback_data="help_ban"),
         InlineKeyboardButton("🔓 Unban", callback_data="help_unban")],
        [InlineKeyboardButton("🔐 OTP Lock", callback_data="help_otplock"),
         InlineKeyboardButton("🔓 Unlock", callback_data="help_unlock")],
        [InlineKeyboardButton("🎁 Refer", callback_data="help_ref"),
         InlineKeyboardButton("⭐ Premium", callback_data="help_prem")],
        [InlineKeyboardButton("👑 Owner", url=OWNER_LINK),
         InlineKeyboardButton("📢 Channel", url=CHANNEL)],
    ]
    return InlineKeyboardMarkup(kb)

def back_menu():
    return InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back", callback_data="back")]])

def admin_menu():
    kb = [
        [InlineKeyboardButton("👥 All Users", callback_data="ad_allusers"),
         InlineKeyboardButton("📊 Stats", callback_data="ad_stats")],
        [InlineKeyboardButton("⭐ Premium List", callback_data="ad_premlist")],
        [InlineKeyboardButton("🔧 Maintenance", callback_data="ad_maint")],
        [InlineKeyboardButton("🔙 Back", callback_data="back")],
    ]
    return InlineKeyboardMarkup(kb)

# ===== /start =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    register_user(u.id, u.username, u.first_name)

    if is_banned(u.id):
        await update.message.reply_text("⛔ Aap banned ho. Admin se contact karo.")
        return

    # Referral system
    if context.args and context.args[0].startswith("ref_"):
        ref_id = context.args[0].replace("ref_", "")
        uid = str(u.id)
        if ref_id != uid and users.get(uid, {}).get("ref_by") is None:
            users[uid]["ref_by"] = ref_id
            if ref_id in users:
                users[ref_id]["refs"].append(uid)
                # 10 refs = 30 days premium
                if len(users[ref_id]["refs"]) >= 10 and not is_premium(ref_id):
                    add_premium(ref_id, 30)
                    try:
                        await context.bot.send_message(
                            int(ref_id),
                            "🎉 *Mubarak ho!* 10 referrals complete — 30 days Premium free! 👑",
                            parse_mode="Markdown"
                        )
                    except:
                        pass
            save_json(USERS_FILE, users)

    if not await check_join(update, context):
        await update.message.reply_text(
            "👑 *ROMAN OVERLORD BAN BOT* 👑\n\n"
            "Bot use karne ke liye pehle **Channel** aur **Group** join karo:",
            parse_mode="Markdown",
            reply_markup=join_kb()
        )
        return

    caption = (
        "👑 *ROMAN OVERLORD BAN BOT* 👑\n\n"
        "🔥 WhatsApp number ban/unban simulation tool.\n\n"
        "📱 Number bhejo (jaise `923037224620`) aur main ban simulation chalaunga.\n\n"
        "⚠️ *Simulation only* — real ban nahi hota.\n\n"
        "👇 *Command choose karo:*"
    )
    await update.message.reply_photo(
        photo=MENU_IMAGE,
        caption=caption,
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

# ===== CALLBACK =====
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    d = q.data
    u = q.from_user

    if d == "verify":
        if await check_join(update, context):
            await q.edit_message_text("✅ Verified! Ab /start bhejo.")
        else:
            await q.edit_message_text("❌ Abhi join nahi kiya. Pehle join karo.", reply_markup=join_kb())
        return

    if d.startswith("ad_"):
        if u.id != ADMIN_ID:
            await q.answer("⛔ Access Denied!", show_alert=True)
            return

        if d == "ad_allusers":
            if not users:
                await q.edit_message_text("👥 Koi user nahi.", reply_markup=back_menu())
                return
            txt = f"👥 *ALL USERS ({len(users)})*\n\n"
            for uid, info in users.items():
                txt += (
                    f"• `{uid}` — @{info.get('username','')} "
                    f"| DL: {info.get('bans',0)} "
                    f"| Refs: {len(info.get('refs',[]))}\n"
                )
            if len(txt) > 4000:
                with open("allusers.txt", "w", encoding="utf-8") as f:
                    f.write(txt)
                await q.message.reply_document(
                    document=open("allusers.txt", "rb"),
                    filename="allusers.txt",
                    caption=f"👥 *All Users ({len(users)})*",
                    parse_mode="Markdown"
                )
                os.remove("allusers.txt")
                await q.edit_message_text("✅ File bhej di.", reply_markup=back_menu())
            else:
                await q.edit_message_text(txt, parse_mode="Markdown", reply_markup=back_menu())

        elif d == "ad_stats":
            txt = (
                f"📊 *Global Stats*\n\n"
                f"👥 Users: {len(users)}\n"
                f"⭐ Premium: {len(premium)}\n"
                f"🔥 Total bans: {stats.get('total_bans',0)}\n"
                f"🚫 Banned: {len(banned)}\n"
                f"🔧 Maintenance: {'ON' if is_maintenance() else 'OFF'}"
            )
            await q.edit_message_text(txt, parse_mode="Markdown", reply_markup=back_menu())

        elif d == "ad_premlist":
            if not premium:
                await q.edit_message_text("⭐ Koi premium user nahi.", reply_markup=back_menu())
                return
            txt = "⭐ *Premium Users*\n\n"
            for uid, exp in premium.items():
                days = max(0, int((exp - time.time()) / 86400))
                txt += f"• `{uid}` — {days} days left\n"
            await q.edit_message_text(txt, parse_mode="Markdown", reply_markup=back_menu())

        elif d == "ad_maint":
            set_maintenance(not is_maintenance())
            await q.edit_message_text(
                f"🔧 Maintenance: *{'ON' if is_maintenance() else 'OFF'}*",
                parse_mode="Markdown",
                reply_markup=back_menu()
            )
        return

    helps = {
        "help_ban": "🔥 *Ban Number*\n\nWhatsApp number bhejo (jaise `923037224620`), main ban simulation chalaunga.\n\n⚠️ Simulation only.",
        "help_unban": "🔓 *Unban*\n\nNumber bhejo, unban simulation chalaunga.",
        "help_otplock": "🔐 *OTP Lock*\n\nNumber bhejo, OTP lock simulation chalaunga.",
        "help_unlock": "🔓 *Unlock*\n\nNumber bhejo, unlock simulation chalaunga.",
        "help_ref": "🎁 *Referral*\n\nApna link share karo. 10 refs = 30 days free Premium!\n\nLink: `/start ref_<your_id>`",
        "help_prem": f"⭐ *Premium*\n\n• Unlimited bans\n• No daily limit\n• Priority support\n\nBuy: {OWNER_LINK}",
    }

    if d in helps:
        await q.edit_message_caption(caption=helps[d], parse_mode="Markdown", reply_markup=back_menu())
    elif d == "back":
        caption = "👑 *ROMAN OVERLORD BAN BOT* 👑\n\nNumber bhejo ya command choose karo:"
        await q.edit_message_caption(caption=caption, parse_mode="Markdown", reply_markup=main_menu())

# ===== NUMBER HANDLER =====
async def number_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    text = update.message.text.strip()

    # Sirf number allow
    if not re.match(r"^\+?\d{10,15}$", text.replace(" ", "")):
        return

    if is_banned(u.id):
        await update.message.reply_text("⛔ Aap banned ho.")
        return

    if is_maintenance() and u.id != ADMIN_ID:
        await update.message.reply_text("🔧 Bot maintenance mein hai. Thodi der baad try karo.")
        return

    if not await check_join(update, context):
        await update.message.reply_text("⚠️ Pehle channel aur group join karo!", reply_markup=join_kb())
        return

    uid = str(u.id)
    now = time.time()
    if uid in cooldown and now - cooldown[uid] < 10:
        await update.message.reply_text("⏳ Thoda wait karo (10 sec cooldown)...")
        return
    cooldown[uid] = now

    msg = await update.message.reply_text("⏳ Processing...")

    # Attack animation
    steps = [
        "🔍 Scanning number...",
        "📡 Connecting to server...",
        "⚡ Sending ban request...",
        "🔥 Processing...",
        "⏳ Almost done...",
    ]
    for s in steps:
        await msg.edit_text(s)
        time.sleep(0.8)

    result = (
        f"✅ *SIMULATION COMPLETE*\n\n"
        f"📱 Number: `{text}`\n"
        f"⏱️ Time: 24-48 Hours\n\n"
        f"⚠️ *Ye simulation hai* — real ban nahi hoga.\n"
        f"👑 ROMAN OVERLORD"
    )
    await msg.edit_text(result, parse_mode="Markdown")

    stats["total_bans"] = stats.get("total_bans", 0) + 1
    save_json(STATS_FILE, stats)
    users[uid]["bans"] = users[uid].get("bans", 0) + 1
    save_json(USERS_FILE, users)

# ===== USER COMMANDS =====
async def owner(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        f"👑 *ROMAN HACKER* 👑\n\n"
        f"💬 Buy/Contact: {OWNER_LINK}\n"
        f"📢 Channel: {CHANNEL}\n"
        f"👥 Group: {GROUP}",
        parse_mode="Markdown"
    )

async def refer_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    uid = str(u.id)
    refs = len(users.get(uid, {}).get("refs", []))
    link = f"https://t.me/{(await context.bot.get_me()).username}?start=ref_{uid}"
    await update.message.reply_text(
        f"🎁 *Referral System*\n\n"
        f"🔗 Aapka link:\n`{link}`\n\n"
        f"👥 Refs: {refs}/10\n"
        f"⭐ 10 refs = 30 days Premium FREE!",
        parse_mode="Markdown"
    )

async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    uid = str(u.id)
    if uid not in users:
        await update.message.reply_text("Pehle /start bhejo.")
        return
    info = users[uid]
    await update.message.reply_text(
        f"📊 *Aapke Stats*\n\n"
        f"👤 Name: {info.get('first_name','')}\n"
        f"🔥 Bans: {info.get('bans',0)}\n"
        f"🎁 Refs: {len(info.get('refs',[]))}\n"
        f"⭐ Premium: {'✅' if is_premium(uid) else '❌'}",
        parse_mode="Markdown"
    )

async def premium_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    u = update.effective_user
    uid = str(u.id)
    if is_premium(uid):
        days = int((premium[uid] - time.time()) / 86400)
        txt = f"⭐ Aapke paas *{days} days* Premium hai! ✅"
    else:
        txt = f"⭐ *Premium* lene ke liye contact karo:\n{OWNER_LINK}"
    await update.message.reply_text(txt, parse_mode="Markdown")

# ===== ADMIN COMMANDS =====
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Access Denied!")
        return
    await update.message.reply_text(
        "👑 *Admin Panel*\n\nChoose option:",
        parse_mode="Markdown",
        reply_markup=admin_menu()
    )

async def allusers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text("⛔ Access Denied!")
        return
    if not users:
        await update.message.reply_text("👥 Koi user nahi hai abhi.")
        return
    txt = f"👥 *ALL USERS ({len(users)})*\n\n"
    for uid, info in users.items():
        txt += (
            f"• `{uid}` — @{info.get('username','')} "
            f"({info.get('first_name','')}) "
            f"| Bans: {info.get('bans',0)} "
            f"| Refs: {len(info.get('refs',[]))}\n"
        )
    if len(txt) > 4000:
        with open("allusers.txt", "w", encoding="utf-8") as f:
            f.write(txt)
        await update.message.reply_document(
            document=open("allusers.txt", "rb"),
            filename="allusers.txt",
            caption=f"👥 *All Users ({len(users)})*",
            parse_mode="Markdown"
        )
        os.remove("allusers.txt")
    else:
        await update.message.reply_text(txt, parse_mode="Markdown")

async def addprem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) < 2:
        await update.message.reply_text("Usage: `/addprem <user_id> <days>`", parse_mode="Markdown")
        return
    uid, days = context.args[0], int(context.args[1])
    add_premium(uid, days)
    await update.message.reply_text(f"✅ `{uid}` ko {days} days Premium mil gaya.", parse_mode="Markdown")

async def delprem(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/delprem <user_id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    if uid in premium:
        del premium[uid]
        save_json(PREMIUM_FILE, premium)
        await update.message.reply_text(f"✅ `{uid}` premium removed.", parse_mode="Markdown")
    else:
        await update.message.reply_text("❌ Ye user premium mein nahi hai.")

async def listusers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    txt = f"👥 *Total Users:* {len(users)}\n\n"
    for uid, info in list(users.items())[-30:]:
        txt += f"• `{uid}` — @{info.get('username','')} ({info.get('bans',0)} bans)\n"
    await update.message.reply_text(txt[:4000], parse_mode="Markdown")

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/broadcast <message>`", parse_mode="Markdown")
        return
    msg = " ".join(context.args)
    sent, failed = 0, 0
    for uid in users.keys():
        try:
            await context.bot.send_message(int(uid), f"📢 *Announcement*\n\n{msg}", parse_mode="Markdown")
            sent += 1
        except:
            failed += 1
    await update.message.reply_text(f"✅ Sent: {sent}, Failed: {failed}")

async def banuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/banuser <id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    if uid not in banned:
        banned.append(uid)
        save_json(BANNED_FILE, banned)
    await update.message.reply_text(f"✅ `{uid}` banned.", parse_mode="Markdown")

async def unbanuser(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/unbanuser <id>`", parse_mode="Markdown")
        return
    uid = context.args[0]
    if uid in banned:
        banned.remove(uid)
        save_json(BANNED_FILE, banned)
    await update.message.reply_text(f"✅ `{uid}` unbanned.", parse_mode="Markdown")

async def maintenance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Usage: `/maintenance on/off`", parse_mode="Markdown")
        return
    set_maintenance(context.args[0].lower() == "on")
    await update.message.reply_text(f"🔧 Maintenance: *{'ON' if is_maintenance() else 'OFF'}*", parse_mode="Markdown")

# ===== MAIN =====
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("owner", owner))
    app.add_handler(CommandHandler("refer", refer_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("premium", premium_cmd))
    app.add_handler(CommandHandler("admin", admin))
    app.add_handler(CommandHandler("allusers", allusers))
    app.add_handler(CommandHandler("addprem", addprem))
    app.add_handler(CommandHandler("delprem", delprem))
    app.add_handler(CommandHandler("listusers", listusers))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CommandHandler("banuser", banuser))
    app.add_handler(CommandHandler("unbanuser", unbanuser))
    app.add_handler(CommandHandler("maintenance", maintenance))
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, number_handler))
    print("✅ ROMAN OVERLORD BAN BOT started...")
    app.run_polling()

if __name__ == "__main__":
    main()
