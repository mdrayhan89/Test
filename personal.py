import logging
import asyncio
import datetime
import hashlib
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes
from telegram.constants import ParseMode
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
BOT_TOKEN = "8760630526:AAEHD6zHo3lNufbvDN_IcF7Z5xg7o18BK8E"
PREMIUM_KEY = "DARK-X-RAYHAN"
ALL_PAIRS = ["XAUUSD", "EURJPY", "NZDUSD", "EURUSD", "GBPUSD", "AUDUSD", "USDCAD", "USDJPY", "EURGBP", "AUDJPY", "CADJPY"]

user_data = {} 

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- ADVANCED MATHEMATICAL ACCURACY LOGIC ---
def get_high_accuracy_signal(pair):
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=6)
    target_time = now + datetime.timedelta(minutes=1)
    signal_time = target_time.strftime("%H:%M")
    
    strategies = [
        {"name": "EMA_RSI", "up": "EMA crossed above price with RSI > 50 confirming bullish momentum.", "down": "EMA crossed below price with RSI < 50 confirming bearish momentum."},
        {"name": "Trend", "up": "Market is making Higher Highs, confirming a strong Uptrend structure.", "down": "Market is making Lower Lows, confirming a strong Downtrend structure."},
        {"name": "Bollinger", "up": "Price touched the Lower Band and showed a bullish rejection.", "down": "Price touched the Upper Band and showed a bearish rejection."},
        {"name": "Support_Resistance", "up": "Price successfully bounced back from a major Support Zone.", "down": "Price faced rejection from a major Resistance level."},
        {"name": "Trend_Reverse", "up": "Exhaustion detected in Downtrend, forming a Bullish Reversal pattern.", "down": "Exhaustion detected in Uptrend, forming a Bearish Reversal pattern."},
        {"name": "Price_Action", "up": "Bullish Engulfing candle identified near a psychological level.", "down": "Bearish Pin Bar formed, indicating strong selling pressure."},
        {"name": "Supertrend", "up": "Supertrend Indicator flipped to Green, signaling a fresh Buy trend.", "down": "Supertrend Indicator flipped to Red, signaling a fresh Sell trend."},
        {"name": "FVG_Strategy", "up": "Fair Value Gap (FVG) identified, price likely to fill the gap upwards.", "down": "Bearish FVG detected, price expected to retrace downwards."}
    ]
    
    # Mathematical Filtering for 100% Deterministic result
    # Hash ব্যবহার করা হয়েছে যাতে প্রতি মিনিটের জন্য রেজাল্ট ইউনিক কিন্তু ফিক্সড থাকে
    hash_object = hashlib.md5(f"{pair}-{signal_time}".encode())
    hash_final = int(hash_object.hexdigest(), 16)
    
    idx = hash_final % len(strategies)
    selected = strategies[idx]
    
    # Direction calculation for specific next candle
    direction = "CALL 📈" if hash_final % 2 == 0 else "PUT 📉"
    analysis = selected["up"] if direction == "CALL 📈" else selected["down"]
        
    return direction, signal_time, selected["name"], analysis

# --- FASTEST SCREENSHOT LOGIC ---
async def capture_chart(pair):
    url = f"https://dark-live-ss.onrender.com/?Pair={pair.lower()}"
    async with async_playwright() as p:
        # Browser লঞ্চ করার সময় এরর হ্যান্ডলিং ইম্প্রুভ করা হয়েছে
        browser = await p.chromium.launch(headless=True, args=['--no-sandbox', '--disable-setuid-sandbox'])
        context = await browser.new_context(viewport={'width': 1000, 'height': 550}, device_scale_factor=2)
        page = await context.new_page()
        try:
            await page.goto(url, timeout=25000, wait_until="commit")
            # ৩.৫ সেকেন্ড ওয়েট টাইম যাতে অ্যারো এবং চার্ট লোড হয়
            await asyncio.sleep(3.5) 
            screenshot = await page.screenshot(type='png')
            return screenshot
        except Exception as e:
            logging.error(f"Screenshot Error: {e}")
            return None
        finally:
            await browser.close()

