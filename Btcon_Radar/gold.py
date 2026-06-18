import os
import sys
import time
import json
import re
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
from google import genai
from google.genai import types
import telebot

# =========================================================================
# 🔐 GITHUB SECRETS / ENVIRONMENT VARIABLES AUTHENTICATION
# =========================================================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN_SECRET")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_SECRET")
SYMBOL = "XAUUSD"

# Initialize Client Gateways
client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================================
# 📊 PYDANTIC STRUCTURAL SCHEMA FOR SECURE GENERATIVE JSON
# =========================================================================
class AIAnalysisResponse(BaseModel):
    decision: str = Field(description="Strict execution command: must be either 'BUY', 'SELL', or 'WAIT'")
    reason: str = Field(description="Comprehensive technical and macroeconomic justification for the trade")
    confidence: int = Field(description="Numerical confidence scoring bounded between 0 and 100")

# =========================================================================
# 🛠️ CORE QUANTITATIVE SUBSYSTEMS
# =========================================================================

def calculate_lot_size(risk_percent, sl_dist):
    """
    Computes strict institutional position sizing for Gold based on dynamic contract parameters.
    Formula accounts for Broker Contract Size and Point values explicitly.
    """
    account_info = mt5.account_info()
    symbol_info = mt5.symbol_info(SYMBOL)
    
    if account_info is None or symbol_info is None or sl_dist == 0: 
        return 0.01
    
    # Calculate deterministic cash exposure cap
    risk_amount = account_info.balance * (risk_percent / 100.0)
    
    try:
        # Contract Size for Gold is typically 100. Trade Value per Lot = Lot * Distance * Contract Size
        contract_size = symbol_info.trade_contract_size
        lot = risk_amount / (sl_dist * contract_size)
        
        # Enforce structural margin limits and volume constraints
        min_lot = symbol_info.volume_min
        max_lot = min(symbol_info.volume_max, 5.0)  # Bound to max 5 lots for protection
        
        return round(max(min_lot, min(lot, max_lot)), 2)
    except Exception: 
        return 0.01

def get_active_trades_count():
    positions = mt5.positions_get(symbol=SYMBOL)
    return len(positions) if positions else 0

def get_economic_news():
    """
    Queries the built-in MT5 terminal terminal calendar to fetch high-impact economic news events.
    """
    try:
        utc_from = datetime.now(timezone.utc)
        news = mt5.calendar_get(currency="USD", datetime_from=utc_from)
        if news is None or len(news) == 0:
            return "No high-impact macroeconomic data releases scheduled for USD."
        
        # Filter for Medium (2) and High (3) impact macro events
        high_impact = [f"{n.name} (Impact Level: {n.importance})" for n in news if n.importance > 1]
        return "\n".join(high_impact[:3]) if high_impact else "Low microeconomic volatility expected."
    except Exception: 
        return "Economic Calendar subsystem temporarily offline."

def ask_ai_pro(df, news_summary):
    """
    Executes a structured analytical request to Gemini 2.5 Flash Engine.
    Enforces a strict Pydantic JSON output contract preventing any parsing overhead crash.
    """
    recent_data = df[['close', 'RSI', 'EMA_200', 'ATR']].tail(10).to_string()
    
    prompt = f"""
    You are an elite institutional quantitative gold trader analyzing XAUUSD.
    
    Recent 5-Minute Technical Time-Series Matrix:
    {recent_data}
    
    Live Scheduled Economic News Pipeline:
    {news_summary}
    
    Mandatory Systematic Strategy Rules:
    1. BUY Execution Strategy: Trigger ONLY if Close Price > EMA_200 AND RSI is Oversold (<30) or recovering.
    2. SELL Execution Strategy: Trigger ONLY if Close Price < EMA_200 AND RSI is Overbought (>70) or breaking down.
    3. ATR Rule: Ensure ATR indicates sufficient volume expansion to sustain the trade momentum.
    """
    
    try:
        print("🔄 Deploying Gemini 2.5 Structured Analytics Engine...")
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AIAnalysisResponse,
                temperature=0.1 # Low variance configuration for stable decisions
            ),
        )
        # Guarantees flawless type conversion due to client-side validation
        return json.loads(response.text)
    except Exception as e:
        print(f"CRITICAL: Generative AI Node Error: {e}")
        return {"decision": "WAIT", "reason": "System error during AI synthesis loop.", "confidence": 0}

# =========================================================================
# 🚀 LIVE AUTOMATED EXECUTION LOOP
# =========================================================================

