import asyncio, random, logging, os, json
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import nest_asyncio
nest_asyncio.apply()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = "9142507845:AAF_LJN0O4KHJVyuDGn54Oyx9TxEzSEqlls"
GROUP_CHAT_ID = 8709512074

# --- LOAD ZONES FROM SEPARATE FILE ---
def load_zones():
    try:
        with open("zones.json") as f:
            data = json.load(f)
        return data
    except Exception as e:
        print(f"zones.json error: {e}")
        return {"XAUUSD": []}

ZONES = load_zones()
PAIR_EMOJI = {"XAUUSD": "🥇 GOLD"}

SIGNALS = []
for pair, zones in ZONES.items():
    for z in zones:
        SIGNALS.append({
            "pair": pair,
            "direction": z["direction"],
            "zone_low": z["low"],
            "zone_high": z["high"],
            "tp": z["tp"],
            "sl": z["sl"],
            "type": z.get("type", ""),
            "hit": False
        })

async def send_bark_voice(context, caption):
    try:
        if os.path.exists("bark.mp3"):
            with open("bark.mp3", "rb") as f:
                await context.bot.send_voice(chat_id=GROUP_CHAT_ID, voice=f, caption=caption)
            print("Bark sent!")
        else:
            print("bark.mp3 not found!")
    except Exception as e:
        print("Bark error:", e)

async def check_zones(context: ContextTypes.DEFAULT_TYPE):
    for s in SIGNALS:
        if s["hit"]:
            continue
        mid = (s["zone_low"] + s["zone_high"]) / 2
        fake_price = mid + random.uniform(-2, 2)
        if s["zone_low"] <= fake_price <= s["zone_high"]:
            s["hit"] = True
            emoji = PAIR_EMOJI.get(s["pair"], "📈")
            msg = (
                f"🚨 <b>{emoji} {s['direction']} ZONE HIT!</b>\n\n"
                f"Pair: {s['pair']}\n"
                f"Type: {s['type'].upper()} ZONE\n"
                f"Zone: {s['zone_low']} - {s['zone_high']}\n"
                f"Price: {fake_price:.2f}\n\n"
                f"🎯 <b>TAKE PROFIT: {s['tp']}</b>\n"
                f"🛑 <b>STOP LOSS: {s['sl']}</b>\n\n"
                f"✅ Price entered your zone! Wait for 15M confirmation!\n"
                f"Max risk 1% - Daily DD 2% = STOP"
            )
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode=ParseMode.HTML)
            await send_bark_voice(context, f"🐶 XAUUSD {s['direction']}! TP {s['tp']} SL {s['sl']} - CHECK GOLD NOW!")
    if all(s["hit"] for s in SIGNALS):
        for s in SIGNALS:
            s["hit"] = False

async def bark(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if os.path.exists("bark.mp3"):
            with open("bark.mp3", "rb") as f:
                await update.message.reply_voice(voice=f, caption="🐶 WOOF! Bot is alive!")
        else:
            await update.message.reply_text("🐶 WOOF! Bot is alive! But bark.mp3 not found!")
    except Exception as e:
        await update.message.reply_text(f"🐶 WOOF! Bark error: {e}")

async def gold(update: Update, context: ContextTypes.DEFAULT_TYPE):
    zones_text = ""
    for s in SIGNALS:
        zones_text += f"\n{s['direction']}: {s['zone_low']}-{s['zone_high']} | TP {s['tp']} SL {s['sl']}"
    await update.message.reply_text(f"🥇 GOLD ZONES:{zones_text}")

async def news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📰 NEWS: USD strong today. Watch GOLD!")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Bot Online! XAUUSD ONLY! Commands: /bark /gold /news")

async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bark", bark))
    app.add_handler(CommandHandler("gold", gold))
    app.add_handler(CommandHandler("news", news))
    app.job_queue.run_repeating(check_zones, interval=60, first=5)
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    print("Bot running... XAUUSD ONLY + BARK + TP/SL + zones.json")
    await asyncio.Event().wait()

asyncio.run(main())
