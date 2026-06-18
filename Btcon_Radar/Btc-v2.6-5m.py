import os
import sys
import time
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta  # Standardized stable package alias
import telebot

# =========================================================================
# 🔐 1. AUTHENTICATION & BROKER CONNECTION INFRASTRUCTURE
# =========================================================================
ACCOUNT_ID = 10000000              # Placeholder for Live Funding Account ID
PASSWORD = "SECURE_PASSWORD"       # Placeholder for Trading Account Password
SERVER = "BROKER_LIVE_SERVER"      # Placeholder for Broker Server Name

# =========================================================================
# ⚙️ 2. QUANTITATIVE TRADING PARAMETERS (BTCUSD SYSTEM SETTINGS)
# =========================================================================
SYMBOL = "BTCUSD"                  # Ensure symbol matching (e.g., BTCUSD.m)
TIMEFRAME = mt5.TIMEFRAME_M5
INITIAL_BALANCE = 5000.0           # Initial capital base
RISK_PERCENT = 0.005               # Conservative 0.5% risk exposure per trade
FIXED_SL_DIST = 500.0              # $500 Stop Loss distance from entry
FIXED_TP_DIST = 1000.0             # $1000 Take Profit target (1:2 RR Ratio)
BE_TRIGGER = 500.0                 # Break-Even trailing activation trigger ($500 profit)
SECURE_PROFIT = 200.0              # Locked secured profit upon activation ($200)
MAX_DAILY_LOSS_PCT = 0.045         # Daily Risk Circuit Breaker limit (4.5%)

# Telegram Notification Engine Configuration
TELEGRAM_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE"
CHAT_ID = "YOUR_TELEGRAM_CHAT_ID_HERE"
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 🛠️ 3. CORE QUANTITATIVE HELPER FUNCTIONS
# =========================================================================

def send_msg(text):
    try:
        bot.send_message(CHAT_ID, f"₿ **BTC RADAR V2.6:**\n{text}")
    except Exception:
        pass

def get_daily_pnl():
    now = datetime.now()
    start_of_day = datetime(now.year, now.month, now.day)
    history = mt5.history_deals_get(start_of_day, now)
    pnl = sum(d.profit + d.commission + d.swap for d in history) if history else 0.0
    pos = mt5.positions_get(symbol=SYMBOL)
    floating = sum(p.profit for p in pos) if pos else 0.0
    return pnl + floating

def calculate_lot_size(current_balance):
    # Dynamic Crypto position-sizing based on asset contract specifications
    risk_money = current_balance * RISK_PERCENT
    lot = risk_money / FIXED_SL_DIST
    return round(max(lot, 0.01), 2)

# =========================================================================
# 🚀 4. LIVE TRADING EXECUTION LOOP ENGINE
# =========================================================================

if not mt5.initialize(login=ACCOUNT_ID, password=PASSWORD, server=SERVER):
    print(f"CRITICAL: Connection initialization failed: {mt5.last_error()}")
    quit()

send_msg(f"🚀 Core Execution Engine Online.\nTarget ID: {ACCOUNT_ID}\nTrade Exposure Cap: ${INITIAL_BALANCE * RISK_PERCENT}")

while True:
    try:
        # A. Account Protection Circuit Breaker Inspection
        daily_pnl = get_daily_pnl()
        if daily_pnl <= -(INITIAL_BALANCE * MAX_DAILY_LOSS_PCT):
            send_msg(f"🛑 CRITICAL TRADING HALT: Daily drawdown limit breach detected.\nCurrent Drawdown: {daily_pnl}$")
            time.sleep(3600)
            continue

        # B. Position Management & Dynamic Capital Locking (Trailing Risk)
        positions = mt5.positions_get(symbol=SYMBOL)
        for pos in positions:
            tick = mt5.symbol_info_tick(SYMBOL)
            current_price = tick.bid if pos.type == 0 else tick.ask
            profit_dist = abs(current_price - pos.price_open)
            
            if profit_dist >= BE_TRIGGER:
                target_sl = pos.price_open + (SECURE_PROFIT if pos.type == 0 else -SECURE_PROFIT)
                
                # Execute automated risk modification if not already secured
                if (pos.type == 0 and pos.sl < target_sl) or (pos.type == 1 and pos.sl > target_sl):
                    req = {
                        "action": mt5.TRADE_ACTION_SLTP, 
                        "position": pos.ticket, 
                        "sl": target_sl, 
                        "tp": pos.tp
                    }
                    mt5.order_send(req)
                    send_msg(f"🛡️ Position Risk Mitigated: Break-Even activated with +${SECURE_PROFIT} locked profit.")

        # C. Systematic Market Scanner (V2.6 Algorithmic Trend Strategy)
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
            buy_sig = last["close"] > last["ema200"] and last["ema21"] > last["ema200"] and last["close"] < last["ema21"]
            sell_sig = last["close"] < last["ema200"] and last["ema21"] < last["ema200"] and last["close"] > last["ema21"]

            # Strategy rule: Trigger entry signals on optimized regime thresholds
            if (buy_sig or sell_sig) and last["adx"] > 20: 
                acc = mt5.account_info()
                if acc is not None:
                    lot = calculate_lot_size(acc.balance)
                    price = mt5.symbol_info_tick(SYMBOL).ask if buy_sig else mt5.symbol_info_tick(SYMBOL).bid
                    sl = price - FIXED_SL_DIST if buy_sig else price + FIXED_SL_DIST
                    tp = price + FIXED_TP_DIST if buy_sig else price - FIXED_TP_DIST
                    
                    request = {
                        "action": mt5.TRADE_ACTION_DEAL, 
                        "symbol": SYMBOL, 
                        "volume": lot,
                        "type": mt5.ORDER_TYPE_BUY if buy_sig else mt5.ORDER_TYPE_SELL,
                        "price": price, 
                        "sl": sl, 
                        "tp": tp, 
                        "magic": 999999,
                        "comment": "BTC_V2.6_Live", 
                        "type_time": mt5.ORDER_TIME_GTC, 
                        "type_filling": mt5.ORDER_FILLING_IOC,
                    }
                    res = mt5.order_send(request)
                    if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                        send_msg(f"✅ Systematic Order Deployed!\nDirection: {'BUY' if buy_sig else 'SELL'}\nVolume: {lot} Lots\nExecution Price: {price}")

        time.sleep(20) # Iteration interval polling rate
        
    except Exception as e:
        print(f"Runtime Execution Error: {e}")
        time.sleep(10)