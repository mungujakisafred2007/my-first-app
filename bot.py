import asyncio, random, logging
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import nest_asyncio
nest_asyncio.apply()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = "9142507845:AAGfvJ8OoQzR1kEHNCHX3KiLac92OpsWRTE"
GROUP_CHAT_ID = 8709512074

# --- 1. ZONES ---
ZONES = {
    "XAUUSD": [("BUY", 2635.0, 2642.0), ("SELL", 2665.0, 2672.0)],
    "EURUSD": [("BUY", 1.0820, 1.0840), ("SELL", 1.0890, 1.0910)],
    "GBPUSD": [("BUY", 1.2680, 1.2700), ("SELL", 1.2780, 1.2800)],
    "BTCUSD": [("BUY", 96000, 97500), ("SELL", 101000, 102500)],
    "USDJPY": [("BUY", 149.20, 149.50), ("SELL", 151.20, 151.50)],
}
PAIR_EMOJI = {"XAUUSD":"🥇 GOLD","EURUSD":"💶 EUR/USD","GBPUSD":"💷 GBP/USD","BTCUSD":"₿ BTC/USD","USDJPY":"💴 USD/JPY"}
SIGNALS = []
for pair, zones in ZONES.items():
    for direction, low, high in zones:
        SIGNALS.append({"pair":pair,"direction":direction,"zone_low":low,"zone_high":high,"hit":False})

async def check_zones(context: ContextTypes.DEFAULT_TYPE):
    for s in SIGNALS:
        if s["hit"]: continue
        mid = (s["zone_low"]+s["zone_high"])/2
        fake_price = mid + random.uniform(-2,2) if "JPY" not in s["pair"] else mid + random.uniform(-0.3,0.3)
        if s["zone_low"] <= fake_price <= s["zone_high"]:
            s["hit"]=True
            emoji = PAIR_EMOJI[s["pair"]]
            msg = f"🚨 <b>{emoji} {s['direction']} ZONE HIT!</b>\n\nPair: {s['pair']}\nZone: {s['zone_low']} - {s['zone_high']}\nPrice: {fake_price:.2f}\n\n✅ Price entered your zone! Watch for confirmation!"
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode=ParseMode.HTML)
    if all(s["hit"] for s in SIGNALS):
        for s in SIGNALS: s["hit"]=False

# --- 2. BARK ---
async def bark(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("🐶 WOOF! Bot is alive! Try /gold /news")

async def gold(update: Update, context: ContextTypes.DEFAULT_TYPE):
    price = 2645 + random.uniform(-10,10)
    await update.message.reply_text(f"🥇 GOLD: ${price:.2f}\nZone BUY: 2635-2642 | SELL: 2665-2672")

async def news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📰 NEWS: USD strong today. Watch GOLD + EURUSD!")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Bot Online! Commands: /bark /gold /news")

async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bark", bark))
    app.add_handler(CommandHandler("gold", gold))
    app.add_handler(CommandHandler("news", news))
    app.job_queue.run_repeating(check_zones, interval=60, first=5)
    await app.initialize(); await app.start(); await app.updater.start_polling()
    print("Bot running...")
    await asyncio.Event().wait()

asyncio.run(main())
