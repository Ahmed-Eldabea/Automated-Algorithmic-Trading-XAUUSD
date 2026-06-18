import os
import sys
import time
import json
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
from google import genai
from google.genai import types
import telebot

# =========================================================================
# 🔐 SECURE ENVIRONMENT INITIALIZATION (AUTHENTICATION PAYLOADS)
# =========================================================================
ACCOUNT_ID = 262425081              
ACCOUNT_PASSWORD = "YOUR_PASSWORD"   # Stripped for runtime isolation
ACCOUNT_SERVER = "Exness-MT5Trial16" 
SYMBOL = "XAUUSDm"

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY")

# Risk Architecture Bounds
MAX_DAILY_LOSS_PCT = 4.0   
RISK_PER_TRADE_PCT = 1.0   
MAX_TRADES = 3             

client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 📊 PYDANTIC STRUCTURAL SCHEMA FOR ENFORCED JSON OUTPUTS
# =========================================================================
class TradingDecisionSchema(BaseModel):
    decision: str = Field(description="Must be strictly one of the following: 'BUY', 'SELL', or 'WAIT'")
    reason: str = Field(description="Detailed economic and mathematical justification for the operational stance")

# =========================================================================
# 🛡️ ADVANCED PROTECTION MODULES
# =========================================================================

def check_drawdown(initial_balance):
    """
    Protects account infrastructure from breaching daily drawdown parameters.
    Evaluates current Equity against the starting daily static Balance.
    """
    acc = mt5.account_info()
    if acc is None: 
        return False
        
    # Strict dynamic assessment encompassing both realized and unrealized floating metrics
    current_equity = acc.equity
    daily_drawdown = ((initial_balance - current_equity) / initial_balance) * 100.0
    
    if daily_drawdown >= MAX_DAILY_LOSS_PCT:
        msg = f"🚨 إيقاف طارئ للأنظمة: تم تجاوز الحد الأقصى للخسارة اليومية المسموحة! التراجع الحالي: {daily_drawdown:.2f}%"
        bot.send_message(CHAT_ID, msg)
        print(f"CRITICAL: Emergency Circuit Breaker triggered. Daily Drawdown: {daily_drawdown:.2f}%")
        return False
    return True

def manage_break_even():
    """
    Automated Trailing Break-Even Engine. Secures positions at 1:1 Risk-to-Reward.
    Accounting precisely for structural asset routing directions.
    """
    positions = mt5.positions_get(symbol=SYMBOL)
    if not positions: 
        return
        
    for pos in positions:
        open_p = pos.price_open
        curr_p = pos.price_current
        sl = pos.sl
        ticket = pos.ticket
        
        if sl == 0: 
            continue
            
        risk_dist = abs(open_p - sl)
        profit_dist = abs(curr_p - open_p)
        
        # Check condition for 1:1 risk payout
        if profit_dist >= risk_dist:
            # Shift SL past the entry point slightly to lock execution commission spread overheads
            if pos.type == mt5.ORDER_TYPE_BUY:
                if sl < open_p:  # Has not been moved to Break-Even yet
                    new_sl = open_p + 0.10
                    req = {"action": mt5.TRADE_ACTION_SLTP, "position": ticket, "sl": new_sl, "tp": pos.tp}
                    res = mt5.order_send(req)
                    if res.retcode == mt5.TRADE_RETCODE_DONE:
                        bot.send_message(CHAT_ID, f"🛡️ تم تأمين الصفقة الشراء {ticket} بنجاح عند نقطة التعادل (+0.10).")
            
            elif pos.type == mt5.ORDER_TYPE_SELL:
                if sl > open_p or sl == 0:
                    new_sl = open_p - 0.10
                    req = {"action": mt5.TRADE_ACTION_SLTP, "position": ticket, "sl": new_sl, "tp": pos.tp}
                    res = mt5.order_send(req)
                    if res.retcode == mt5.TRADE_RETCODE_DONE:
                        bot.send_message(CHAT_ID, f"🛡️ تم تأمين صفقة البيع {ticket} بنجاح عند نقطة التعادل (-0.10).")

def is_friday_night():
    """Implements systemic weekend gap risk mitigation rules."""
    now = datetime.now(timezone.utc)
    # Friday close monitoring at 21:00 UTC
    if now.weekday() == 4 and now.hour >= 21:
        return True
    return False

# =========================================================================
# 🧮 SYSTEMIC RISK QUANT VALVE
# =========================================================================

def calculate_lot(sl_dist):
    acc = mt5.account_info()
    symbol_info = mt5.symbol_info(SYMBOL)
    if not acc or not symbol_info or sl_dist == 0: 
        return 0.01
        
    risk_cash = acc.balance * (RISK_PER_TRADE_PCT / 100.0)
    try:
        # Dynamic contract size mapping prevents lot bloating across different brokers
        contract_size = symbol_info.trade_contract_size
        lot = risk_cash / (sl_dist * contract_size)
        
        min_lot = symbol_info.volume_min
        max_lot = min(symbol_info.volume_max, 5.0)
        
        return round(max(min_lot, min(lot, max_lot)), 2)
    except Exception: 
        return 0.01

# =========================================================================
# ⚙️ INTEGRATED AUTOMATION LOOP MULTITHREAD-MIMIC
# =========================================================================