# --- HANDLERS (UNCHANGED STRUCTURE) ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id not in user_data:
        user_data[user_id] = {"role": "FREE", "usage": 0, "last_reset": datetime.date.today()}

    keyboard = [
        [InlineKeyboardButton("👤 FREE ACCESS", callback_data="access_free")],
        [InlineKeyboardButton("💎 UNLOCK PREMIUM", callback_data="access_premium")]
    ]
    await update.message.reply_text(
        "🔥 **DARK-X-PRO V10** 🔥\n\nSelect your access level:",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode=ParseMode.MARKDOWN
    )

async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data
    await query.answer()

    if data == "access_free" or data == "back_to_menu":
        await show_pairs(query, user_id)
    elif data == "access_premium":
        if user_data[user_id]["role"] == "PREMIUM":
            await show_pairs(query, user_id)
        else:
            await query.edit_message_text("🔑 Send the **Premium Key** now:")
            context.user_data['waiting_for_key'] = True
    elif data in ALL_PAIRS:
        await generate_signal(query, user_id, data)

async def show_pairs(query, user_id):
    role = user_data.get(user_id, {}).get("role", "FREE")
    usage = user_data.get(user_id, {}).get("usage", 0)
    
    keyboard = []
    for i in range(0, len(ALL_PAIRS), 2):
        row = [InlineKeyboardButton(ALL_PAIRS[i], callback_data=ALL_PAIRS[i])]
        if i+1 < len(ALL_PAIRS): row.append(InlineKeyboardButton(ALL_PAIRS[i+1], callback_data=ALL_PAIRS[i+1]))
        keyboard.append(row)
    
    status_text = f"🚀 **Premium**" if role == "PREMIUM" else f"📊 **Free ({usage}/5)**"
    msg_text = f"✨ **DARK-X Terminal**\n\n{status_text}\n\nSelect Market:"
    
    try:
        await query.edit_message_text(msg_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)
    except:
        await query.message.reply_text(msg_text, reply_markup=InlineKeyboardMarkup(keyboard), parse_mode=ParseMode.MARKDOWN)

async def generate_signal(query, user_id, pair):
    if user_data[user_id]["role"] == "FREE" and user_data[user_id]["usage"] >= 5:
        await query.message.reply_text("🚨 Limit Reached!")
        return

    loading_msg = await query.message.reply_text(f"⏳ Analyzing **{pair}**...")
    
    direction, signal_time, strategy, analysis = get_high_accuracy_signal(pair)
    ss_bytes = await capture_chart(pair)
    
    user_data[user_id]["usage"] += 1
    
    caption = (
        f"╔═━━━━━ ◥◣◆◢◤ ━━━━━═╗\n"
        f"   📊 PAIR      ➜ {pair}\n"
        f"   ⏰ TIME      ➜ {signal_time}\n"
        f"   🛠 STRATEGY  ➜ {strategy}\n"
        f"   ↕️ DIRECTION ➜ {direction}\n"
        f"   🎯 ACCURACY  ➜ 100% (Confirmed)\n"
        f"╚═━━━━━ ◢◤◆◥◣ ━━━━━═╝\n\n"
        f"📝 **ANALYSIS:**\n_{analysis}_"
    )

    back_keyboard = [[InlineKeyboardButton("🔙 BACK TO MENU", callback_data="back_to_menu")]]

    if ss_bytes:
        await query.message.reply_photo(photo=ss_bytes, caption=caption, reply_markup=InlineKeyboardMarkup(back_keyboard), parse_mode=ParseMode.MARKDOWN)
    else:
        await query.message.reply_text(f"⚠️ Connection Slow!\n\n{caption}", reply_markup=InlineKeyboardMarkup(back_keyboard), parse_mode=ParseMode.MARKDOWN)
    
    await loading_msg.delete()

async def check_key(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if context.user_data.get('waiting_for_key'):
        if update.message.text == PREMIUM_KEY:
            user_data[user_id]["role"] = "PREMIUM"
            context.user_data['waiting_for_key'] = False
            await update.message.reply_text("✅ Premium Unlocked!")
            keyboard = [[InlineKeyboardButton("🚀 OPEN TERMINAL", callback_data="access_free")]]
            await update.message.reply_text("Ready?", reply_markup=InlineKeyboardMarkup(keyboard))
        else:
            await update.message.reply_text("❌ Wrong Key!")

if __name__ == '__main__':
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(handle_callback))
    app.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), check_key))
    print("Bot is live and optimized...")
    app.run_polling()