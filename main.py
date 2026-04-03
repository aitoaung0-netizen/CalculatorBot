import re, os, json, pytz
from datetime import datetime
from uuid import uuid4
from flask import Flask
from threading import Thread
from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, InlineQueryHandler

# === Keep Alive Server ===
app = Flask('')
@app.route('/')
def home(): return "Bot Active"
def run(): app.run(host='0.0.0.0', port=8080)
def keep_alive():
    t = Thread(target=run)
    t.start()

# === Database ===
DATA_FILE = "data.json"
def load_db():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f: return json.load(f)
        except: return {}
    return {}

def save_db(data):
    with open(DATA_FILE, "w") as f: json.dump(data, f)

user_db = load_db()

def get_default_data():
    return {"total_orders": 0, "total_balance": 0.0, "total_accounts": 0}

def normalize_text(text):
    source = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝗫𝘆𝘇" + \
             "𝙰𝙱𝙲𝙳𝙴𝙵𝙶𝙷𝙸𝙹𝙺𝙻𝙼𝙽𝙾𝙿𝚀𝚁𝚂𝚃𝚄𝚅𝚆𝚇𝚈𝚉𝚊𝚋𝚌𝚍𝚎𝚏𝚐𝚑𝚒𝚓𝚔𝚕𝚖𝚗𝚘𝚙𝚚𝚛𝚜𝚝𝚞𝚟𝚠𝚡𝚢𝚣" + \
             "ᴀʙᴄᴅᴇꜰɢʜɪᴊᴋʟᴍɴᴏᴘǫʀsᴛᴜᴠᴡxʏᴢ𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗၀၁၂၃၄၅၆၇၈၉"
    target = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" + \
             "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz" + \
             "ABCDEFGHiJKLMNOPQRSTUVWXYZ01234567890123456789"
    table = str.maketrans(source, target)
    return text.translate(table)

# === Settings ===
BOT_TOKEN = "8078300106:AAF9qqlaC-EQ08EsgavXO3u7MQ-c4liy5Qg"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    
    # ၁။ Private Chat ဖြစ်လျှင် ခလုတ်ပြမည်
    # ၂။ Private Group ဖြစ်လျှင် (Username မရှိသော group) ခလုတ်ပြမည်
    if chat.type == "private" or (chat.type in ["group", "supergroup"] and not chat.username):
        kb = [[KeyboardButton("🔄 Reset"), KeyboardButton("📊 Total")]]
        await update.message.reply_text("💎 <b>Bot Active</b>", 
            reply_markup=ReplyKeyboardMarkup(kb, resize_keyboard=True), parse_mode='HTML')
    else:
        # Public Group ဖြစ်လျှင် (Username ရှိသော group) ခလုတ်ဖျက်မည်
        await update.message.reply_text("💎 <b>Bot Active</b>\n(Public Group ဖြစ်၍ Button များဖျက်ထားပါသည်)", 
            reply_markup=ReplyKeyboardRemove(), parse_mode='HTML')

async def show_total(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = str(update.effective_chat.id)
    chat_data = user_db.get(chat_id, get_default_data())
    now = datetime.now(pytz.timezone("Asia/Yangon"))
    
    report = (
        f"OFFICIAL SALES REPORT\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Total Orders   : {chat_data['total_orders']}\n"
        f"Total Accounts : {chat_data['total_accounts']}\n"
        f"Total Balance  : ${chat_data['total_balance']:,.2f}\n"
        f"━━━━━━━━━━━━━━━━━━\n"
        f"Date : {now.strftime('%d %b %Y')}\n"
        f"Time : {now.strftime('%I:%M:%S %p')}\n"
        f"━━━━━━━━━━━━━━━━━━"
    )
    await update.message.reply_text(f"<code>{report}</code>", parse_mode='HTML')

async def handle_all_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message or not update.message.text: return
    raw_text = update.message.text.strip()
    chat_id = str(update.effective_chat.id)

    if raw_text == "📊 Total":
        await show_total(update, context)
        return
    if raw_text == "🔄 Reset":
        user_db[chat_id] = get_default_data()
        save_db(user_db)
        await update.message.reply_text("✅ Reset Done.")
        return

    lines = raw_text.split('\n')
    found_any_data = False
    money_added_in_msg = False
    math_results = []

    if chat_id not in user_db: user_db[chat_id] = get_default_data()

    for line in lines:
        line = line.strip()
        if not line: continue
        clean_line = normalize_text(line)

        if re.fullmatch(r'[0-9\s\+\-\*\/\.\(\)]+', clean_line) and any(c.isdigit() for c in clean_line):
            try:
                res = eval(clean_line, {"__builtins__": {}}, {})
                if isinstance(res, float) and res.is_integer(): res = int(res)
                math_results.append(f"<code>{line} = {res}</code>")
                continue 
            except: pass

        acc_match = re.search(r'(?:=>|Account|Sold|Myanmar|Israel)\s*[:\s-]*(\d+)', clean_line, re.I)
        if acc_match:
            user_db[chat_id]["total_accounts"] += int(acc_match.group(1))
            found_any_data = True

        if not money_added_in_msg and any(k in clean_line.upper() for k in ["USD", "BALANCE", "USDT"]):
            val_match = re.search(r'(\d+\.?\d*)', clean_line)
            if val_match:
                user_db[chat_id]["total_balance"] += float(val_match.group(1))
                money_added_in_msg = True
                found_any_data = True

    if found_any_data:
        user_db[chat_id]["total_orders"] += 1
        save_db(user_db)

    if math_results:
        await update.message.reply_text("🔢 <b>Results:</b>\n" + "\n".join(math_results), parse_mode='HTML')

# === Inline Handler ===
async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = normalize_text(update.inline_query.query.strip())
    if not query: return
    results = []
    if re.fullmatch(r'[0-9\s\+\-\*\/\.\(\)]+', query) and any(c.isdigit() for c in query):
        try:
            res = eval(query, {"__builtins__": {}}, {})
            if isinstance(res, float) and res.is_integer(): res = int(res)
            results.append(InlineQueryResultArticle(
                id=str(uuid4()),
                title=f"Calculate: {query}",
                description=f"Result: {res}",
                input_message_content=InputTextMessageContent(f"🔢 <code>{query} = {res}</code>", parse_mode='HTML')
            ))
        except: pass
    await update.inline_query.answer(results, cache_time=0)

def main():
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("total", show_total))
    application.add_handler(InlineQueryHandler(inline_query))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_all_messages))
    keep_alive()
    application.run_polling()

if __name__ == "__main__":
    main()