def run_sniper_pro():
    if not mt5.initialize(): 
        print("CRITICAL: MT5 Terminal Interface Engine initialization failed.")
        return

    # Activate structural data routing for target asset
    mt5.symbol_select(SYMBOL, True)
    symbol_info = mt5.symbol_info(SYMBOL)
    if symbol_info is None:
        print(f"CRITICAL: Target symbol {SYMBOL} not found or inactive.")
        mt5.shutdown()
        return
        
    print(f"🚀 Sniper Pro 2.5 Production Core Activated for {SYMBOL}")
    bot.send_message(CHAT_ID, f"✅ **Sniper Pro 2.5 Live Operational Infrastructure**\nنظام قناص الذهب يعمل الآن باحترافية وتأمين JSON كامل...")

    last_report_time = time.time()

    while True:
        try:
            # Hourly Diagnostic Heartbeat Report
            if time.time() - last_report_time > 3600:
                bot.send_message(CHAT_ID, "📊 **Heartbeat Diagnostic:** Sniper Pro engine is online. Monitoring market order books...")
                last_report_time = time.time()

            # Enforce strict maximum global exposure bounds (Max 3 concurrent open positions)
            if get_active_trades_count() < 3:
                rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M5, 0, 200)
                if rates is not None and len(rates) > 0:
                    df = pd.DataFrame(rates)
                    
                    # Mathematical Indicator Pipelines
                    df['RSI'] = ta.rsi(df['close'], length=14)
                    df['EMA_200'] = ta.ema(df['close'], length=200)
                    df['ATR'] = ta.atr(df['high'], df['low'], df['close'], length=14)
                    
                    last_row = df.iloc[-1]
                    
                    # Preliminary structural filter: Scan for extreme pricing regimes
                    if last_row['RSI'] < 30 or last_row['RSI'] > 70:
                        print(f"🎯 Target Regime Identified. RSI: {last_row['RSI']:.2f}. Executing AI Validation...")
                        
                        news = get_economic_news()
                        ai_res = ask_ai_pro(df, news)
                        
                        decision = ai_res.get('decision')
                        confidence = ai_res.get('confidence', 0)
                        
                        if decision in ["BUY", "SELL"] and confidence >= 85:
                            # Immutable Execution Trend Filter Layer
                            is_trend_valid = (decision == "BUY" and last_row['close'] > last_row['EMA_200']) or \
                                             (decision == "SELL" and last_row['close'] < last_row['EMA_200'])
                            
                            if is_trend_valid:
                                tick = mt5.symbol_info_tick(SYMBOL)
                                digits = symbol_info.digits
                                
                                price = tick.ask if decision == "BUY" else tick.bid
                                sl_dist = last_row['ATR'] * 2
                                
                                # Round prices strictly to symbol specifications to prevent execution rejection
                                sl = round(price - sl_dist if decision == "BUY" else price + sl_dist, digits)
                                tp = round(price + (sl_dist * 2) if decision == "BUY" else price - (sl_dist * 2), digits)
                                
                                # Compute strict 1% mathematical risk volume allocation
                                lot = calculate_lot_size(1.0, sl_dist)
                                
                                # Dynamic Routing Execution Payload Block
                                request = {
                                    "action": mt5.TRADE_ACTION_DEAL,
                                    "symbol": SYMBOL, 
                                    "volume": lot,
                                    "type": mt5.ORDER_TYPE_BUY if decision == "BUY" else mt5.ORDER_TYPE_SELL,
                                    "price": price, 
                                    "sl": sl, 
                                    "tp": tp, 
                                    "magic": 2026,
                                    "comment": "Sniper Pro 2.5",
                                    "type_time": mt5.ORDER_TIME_GTC,
                                    # Fallback to standard broad compliance routing (FOK/RETURN adaptation)
                                    "type_filling": mt5.ORDER_FILLING_FOK if symbol_info.filling_mode == 1 else mt5.ORDER_FILLING_IOC,
                                }
                                
                                res = mt5.order_send(request)
                                if res and res.retcode == mt5.TRADE_RETCODE_DONE:
                                    bot.send_message(
                                        CHAT_ID, 
                                        f"🎯 **تم قنص صفقة ذهب ناجحة!**\n"
                                        f"القرار: `{decision}`\n"
                                        f"حجم العقد: `{lot} Lots`\n"
                                        f"سعر التنفيذ: `{price}`\n"
                                        f"السبب: *{ai_res.get('reason')}*"
                                    )
                                else:
                                    print(f"WARNING: Order routing rejected by broker server. Return Code: {res.retcode if res else 'No response'}")

            time.sleep(60) # Polling cycle dynamic iteration rate
            
        except Exception as e:
            if "429" in str(e):
                print("⏳ API Quota Limit Hit. Suspending execution loop for 120 seconds...")
                time.sleep(120)
            else:
                print(f"Runtime Exception caught in execution core: {e}")
                time.sleep(10)

if __name__ == "__main__":
    run_sniper_pro()