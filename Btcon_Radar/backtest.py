import os
import sys
import time
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta  # Fixed the package alias to standard pandas_ta
import telebot
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH

# =========================================================================
# ⚙️ CONFIGURATIONS (GOLD KING V2.6 - SYSTEM SETTINGS)
# =========================================================================
SYMBOL = "XAUUSDm" 
TIMEFRAME = mt5.TIMEFRAME_M5
INITIAL_BALANCE = 5000.0      
RISK_PERCENT = 0.01           # 1% Risk per trade
FIXED_SL_DIST = 20.0          # Fixed Stop Loss distance ($20)
FIXED_TP_DIST = 40.0          # Fixed Take Profit distance ($40 - 1:2 RR)
BE_TRIGGER = 20.0             # Break-Even activation trigger ($20 profit)
SECURE_PROFIT = 10.0          # Locked secured profit amount ($10)
MAX_DAILY_LOSS_PCT = 0.04     # Daily Risk Circuit Breaker (4%)

TELEGRAM_TOKEN = "0000000000000000000000000000"
CHAT_ID = "000000000"
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 🛠️ HELPER FUNCTIONS
# =========================================================================

def send_msg(text):
    try:
        bot.send_message(CHAT_ID, f"👑 **GOLD KING V2.6:**\n{text}")
    except Exception:
        pass

def get_daily_pnl():
    now = datetime.now()
    start_of_day = datetime(now.year, now.month, now.day)
    history = mt5.history_deals_get(start_of_day, now)
    pnl = sum(d.profit + d.commission + d.swap for d in history) if history else 0.0
    positions = mt5.positions_get(symbol=SYMBOL)
    floating = sum(p.profit for p in positions) if positions else 0.0
    return pnl + floating

def calc_lot_size(risk_money):
    # Standard gold contract size lot calculation
    lot = risk_money / FIXED_SL_DIST / 100 
    return round(max(lot, 0.01), 2)

# =========================================================================
# 🏁 LIVE TRADING EXECUTION LOOP
# =========================================================================

if not mt5.initialize():
    print("CRITICAL: Failed to initialize MetaTrader 5 engine.")
    quit()

send_msg("🚀 Core Engine Deploy Successful.\nSystematic 514 RR configuration loaded.")

while True:
    try:
        # 1. Risk Protection Circuit Breaker
        daily_pnl = get_daily_pnl()
        if daily_pnl <= -(INITIAL_BALANCE * MAX_DAILY_LOSS_PCT):
            send_msg(f"🛑 CRITICAL TRADING HALT: Daily drawdown limit reached to protect capital.\nCurrent PnL: {daily_pnl}$")
            time.sleep(3600)
            continue

        # 2. Position Lifecycle & Dynamic Trailing Management
        positions = mt5.positions_get(symbol=SYMBOL)
        for pos in positions:
            tick = mt5.symbol_info_tick(SYMBOL)
            price = tick.bid if pos.type == 0 else tick.ask
            profit_dist = abs(price - pos.price_open)
            
            # Target Trailing Break-Even Calculation
            target_sl = pos.price_open + (SECURE_PROFIT if pos.type == 0 else -SECURE_PROFIT)
            
            if profit_dist >= BE_TRIGGER:
                # Execute trade modification only if stop loss is not already secured
                if (pos.type == 0 and pos.sl < target_sl) or (pos.type == 1 and pos.sl > target_sl):
                    request = {
                        "action": mt5.TRADE_ACTION_SLTP,
                        "position": pos.ticket,
                        "sl": target_sl,
                        "tp": pos.tp
                    }
                    mt5.order_send(request)
                    send_msg(f"🛡️ Position Risk Mitigated: Capital locked with +$10 secured profit.")

        # 3. Market Signal Processing & Execution
        if len(positions) == 0:
            rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, 300)
            if rates is None or len(rates) == 0:
                time.sleep(5)
                continue
                
            df = pd.DataFrame(rates)
            df["ema200"] = ta.ema(df["close"], length=200)
            df["ema21"] = ta.ema(df["close"], length=21)
            
            adx_df = ta.adx(df["high"], df["low"], df["close"])
            df["adx"] = adx_df["ADX_14"] if adx_df is not None else 0
            
            last = df.iloc[-1]
            
            # Technical Entry Confirmation Strategy Rules
            is_up = last["close"] > last["ema200"] and last["ema21"] > last["ema200"] and last["close"] < last["ema21"]
            is_dn = last["close"] < last["ema200"] and last["ema21"] < last["ema200"] and last["close"] > last["ema21"]

            if (is_up or is_dn) and last["adx"] > 25:
                risk_money = INITIAL_BALANCE * RISK_PERCENT
                lot = calc_lot_size(risk_money)
                
                price = mt5.symbol_info_tick(SYMBOL).ask if is_up else mt5.symbol_info_tick(SYMBOL).bid
                sl = price - FIXED_SL_DIST if is_up else price + FIXED_SL_DIST
                tp = price + FIXED_TP_DIST if is_up else price - FIXED_TP_DIST
                
                request = {
                    "action": mt5.TRADE_ACTION_DEAL,
                    "symbol": SYMBOL,
                    "volume": lot,
                    "type": mt5.ORDER_TYPE_BUY if is_up else mt5.ORDER_TYPE_SELL,
                    "price": price,
                    "sl": sl,
                    "tp": tp,
                    "magic": 123456,
                    "comment": "Pure_V2.6",
                    "type_time": mt5.ORDER_TIME_GTC,
                    "type_filling": mt5.ORDER_FILLING_IOC,
                }
                res = mt5.order_send(request)
                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                    send_msg(f"✅ Order Executed Successfully!\nType: {'BUY' if is_up else 'SELL'}\nVolume: {lot} Lots")

        time.sleep(15)

    except Exception as e:
        print(f"Runtime Execution Error: {e}")
        time.sleep(10)