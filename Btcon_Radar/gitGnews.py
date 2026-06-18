import os
import sys
from datetime import datetime
import yfinance as yf
import pandas as pd
import telebot
from google import genai

# =========================================================================
# ⚙️ SYSTEM ENVIRONMENT CONFIGURATIONS (INTEGRATED WITH GITHUB SECRETS)
# =========================================================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# Initialize API and Bot Clients Securely
client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

def get_gold_data_yf():
    """
    Ingests time-series market metrics for Gold (GC=F) from Yahoo Finance.
    Processes structural pricing arrays and calculates technical trend vectors.
    """
    try:
        gold = yf.Ticker("GC=F") 
        hist = gold.history(period="1mo", interval="1h")
        
        if hist is None or hist.empty or len(hist) < 50:
            print("CRITICAL: Insufficient time-series pricing data retrieved from Yahoo Finance.")
            return None
        
        last_price = hist['Close'].iloc[-1]
        hist['SMA50'] = hist['Close'].rolling(window=50).mean()
        last_sma50 = hist['SMA50'].iloc[-1]
        
        trend = "Upward/Bullish 📈" if last_price > last_sma50 else "Downward/Bearish 📉"
        
        return {
            "price": round(last_price, 2),
            "trend": trend,
            "high": round(hist['High'].iloc[-24:].max(), 2),  
            "low": round(hist['Low'].iloc[-24:].min(), 2)     
        }
    except Exception as e:
        print(f"ERROR: Market data ingestion failure: {e}")
        return None

def generate_and_send():
    """
    Deploys GenAI deep reasoning analytics and pipes the structured intelligence report to Telegram.
    """
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    data = get_gold_data_yf()
    
    if data is None:
        print("CRITICAL: Analytical pipeline aborted due to data failure.")
        return

    # --- CHANGED TO ENGLISH: Standard Macroeconomic & Technical Request Prompt ---
    market_prompt = f"""
    You are an expert macroeconomic strategist and technical analyst specializing in global precious metals.
    Current Real-Time Metrics: Gold Spot Price is ${data['price']}, 24-Hour High: ${data['high']}, 24-Hour Low: ${data['low']}. The prevailing technical directional trend (based on SMA50) is {data['trend']}.
    
    Provide a comprehensive, concise, mobile-optimized trading intelligence report covering:
    1. Fundamental Analysis: Current global macroeconomic drivers affecting Gold (Inflation metrics, Federal Reserve policies, or geopolitical risk vectors).
    2. Technical Analysis: Define immediate key support and resistance levels relative to the spot price.
    3. Trade Recommendation: Clear execution stance (BUY / SELL / WAIT) accompanied by logical Take Profit (TP) and Stop Loss (SL) boundaries.
    
    Ensure the layout is highly professional, clean, scannable, and formatted elegantly for Telegram using Markdown and clean financial emojis.
    """

    try:
        print("🔄 Processing generative intelligence models via Gemini 2.5 Flash Engine...")
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=market_prompt
        )
        report_text = response.text
        
        # --- CHANGED TO ENGLISH: Clean Presentation Format ---
        final_message = (
            f"🌟 **GOLD RADAR: INTEL REPORT (V2.5)** 🌟\n"
            f"⏰ Timestamp: {current_time}\n"
            f"💰 Spot Price: ${data['price']}\n"
            f"────────────────\n"
            f"{report_text}\n"
            f"────────────────\n"
            f"🤖 Automated via GitHub Actions execution loop every 2 hours."
        )

        bot.send_message(CHAT_ID, final_message, parse_mode="Markdown")
        print(f"✅ Secure Transmission Complete. Report deployed successfully at price ${data['price']}")
        
    except Exception as e:
        print(f"CRITICAL ERROR: Failed to communicate with Gemini API or Telegram Server: {e}")

if __name__ == "__main__":
    generate_and_send()