def run_sniper_pro():
    if not mt5.initialize(): 
        print("CRITICAL: Failed to initialize MetaTrader5 Library Core.")
        return
        
    if not mt5.login(ACCOUNT_ID, password=ACCOUNT_PASSWORD, server=ACCOUNT_SERVER):
        print("CRITICAL: Broker Cloud Authentication Denied.")
        mt5.shutdown()
        return

    mt5.symbol_select(SYMBOL, True)
    s_info = mt5.symbol_info(SYMBOL)
    if s_info is None:
        print(f"CRITICAL: Symbol {SYMBOL} is invalid or completely missing from market watch.")
        return
        
    # Benchmark initial dynamic balance reference point at startup loop
    account_data = mt5.account_info()
    initial_daily_balance = account_data.balance if account_data else 0.0
    
    bot.send_message(CHAT_ID, "🚀 **Sniper Pro 2.5 Engine Activated**\nتم تأمين قنوات الاتصال والتحقق من حساب المخاطر وهيكلية الـ JSON...")
    
    last_report = time.time()

    while True:
        try:
            # Reset balance benchmarking reference point accurately at the start of a new calendar day
            now_utc = datetime.now(timezone.utc)
            if now_utc.hour == 0 and now_utc.minute == 0:
                acc_snapshot = mt5.account_info()
                if acc_snapshot: 
                    initial_daily_balance = acc_snapshot.balance

            # 1. Systemic Risk Health Check Gateways
            if not check_drawdown(initial_balance=initial_daily_balance): 
                break
            manage_break_even()
            
            # 2. Keep-Alive Heartbeat Diagnostic Reports
            if time.time() - last_report > 3600:
                bot.send_message(CHAT_ID, "🟢 **تقرير دوري:** المحرك يعمل بكفاءة، جاري مراقبة دفاتر الأسعار والمؤشرات...")
                last_report = time.time()

            # 3. Structural Signal Discovery Pipeline
            pos_count = len(mt5.positions_get(symbol=SYMBOL) or [])
            if pos_count < MAX_TRADES and not is_friday_night():
                rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M5, 0, 200)
                if rates is not None and len(rates) > 0:
                    df = pd.DataFrame(rates)
                    
                    # Execution of Quantitative Math Engines
                    df['RSI'] = ta.rsi(df['close'], length=14)
                    df['EMA'] = ta.ema(df['close'], length=200)
                    df['ATR'] = ta.atr(df['high'], df['low'], df['close'], length=14)
                    
                    last = df.iloc[-1]

                    # Structural Scanner Layer Filter
                    if last['RSI'] < 30 or last['RSI'] > 70:
                        print(f"Target Regime Encountered. RSI: {last['RSI']:.2f}. Initializing GenAI Core Validation...")
                        
                        prompt = f"""
                        Analyze XAUUSD Gold Order Book. 
                        Spot Close Price: {last['close']}, RSI(14): {last['RSI']:.2f}, EMA(200): {last['EMA']:.2f}.
                        Formulate systematic strategy validation based on strict trend tracking matching rules.
                        """
                        
                        # Structured JSON enforcement output prevents syntax parser runtime errors
                        response = client.models.generate_content(
                            model="gemini-2.5-flash", 
                            contents=prompt,
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json",
                                response_schema=TradingDecisionSchema,
                                temperature=0.1
                            )
                        )
                        
                        ai_res = json.loads(response.text)
                        decision = ai_res.get('decision')
                        
                        if decision in ["BUY", "SELL"]:
                            # Immutable Strategic Macro Trend Filters
                            is_trend_intact = (decision == "BUY" and last['close'] > last['EMA']) or \
                                              (decision == "SELL" and last['close'] < last['EMA'])
                                              
                            if is_trend_intact:
                                tick = mt5.symbol_info_tick(SYMBOL)
                                price = tick.ask if decision == "BUY" else tick.bid
                                dist = last['ATR'] * 2
                                
                                sl = round(price - dist if decision == "BUY" else price + dist, s_info.digits)
                                tp = round(price + (dist * 2) if decision == "BUY" else price - (dist * 2), s_info.digits)
                                lot = calculate_lot(dist)

                                req = {
                                    "action": mt5.TRADE_ACTION_DEAL, 
                                    "symbol": SYMBOL, 
                                    "volume": lot,
                                    "type": mt5.ORDER_TYPE_BUY if decision == "BUY" else mt5.ORDER_TYPE_SELL,
                                    "price": price, 
                                    "sl": sl, 
                                    "tp": tp, 
                                    "magic": 2026,
                                    "type_time": mt5.ORDER_TIME_GTC, 
                                    # Fallback optimization handles various execution routing schemas seamlessly
                                    "type_filling": mt5.ORDER_FILLING_FOK if s_info.filling_mode == 1 else mt5.ORDER_FILLING_IOC,
                                }
                                
                                res = mt5.order_send(req)
                                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                                    bot.send_message(
                                        CHAT_ID, 
                                        f"🎯 **تم قنص صفقة ذهب محكمة! ({decision})**\n"
                                        f"• حجم العقد: `{lot} Lots`\n"
                                        f"• سعر الدخول: `{price}`\n"
                                        f"• التبرير الاستراتيجي: *{ai_res.get('reason')}*"
                                    )
                                else:
                                    print(f"Execution Warning: Server rejected transaction payload. Code: {res.retcode if res else 'No response'}")

            time.sleep(60)
        except Exception as e:
            print(f"Exception encountered in live execution subsystem thread loop: {e}")
            time.sleep(10)

if __name__ == "__main__":
    run_sniper_pro()