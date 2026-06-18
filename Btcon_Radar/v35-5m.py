import os
import sys
import time
from datetime import datetime, timezone
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import telebot

# =========================================================================
# ⚙️ SECURE SYSTEM CONFIGURATIONS & ENVIRONMENT PAYLOADS
# =========================================================================
SYMBOL = "XAUUSDm"    
MAGIC_NUMBER = 202535 
LOT_SIZE = 0.05       
TIMEFRAME = mt5.TIMEFRAME_M5

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN_SECRET")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 🛠️ UTILITY & EXECUTION CORE MODULES
# =========================================================================

def send_telegram_msg(msg):
    """Dispatches real-time structural notifications to the operator client."""
    try:
        bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
    except Exception as e:
        print(f"❌ TELEGRAM ERROR: Failed to dispatch network broadcast: {e}")

def open_trade(action_type, sl, tp, s_info):
    """Transmits execution order matrices securely to the MetaTrader 5 trade server."""
    tick = mt5.symbol_info_tick(SYMBOL)
    if tick is None:
        print("❌ EXECUTION ERROR: Order aborted. Live pricing ticks unavailable.")
        return None
        
    price = tick.ask if action_type == mt5.ORDER_TYPE_BUY else tick.bid
    filling_mode = mt5.ORDER_FILLING_FOK if s_info.filling_mode == 1 else mt5.ORDER_FILLING_IOC
    
    request = {
        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": SYMBOL,
        "volume": LOT_SIZE,
        "type": action_type,
        "price": price,
        "sl": round(sl, s_info.digits),
        "tp": round(tp, s_info.digits),
        "magic": MAGIC_NUMBER,
        "comment": "Sniper V35 Live",
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": filling_mode,
    }
    
    result = mt5.order_send(request)
    if result.retcode != mt5.TRADE_RETCODE_DONE:
        send_telegram_msg(f"❌ *فشل فتح الصفقة:* السيرفر أرجع خطأ `{result.comment}`")
    else:
        type_str = "BUY 🔵 [شراء]" if action_type == mt5.ORDER_TYPE_BUY else "SELL 🔴 [بيع]"
        send_telegram_msg(
            f"🚀 *تم فتح صفقة حية جديدة!*\n"
            f"───────────────────\n"
            f"🔹 *النوع:* {type_str}\n"
            f"💰 *سعر الدخول:* `{price}`\n"
            f"🎯 *جني الأرباح (TP):* `{round(tp, s_info.digits)}`\n"
            f"🛡️ *وقف الخسارة (SL):* `{round(sl, s_info.digits)}`"
        )
    return result

def manage_open_positions(s_info):
    """
    Manages active position arrays and implements a secure, single-execution 
    Break-Even buffer trailing adjustment to prevent server flooding.
    """
    positions = mt5.positions_get(symbol=SYMBOL, magic=MAGIC_NUMBER)
    if not positions:
        return

    for pos in positions:
        tick = mt5.symbol_info_tick(SYMBOL)
        if tick is None:
            continue
            
        curr_price = tick.bid if pos.type == mt5.ORDER_TYPE_BUY else tick.ask
        entry_price = pos.price_open
        stop_loss = pos.sl

        # Strict Single-Execution Check: If SL is already tracking near or at entry, skip modification
        if abs(stop_loss - entry_price) < (s_info.point * 10):
            continue

        risk_dist = abs(entry_price - pos.sl_initial if hasattr(pos, 'sl_initial') and pos.sl_initial != 0 else abs(entry_price - stop_loss))
        current_profit_dist = abs(curr_price - entry_price)

        # Move SL to cost basis only when 1:1 risk reward benchmark threshold is breached
        if current_profit_dist >= risk_dist and risk_dist > 0:
            request = {
                "action": mt5.TRADE_ACTION_SLTP,
                "position": pos.ticket,
                "sl": round(entry_price, s_info.digits), 
                "tp": pos.tp
            }
            res = mt5.order_send(request)
            if res.retcode == mt5.TRADE_RETCODE_DONE:
                send_telegram_msg(f"🛡️ *تأمين الصفقات حياً:* تم زحزحة الستوب إلى نقطة الدخول (BE) للتذكرة رقم: `{pos.ticket}`")

