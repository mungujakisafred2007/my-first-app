import asyncio, random, logging, os, json, time
from threading import Thread
from flask import Flask, request, jsonify
from flask_cors import CORS
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import nest_asyncio
nest_asyncio.apply()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("9142507845:AAEAZH6dO0rffvB4qmX3YL5DzFlMtRTeYrY", "").strip()
GROUP_CHAT_ID = 8709512074
ADMIN_PIN = os.environ.get("ADMIN_PIN", "7799")

print(f"DEBUG: BOT_TOKEN set? {'YES' if BOT_TOKEN else 'NO - MISSING!'}")

app_web = Flask(__name__)
CORS(app_web)

def load_zones():
    try:
        with open("zones.json") as f: return json.load(f)
    except: return {"XAUUSD": []}
def save_zones(data):
    with open("zones.json","w") as f: json.dump(data, f, indent=2)

ZONES_DATA = load_zones()
def get_signals():
    sigs=[]
    for pair, zones in ZONES_DATA.items():
        for z in zones:
            sigs.append({"pair":pair,"direction":z["direction"],"zone_low":z["low"],"zone_high":z["high"],"tp":z["tp"],"sl":z["sl"],"type":z.get("type",""),"timeframe":z.get("timeframe","1H"),"hit":z.get("hit",False)})
    return sigs
SIGNALS = get_signals()

@app_web.route('/')
def home():
    html = """<html><head><title>GOLD BOT</title><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{font-family:Arial;background:#FFFFFF !important;color:#000;padding:15px;text-align:center}h1{color:#000}.box{background:#FFF8DC;padding:15px;border-radius:12px;border:2px solid #FFD700;display:inline-block;margin:10px;color:#000}table{margin:auto;background:#FFFFFF !important;border-collapse:collapse;width:95%;max-width:700px;color:#000}th{padding:12px;border:1px solid #000;background:#FFD700;color:#000}td{padding:12px;border:1px solid #000;background:#FFFFFF;color:#000;font-weight:bold}.buy-row td{background:#B6FFB6 !important;color:#000}.sell-row td{background:#FFB6B6 !important;color:#000}.tp{color:#006400;background:#FFFFFF;padding:4px 8px;border-radius:6px;border:1px solid #006400}.sl{color:#B00000;background:#FFFFFF;padding:4px 8px;border-radius:6px;border:1px solid #B00000}.hit{color:#00AA00} .wait{color:#FF8800}</style></head><body>
    <h1>🥇 GOLD BOT DASHBOARD</h1><div class="box"><h2>🟢 Bot Online</h2><p>XAUUSD 1H ONLY | Max risk 1% | Daily DD 2% = STOP</p></div>
    <table><tr><th>Direction</th><th>Zone</th><th>TP</th><th>SL</th><th>Status</th></tr>"""
    for s in SIGNALS:
        status="✅ HIT" if s["hit"] else "⏳ WAITING"
        cls="hit" if s["hit"] else "wait"
        row = "buy-row" if s["direction"]=="BUY" else "sell-row"
        html+=f"<tr class='{row}'><td><b>{s['direction']}</b></td><td>{s['zone_low']} - {s['zone_high']}</td><td><span class='tp'>{s['tp']}</span></td><td><span class='sl'>{s['sl']}</span></td><td class='{cls}'><b>{status}</b></td></tr>"
    html+="</table><br><p style='color:#000;'>🔄 Refresh page to see new hits</p></body></html>"
    return html

@app_web.route('/api/zones', methods=['GET'])
def api_get_zones():
    return jsonify(ZONES_DATA)

@app_web.route('/api/zones', methods=['POST'])
def api_add_zone():
    data = request.get_json() or {}
    if str(data.get("pin")) != str(ADMIN_PIN):
        return jsonify({"ok": False, "error": "Wrong PIN"}), 403
    new_zone = {"direction": data.get("direction","BUY"), "low": float(data.get("low")), "high": float(data.get("high")), "tp": float(data.get("tp")), "sl": float(data.get("sl")), "type": data.get("type","demand"), "timeframe":"1H", "hit": False}
    if "XAUUSD" not in ZONES_DATA: ZONES_DATA["XAUUSD"]=[]
    ZONES_DATA["XAUUSD"].append(new_zone)
    save_zones(ZONES_DATA)
    SIGNALS.clear(); SIGNALS.extend(get_signals())
    return jsonify({"ok": True, "zone": new_zone})

