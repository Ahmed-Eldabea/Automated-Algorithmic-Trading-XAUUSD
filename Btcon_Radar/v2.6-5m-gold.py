import os
import sys
import time
from datetime import datetime, timezone
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import telebot

# =========================================================================
# ⚙️ 1. SECURE ENVIRONMENT INITIALIZATION & PAYLOADS
# =========================================================================
ACCOUNT_ID = 262425081              
PASSWORD = "YOUR_PASSWORD_SECRET"   
SERVER = "Exness-MT5Trial16"        
SYMBOL = "XAUUSDm"
TIMEFRAME = mt5.TIMEFRAME_M5

# Strict Risk Parameters
RISK_PERCENT = 0.01                 
FIXED_SL_DIST = 20.0                
FIXED_TP_DIST = 40.0                
BE_TRIGGER = 20.0                   
SECURE_PROFIT = 10.0                
MAX_DAILY_LOSS_PCT = 0.045          

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_CHAT_ID")
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 🛠️ 2. UTILITY MODULES
# =========================================================================

def send_msg(text):
    """Dispatches formal encrypted notifications to the Arabic operator UI."""
    try:
        bot.send_message(CHAT_ID, f"🛡️ **FUNDING PROTECTOR V2.6:**\n{text}", parse_mode="Markdown")
    except Exception:
        pass

def get_daily_pnl():
    """Computes exact dynamic realized and floating PnL for drawdown checking."""
    now = datetime.now()
    start_of_day = datetime(now.year, now.month, now.day)
    
    history = mt5.history_deals_get(start_of_day, now)
    realized_pnl = sum(d.profit + d.commission + d.swap for d in history) if history else 0.0
    
    pos = mt5.positions_get(symbol=SYMBOL)
    floating_pnl = sum(p.profit for p in pos) if pos else 0.0
    
    return realized_pnl + floating_pnl

def calculate_lot_size(current_balance, s_info):
    """Calculates lot size adapted to current account metrics and broker contract sizes."""
    risk_money = current_balance * RISK_PERCENT
    
    if s_info is None or FIXED_SL_DIST == 0:
        return 0.01
        
    contract_size = s_info.trade_contract_size
    # Adjust lot mapping dynamically to counter balance shifts
    lot = risk_money / (FIXED_SL_DIST * contract_size)
    
    min_lot = s_info.volume_min
    max_lot = min(s_info.volume_max, 5.0)
    
    return round(max(min_lot, min(lot, max_lot)), 2)

def close_all_positions(reason="System Liquidation"):
    """Liquidates all floating market vectors instantly when circuit breakers trigger."""
    positions = mt5.positions_get(symbol=SYMBOL)
    if not positions:
        return
        
    s_info = mt5.symbol_info(SYMBOL)
    if s_info is None:
        return

    for pos in positions:
        tick = mt5.symbol_info_tick(SYMBOL)
        if tick is None:
            continue
            
        type_close = mt5.ORDER_TYPE_SELL if pos.type == mt5.ORDER_TYPE_BUY else mt5.ORDER_TYPE_BUY
        price_close = tick.bid if pos.type == mt5.ORDER_TYPE_BUY else tick.ask
        
        # Safe filling mode fallback structure
        filling_mode = mt5.ORDER_FILLING_FOK if s_info.filling_mode == 1 else mt5.ORDER_FILLING_IOC
        
        request = {
            "action": mt5.TRADE_ACTION_DEAL, 
            "symbol": SYMBOL, 
            "volume": pos.volume,
            "type": type_close, 
            "position": pos.ticket, 
            "price": price_close,
            "magic": 123456, 
            "comment": reason[:31], # Restrict characters to obey MT5 bounds
            "type_time": mt5.ORDER_TIME_GTC, 
            "type_filling": filling_mode,
        }
        mt5.order_send(request)
        
    send_msg(f"🚨 *تنبيه حرج:* تم إغلاق جميع الصفقات المفتوحة فوراً! السبب: `{reason}`")

def reinitialize_session():
    """Enforces stable background session handshakes to completely bypass timeout drops."""
    mt5.shutdown()
    time.sleep(1)
    if not mt5.initialize(login=ACCOUNT_ID, password=PASSWORD, server=SERVER):
        print(f"CRITICAL: Failed to refresh MT5 core session loop. Error: {mt5.last_error()}")
        return False
    return True

# =========================================================================
# 🚀 3. CORE EXECUTION ENGINE
# =========================================================================

if not mt5.initialize(login=ACCOUNT_ID, password=PASSWORD, server=SERVER):
    print(f"CRITICAL: Initialization handshake denied: {mt5.last_error()}")
    sys.exit()

s_info_init = mt5.symbol_info(SYMBOL)
if s_info_init is None:
    print(f"CRITICAL: Target symbol {SYMBOL} is invalid on this broker node.")
    mt5.shutdown()
    sys.exit()

acc_init = mt5.account_info()
initial_daily_balance = acc_init.balance if acc_init else 5000.0

send_msg(f"✅ *تم تشغيل النظام بنجاح!*\nالبوت متصل بحساب: `{ACCOUNT_ID}`\nدرع حماية الحساب اليومي نشط عند خسارة: `{initial_daily_balance * MAX_DAILY_LOSS_PCT}`$")