def get_data_and_decide(s_info):
    """
    Fetches market metrics, computes technical indicators, filters using server 
    broker hours, and evaluates structural entry vectors on closed bar configurations.
    """
    rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, 300)
    if rates is None or len(rates) < 2:
        return

    df = pd.DataFrame(rates)
    
    df["rsi"] = ta.rsi(df["close"], length=14)
    df["atr"] = ta.atr(df["high"], df["low"], df["close"], length=14)
    df["adx"] = ta.adx(df["high"], df["low"], df["close"])["ADX_14"]
    df["ema50"] = ta.ema(df["close"], length=50)
    df["ema200"] = ta.ema(df["close"], length=200)

    # CRITICAL: Structural Shift to index [-2] to compute exclusively on fully closed candle frames
    confirmed_bar = df.iloc[-2]
    
    # Structural Broker-Server Hour Extraction to align liquidity windows accurately
    server_time = datetime.fromtimestamp(confirmed_bar['time'], tz=timezone.utc)
    is_liquid_time = 10 <= server_time.hour <= 18
    is_trending = confirmed_bar["adx"] > 25
    
    # Pullback Logic mapping parameters
    pullback_buy = (confirmed_bar["close"] > confirmed_bar["ema50"]) and (confirmed_bar["low"] <= confirmed_bar["ema50"] + (confirmed_bar["atr"] * 0.3))
    pullback_sell = (confirmed_bar["close"] < confirmed_bar["ema50"]) and (confirmed_bar["high"] >= confirmed_bar["ema50"] - (confirmed_bar["atr"] * 0.3))

    # Guard clause: Verify structural position boundaries
    active_positions = mt5.positions_get(symbol=SYMBOL, magic=MAGIC_NUMBER)
    
    if len(active_positions) == 0 and is_liquid_time and is_trending:
        # Long Entry Execution parameters
        if (confirmed_bar["ema50"] > confirmed_bar["ema200"]) and pullback_buy and confirmed_bar["rsi"] > 50:
            sl = confirmed_bar["close"] - (confirmed_bar["atr"] * 2.5)
            tp = confirmed_bar["close"] + (confirmed_bar["atr"] * 2.5 * 2.5)
            open_trade(mt5.ORDER_TYPE_BUY, sl, tp, s_info)
            
        # Short Entry Execution parameters
        elif (confirmed_bar["ema50"] < confirmed_bar["ema200"]) and pullback_sell and confirmed_bar["rsi"] < 50:
            sl = confirmed_bar["close"] + (confirmed_bar["atr"] * 2.5)
            tp = confirmed_bar["close"] - (confirmed_bar["atr"] * 2.5 * 2.5)
            open_trade(mt5.ORDER_TYPE_SELL, sl, tp, s_info)

# =========================================================================
# 🔄 MAIN AUTOMATION POLLING LAYER
# =========================================================================

if __name__ == "__main__":
    if not mt5.initialize():
        print("❌ CRITICAL: Infrastructure failure. MetaTrader 5 initialization refused.")
        sys.exit()
    
    symbol_info = mt5.symbol_info(SYMBOL)
    if symbol_info is None:
        print(f"❌ CRITICAL: Symbol {SYMBOL} is globally unavailable on this platform.")
        mt5.shutdown()
        sys.exit()

    print(f"✅ Sniper V35 Engine initialized successfully. Tracking vector: {SYMBOL}...")
    send_telegram_msg(f"🤖 *بوت Sniper V35 يعمل الآن بنجاح على الحساب المباشر*\n📌 *الرمز المستهدف:* `{SYMBOL}`\n📊 *حجم العقد الداخلي:* `{LOT_SIZE} Lots`")

    while True:
        try:
            # Refresh connection tracking state before loops
            manage_open_positions(symbol_info)
            get_data_and_decide(symbol_info)
            
            # 60 seconds interval buffer to optimize host CPU cycles
            time.sleep(60)
            
        except Exception as e:
            print(f"⚠️ SYSTEM WARNING: Exception intercepted inside runtime thread: {e}")
            time.sleep(10)