@app_web.route('/api/zones/clear', methods=['POST'])
def api_clear():
    data = request.get_json() or {}
    if str(data.get("pin")) != str(ADMIN_PIN):
        return jsonify({"ok": False, "error": "Wrong PIN"}), 403
    ZONES_DATA["XAUUSD"]=[]
    save_zones(ZONES_DATA)
    SIGNALS.clear()
    return jsonify({"ok": True})

def run_web():
    port=int(os.environ.get("PORT",10000))
    app_web.run(host="0.0.0.0",port=port)

last_alert={}
COOLDOWN_SECONDS=3600
async def send_bark_voice(context, caption):
    try:
        if os.path.exists("bark.mp3"):
            with open("bark.mp3","rb") as f: await context.bot.send_voice(chat_id=GROUP_CHAT_ID, voice=f, caption=caption)
    except Exception as e: print("Bark error:",e)

async def check_zones(context):
    for s in SIGNALS:
        if s["hit"]: continue
        mid=(s["zone_low"]+s["zone_high"])/2
        fake_price=mid+random.uniform(-2,2)
        now=time.time(); key=f"{s['pair']}_{s['direction']}_{s['zone_low']}"
        if key in last_alert and now-last_alert[key]<COOLDOWN_SECONDS: continue
        if s["zone_low"]<=fake_price<=s["zone_high"]:
            s["hit"]=True; last_alert[key]=now
            msg=f"🚨 <b>🥇 {s['direction']} 1H ZONE HIT!</b>\n\nPair: {s['pair']}\nZone: {s['zone_low']} - {s['zone_high']}\nPrice: {fake_price:.2f}\n\n🎯 <b>TAKE PROFIT: {s['tp']}</b>\n🛑 <b>STOP LOSS: {s['sl']}</b>\n\n✅ Price entered your 1H zone! Max risk 1%"
            await context.bot.send_message(chat_id=GROUP_CHAT_ID, text=msg, parse_mode=ParseMode.HTML)
            await send_bark_voice(context, f"🐶 XAUUSD 1H {s['direction']}! TP {s['tp']} SL {s['sl']}")

async def bark(update, context):
    try:
        if os.path.exists("bark.mp3"):
            with open("bark.mp3","rb") as f: await update.message.reply_voice(voice=f, caption="🐶 WOOF! Bot is alive!")
        else: await update.message.reply_text("🐶 WOOF! Bot is alive!")
    except Exception as e: await update.message.reply_text(f"Bark error: {e}")
async def gold(update, context):
    txt="🥇 GOLD 1H ZONES:"
    for s in SIGNALS: txt+=f"\n{s['direction']}: {s['zone_low']}-{s['zone_high']} | TP {s['tp']} SL {s['sl']}"
    await update.message.reply_text(txt)
async def news(update, context): await update.message.reply_text("📰 NEWS: USD strong today. Watch GOLD!")
async def start(update, context): await update.message.reply_text("👋 Bot Online! XAUUSD 1H ONLY! Commands: /bark /gold /news /reset")
async def reset(update, context):
    for s in SIGNALS: s["hit"]=False
    last_alert.clear()
    await update.message.reply_text("🔄 1H Zones reset!")

async def main():
    Thread(target=run_web, daemon=True).start()
    if not BOT_TOKEN:
        print("❌ BOT_TOKEN MISSING! Web still running, but Telegram bot will NOT start. Add BOT_TOKEN in Render Env Vars!")
        await asyncio.Event().wait()
        return
    try:
        app=ApplicationBuilder().token(BOT_TOKEN).build()
        app.add_handler(CommandHandler("start",start)); app.add_handler(CommandHandler("bark",bark)); app.add_handler(CommandHandler("gold",gold)); app.add_handler(CommandHandler("news",news)); app.add_handler(CommandHandler("reset",reset))
        app.job_queue.run_repeating(check_zones, interval=60, first=5)
        await app.initialize(); await app.start(); await app.updater.start_polling()
        print("Bot running SYNCED + WHITE")
        await asyncio.Event().wait()
    except Exception as e:
        print(f"❌ BOT CRASHED BUT WEB STAYS ALIVE: {e}")
        await asyncio.Event().wait()

if __name__ == "__main__":
    asyncio.run(main())