while True:
    try:
        now = datetime.now(timezone.utc)
        
        # Dynamic reset of daily benchmarking balance parameters at midnight UTC
        if now.hour == 0 and now.minute == 0 and now.second < 20:
            acc_snapshot = mt5.account_info()
            if acc_snapshot:
                initial_daily_balance = acc_snapshot.balance
                print(f"SYSTEM: Balanced updated for the new day. Benchmark: ${initial_daily_balance}")

        # A. Weekend Gap Risk Mitigation Subsystem (No long hanging sleep calls)
        if now.weekday() == 4 and now.hour >= 21:
            close_all_positions("نهاية الأسبوع / إغلاق الجمعة")
            print("SYSTEM: Weekend market cooling down active. Checking in blocks...")
            time.sleep(300) 
            reinitialize_session() # Re-arm backend stack connection
            continue

        # B. Account Breaker Core Checking
        daily_pnl = get_daily_pnl()
        max_loss_allowed = initial_daily_balance * MAX_DAILY_LOSS_PCT
        
        if daily_pnl <= -max_loss_allowed:
            close_all_positions("تجاوز حد الخسارة اليومي المسموح")
            send_msg(f"🛑 *درع الحماية تم تفعيله:* تم إيقاف التداول لبقية اليوم لتفادي خسارة الحساب. الخسارة الحالية: `{daily_pnl}`$")
            time.sleep(1800) # Sleep for 30 minutes before evaluating states again
            reinitialize_session()
            continue

        # C. Trailing Break-Even Management Layer
        positions = mt5.positions_get(symbol=SYMBOL)
        s_info = mt5.symbol_info(SYMBOL)
        
        if positions and s_info:
            for pos in positions:
                tick = mt5.symbol_info_tick(SYMBOL)
                if tick is None:
                    continue
                    
                current_price = tick.bid if pos.type == mt5.ORDER_TYPE_BUY else tick.ask
                profit_dist = abs(current_price - pos.price_open)
                
                if profit_dist >= BE_TRIGGER:
                    target_sl = pos.price_open + (SECURE_PROFIT if pos.type == mt5.ORDER_TYPE_BUY else -SECURE_PROFIT)
                    target_sl = round(target_sl, s_info.digits)
                    
                    # Prevent operational overlap. Only modify if trailing parameters are unmapped
                    is_buy_unsecured = (pos.type == mt5.ORDER_TYPE_BUY and pos.sl < target_sl)
                    is_sell_unsecured = (pos.type == mt5.ORDER_TYPE_SELL and (pos.sl > target_sl or pos.sl == 0))
                    
                    if is_buy_unsecured or is_sell_unsecured:
                        req = {
                            "action": mt5.TRADE_ACTION_SLTP, 
                            "position": pos.ticket, 
                            "sl": target_sl, 
                            "tp": pos.tp
                        }
                        res = mt5.order_send(req)
                        if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                            send_msg(f"🛡️ *تأمين الصفقات:* تم زحزحة الستوب وحجز ربح `$10` للتذكرة رقم: `{pos.ticket}`")

        # D. Signal Hunting Architecture (V2.6 Quantitative Logic)
        if len(positions) == 0 and s_info:
            rates = mt5.copy_rates_from_pos(SYMBOL, TIMEFRAME, 0, 300)
            if rates is not None and len(rates) > 0:
                df = pd.DataFrame(rates)
                
                df["ema200"] = ta.ema(df["close"], 200)
                df["ema21"] = ta.ema(df["close"], 21)
                df["adx"] = ta.adx(df["high"], df["low"], df["close"])["ADX_14"]
                
                last = df.iloc[-1]
                
                buy_sig = last["close"] > last["ema200"] and last["ema21"] > last["ema200"] and last["close"] < last["ema21"]
                sell_sig = last["close"] < last["ema200"] and last["ema21"] < last["ema200"] and last["close"] > last["ema21"]

                if (buy_sig or sell_sig) and last["adx"] > 25:
                    acc = mt5.account_info()
                    if acc:
                        lot = calculate_lot_size(acc.balance, s_info)
                        tick = mt5.symbol_info_tick(SYMBOL)
                        if tick:
                            price = tick.ask if buy_sig else tick.bid
                            sl = round(price - FIXED_SL_DIST if buy_sig else price + FIXED_SL_DIST, s_info.digits)
                            tp = round(price + FIXED_TP_DIST if buy_sig else price - FIXED_TP_DIST, s_info.digits)
                            
                            filling_mode = mt5.ORDER_FILLING_FOK if s_info.filling_mode == 1 else mt5.ORDER_FILLING_IOC
                            
                            request = {
                                "action": mt5.TRADE_ACTION_DEAL, 
                                "symbol": SYMBOL, 
                                "volume": lot,
                                "type": mt5.ORDER_TYPE_BUY if buy_sig else mt5.ORDER_TYPE_SELL,
                                "price": price, 
                                "sl": sl, 
                                "tp": tp, 
                                "magic": 123456,
                                "comment": "Ultimate_V2.6", 
                                "type_time": mt5.ORDER_TIME_GTC, 
                                "type_filling": filling_mode,
                            }
                            res = mt5.order_send(request)
                            if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                                send_msg(f"🎯 *تنفيذ أمر قنص ناجح!*\nالنوع: `{'شراء 📈' if buy_sig else 'بيع 📉'}`\nحجم العقد: `{lot} Lots`\nسعر الدخول: `{price}`\nرصيد الحساب الحالي: `{acc.balance}`$")

        time.sleep(15)
        
    except Exception as e:
        print(f"Exception caught inside the production engine thread routing: {e}")
        time.sleep(10)
        try:
            reinitialize_session()
        except Exception:
            pass