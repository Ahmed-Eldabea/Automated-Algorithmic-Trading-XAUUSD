import os
import sys
import time
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd
import matplotlib
# Force matplotlib to use a non-interactive backend to prevent memory leaks in background scripts
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import mplfinance as mpf
from google import genai
import telebot

# =========================================================================
# ⚙️ SYSTEM ENVIRONMENT CONFIGURATIONS (INTEGRATED WITH GITHUB SECRETS)
# =========================================================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN_SECRET")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_SECRET")
SYMBOL = "XAUUSD"

# Initialize Secure Client Access Infrastructure
client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

def generate_explanatory_chart():
    """
    Initializes MT5, requests expanded time-series data, plots a technical 
    candlestick chart with EMA 200, saves it safely, and cleans up memory resources.
    """
    if not mt5.initialize():
        print("❌ ERROR: Infrastructure failed to initialize MetaTrader 5.")
        return None, None
    
    # Ingesting 350 bars to strictly ensure a high-fidelity mathematically stable EMA 200 window
    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M15, 0, 350)
    mt5.shutdown() # Terminate connection immediately after fetching data
    
    if rates is None or len(rates) == 0:
        print(f"❌ ERROR: Subsystem could not fetch pricing historical array for {SYMBOL}.")
        return None, None
    
    # Process structured market dataframe
    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    df.set_index('time', inplace=True)
    
    # Compute precise Exponential Moving Average
    df['EMA200'] = df['close'].ewm(span=200, adjust=False).mean()
    last_price = round(df['close'].iloc[-1], 2)
    
    trend_text = "UP" if last_price > df['EMA200'].iloc[-1] else "DOWN"
    chart_filename = f"gold_analysis_{int(time.time())}.png" # Unique filename format to prevent OS access collision
    
    try:
        # Build technical indicators subplots array
        ap = [mpf.make_addplot(df['EMA200'], color='orange', width=1.5)]
        
        # Plot and save figure schema
        mpf.plot(
            df.tail(100), # Slice the tail for maximum scannable structural visual visibility
            type='candle', 
            style='charles', 
            addplot=ap,
            title=f'\nXAUUSD Analysis | Price: {last_price} | Trend: {trend_text}',
            ylabel='Price ($)',
            volume=False,
            savefig=dict(fname=chart_filename, dpi=100, bbox_inches='tight'),
            figscale=1.5
        )
    finally:
        # Crucial Engineering Core Cleanup: Explicitly clear graphic buffers to prevent continuous RAM leaks
        plt.close('all')
        
    market_data = {
        "price": last_price, 
        "trend": "صاعد 📈" if trend_text == "UP" else "هابط 📉"
    }
    
    return market_data, chart_filename

def generate_and_send():
    """
    Orchestrates the visualization pipeline, queries Gemini 2.5 Flash node, 
    transmits photo payload via Telegram, and removes disk file remnants.
    """
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M')
    print(f"⏳ [{current_time}] Executing technical rendering and generative validation sequence...")
    
    market_data, img_path = generate_explanatory_chart()
    
    if market_data is None or img_path is None:
        print("⚠️ WARNING: Asset array mapping aborted due to data ingestion error.")
        return False

    # Standard clean Arabic reporting prompt
    market_prompt = f"""
    أنت كبير مستشاري التداول ومحلل فني محترف لأسواق الذهب. السعر اللحظي الحالي {market_data['price']} والاتجاه العام {market_data['trend']}.
    أعطني خلاصة فنية دقيقة ومباشرة في نقاط واضحة ومحددة:
    1. القرار الاستراتيجي الحالي (شراء / بيع / انتظار).
    2. مستوى وقف الخسارة الصارم (Stop Loss) بناءً على السعر الحالي.
    3. أهداف جني الأرباح القريبة والمستهدفة (Targets).
    4. اذكر متغيراً أو خبراً اقتصادياً كبيراً واحداً مسيطراً على الأسواق الآن (مثل الفيدرالي أو التضخم).
    تنبيه هام جداً: لا تستخدم أي رموز برمجية أو تنسيقات معقدة نهائياً، اعتمد فقط على النص العادي والرموز التعبيرية المناسبة للتليجرام.
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=market_prompt
        )
        report_text = response.text
        
        caption = (
            f"🌟 **رادار الذهب الذكي (V2.5)** 🌟\n"
            f"⏰ {current_time} | 💰 {market_data['price']}\n"
            f"----------------------------\n"
            f"{report_text}\n"
            f"----------------------------\n"
            f"📅 التحديث التلقائي التالي بعد 8 ساعات."
        )

        # Secure payload transfer stream
        with open(img_path, 'rb') as photo:
            bot.send_photo(CHAT_ID, photo, caption=caption)
        
        print(f"✅ SUCCESS: Visual technical report successfully transmitted to Chat ID: {CHAT_ID}")
        return True
        
    except Exception as e:
        print(f"❌ CRITICAL: Generation loop communication or transmission failure: {e}")
        return False
        
    finally:
        # Garbage Collection Module: Ensure cached files are removed from disk storage immediately
        if img_path and os.path.exists(img_path):
            try:
                os.remove(img_path)
                print(f"🧹 Storage Garbage Collection: Cleaned temporary chart file '{img_path}'.")
            except Exception as ce:
                print(f"File deletion warning: {ce}")

if __name__ == "__main__":
    print("🚀 Sniper Visual Analytics Infrastructure Live... (8-Hour Polling Frequency Interceptor)")
    
    SECONDS_IN_8_HOURS = 8 * 60 * 60
    EMERGENCY_RETRY_DELAY = 120 # Clean structural retry gap handling moved here
    
    while True:
        success = generate_and_send()
        
        if success:
            print(f"💤 Production pipeline cycle completed. System sleeping for 8 hours...")
            time.sleep(SECONDS_IN_8_HOURS)
        else:
            print(f"⚠️ Pipeline failure caught. Initializing automatic system retry protocol in {EMERGENCY_RETRY_DELAY} seconds...")
            time.sleep(EMERGENCY_RETRY_DELAY)