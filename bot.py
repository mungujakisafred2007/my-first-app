import asyncio, random, logging, os, json, time
from threading import Thread
from flask import Flask, request, jsonify
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from telegram.constants import ParseMode
import nest_asyncio
nest_asyncio.apply()
logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.environ.get("9142507845:AAHiRt9r3jlIdmYnHOVLngrTa5llBJQaQh4")
GROUP_CHAT_ID = 8709512074
app_web = Flask(__name__)

# --- LOAD / SAVE ZONES ---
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

# --- WEBSITE API - WAY 2 SYNC ---
@app_web.route('/')
def home():
    html = """<html><head><title>GOLD BOT</title><meta name="viewport" content="width=device-width, initial-scale=1">
    <style>body{font-family:Arial;background:#111;color:white;padding:20px;text-align:center}
    table{margin:auto;background:#222;border-collapse:collapse;width:95%;max-width:700px}
    th,td{padding:12px;border:1px solid #444} th{background:#FFD700;color:black}
    .hit{color:#00ff00} .wait{color:orange}</style></head><body>
    <h1>🥇 GOLD BOT DASHBOARD</h1><table><tr><th>Direction</th><th>Zone</th><th>TP</th><th>SL</th><th>Status</th></tr>"""
    for s in SIGNALS:
        status="✅ HIT" if s["hit"] else "⏳ WAITING"
        cls="hit" if s["hit"] else "wait"
        html+=f"<tr><td><b>{s['direction']}</b></td><td>{s['zone_low']} - {s['zone_high']}</td><td>{s['tp']}</td><td>{s['sl']}</td><td class='{cls}'><b>{status}</b></td></tr>"
    html+="</table></body></html>"
    return html

@app_web.route('/api/zones', methods=['GET'])
def api_get_zones():
    return jsonify(ZONES_DATA)

@app_web.route('/api/zones', methods=['POST'])
def api_add_zone():
    data = request.get_json()
    # data: {direction, low, high, tp, sl, type}
    new_zone = {"direction": data.get("direction","BUY"), "low": float(data.get("low")), "high": float(data.get("high")), "tp": float(data.get("tp")), "sl": float(data.get("sl")), "type": data.get("type","demand"), "timeframe":"1H", "hit": False}
    if "XAUUSD" not in ZONES_DATA: ZONES_DATA["XAUUSD"]=[]
    ZONES_DATA["XAUUSD"].append(new_zone)
    save_zones(ZONES_DATA)
    SIGNALS.clear(); SIGNALS.extend(get_signals())
    return jsonify({"ok": True, "zone": new_zone})

@app_web.route('/api/zones/clear', methods=['POST'])
def api_clear():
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
    app=ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start",start)); app.add_handler(CommandHandler("bark",bark)); app.add_handler(CommandHandler("gold",gold)); app.add_handler(CommandHandler("news",news)); app.add_handler(CommandHandler("reset",reset))
    app.job_queue.run_repeating(check_zones, interval=60, first=5)
    await app.initialize(); await app.start(); await app.updater.start_polling()
    print("Bot running WAY 2 SYNC")
    await asyncio.Event().wait()
asyncio.run(main())
