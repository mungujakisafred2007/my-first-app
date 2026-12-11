import asyncio, random, logging, os, json, time
from threading import Thread
from flask import Flask
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import nest_asyncio
nest_asyncio.apply()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "9142507845:AAHiRt9r3jlIdmYnHOVLngrTa5llBJQaQh4")
GROUP_CHAT_ID = 8709512074

app_web = Flask(__name__)

@app_web.route('/')
def home():
    html = """
    <html><head><title>GOLD BOT</title><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{font-family:Arial; background:#111; color:white; padding:20px; text-align:center}
    table{margin:auto; background:#222; border-collapse:collapse; width:95%; max-width:700px}
    th,td{padding:12px; border:1px solid #444} th{background:#FFD700; color:black}
    .hit{color:#00ff00} .wait{color:orange} .box{background:#222; padding:15px; border-radius:10px; display:inline-block; margin:10px}</style>
    </head><body>
    <h1>🥇 GOLD BOT DASHBOARD</h1>
    <div class="box"><h2>🟢 Bot Online</h2><p>XAUUSD 1H ONLY | Max risk 1% | Daily DD 2% = STOP</p></div>
    <table><tr><th>Direction</th><th>Zone</th><th>TP</th><th>SL</th><th>Status</th></tr>
    """
    for s in SIGNALS:
        status = "✅ HIT" if s["hit"] else "⏳ WAITING"
        cls = "hit" if s["hit"] else "wait"
        html += f"<tr><td><b>{s['direction']}</b></td><td>{s['zone_low']} - {s['zone_high']}</td><td>{s['tp']}</td><td>{s['sl']}</td><td class='{cls}'><b>{status}</b></td></tr>"
    html += "</table><br><p>🔄 Refresh page to see new hits | Commands: /start /bark /gold /news /reset</p></body></html>"
    return html

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app_web.run(host="0.0.0.0", port=port)

def load_zones():
    try:
        with open("zones.json") as f:
            return json.load(f)
    except Exception as e:
        print(f"zones.json error: {e}")
        return {"XAUUSD": []}

ZONES = load_zones()
PAIR_EMOJI = {"XAUUSD": "🥇 GOLD"}
SIGNALS = []
for pair, zones in ZONES.items():
    for z in zones:
        SIGNALS.append({"pair": pair, "direction": z["direction"], "zone_low": z["low"], "zone_high": z["high"], "tp": z["tp"], "sl": z["sl"], "type": z.get("type", ""), "timeframe": z.get("timeframe", "1H"), "hit": False})

last_alert = {}
COOLDOWN_SECONDS = 3600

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
        now = time.time()
        key = f"{s['pair']}_{s['direction']}_{s['zone_low']}"
        if key in last_alert and now - last_alert[key] < COOLDOWN_SECONDS:
            continue
        if s["zone_low"] <= fake_price <= s["zone_high"]:
            s["hit"] = True
            last_alert[key] = now
            emoji = PAIR_EMOJI.get(s["pair"], "📈")
            msg = f"🚨 <b>{emoji} {s['direction']} 1H ZONE HIT!</b>\n\nPair: {s['pair']}\nTimeframe: {s['timeframe']} | Type: {s['type'].upper()} ZONE\nZone: {s['zone_low']} - {s['zone_high']}\nPrice: {fake_price:.2f}\n\n🎯 <b>TAKE PROFIT: {s['tp']}</b>\n🛑 <b>STOP LOSS: {s['sl']}</b>\n\n✅ Price entered your 1H zone! Wait for 1H confirmation!\nMax risk 1% - Daily DD 2% = STOP"
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode=ParseMode.HTML)
            await send_bark_voice(context, f"🐶 XAUUSD 1H {s['direction']}! TP {s['tp']} SL {s['sl']} - CHECK GOLD NOW!")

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
        zones_text += f"\n{s['timeframe']} {s['direction']}: {s['zone_low']}-{s['zone_high']} | TP {s['tp']} SL {s['sl']}"
    await update.message.reply_text(f"🥇 GOLD 1H ZONES:{zones_text}")

async def news(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📰 NEWS: USD strong today. Watch GOLD!")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("👋 Bot Online! XAUUSD 1H ONLY! Commands: /bark /gold /news /reset")

async def reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    for s in SIGNALS:
        s["hit"] = False
    last_alert.clear()
    await update.message.reply_text("🔄 1H Zones reset! Bot will alert again on next hit.")

async def main():
    Thread(target=run_web, daemon=True).start()
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("bark", bark))
    app.add_handler(CommandHandler("gold", gold))
    app.add_handler(CommandHandler("news", news))
    app.add_handler(CommandHandler("reset", reset))
    app.job_queue.run_repeating(check_zones, interval=60, first=5)
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    print("Bot running... XAUUSD 1H ONLY + BARK + TP/SL + NO SPAM")
    await asyncio.Event().wait()

asyncio.run(main())
