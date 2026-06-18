import os
import sys
import time
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd
from google import genai
import telebot

# =========================================================================
# ⚙️ SYSTEM ENVIRONMENT CONFIGURATIONS (INTEGRATED WITH GITHUB SECRETS)
# =========================================================================
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN_SECRET")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "YOUR_GEMINI_API_KEY_SECRET")
SYMBOL = "XAUUSD"

# Initialize Client Gateways Securely
client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

def get_gold_data():
    """
    Initializes MT5 session, pulls a secure block of historical time-series data,
    calculates an accurate EMA 200 directional filter, and releases resources.
    """
    if not mt5.initialize():
        print("❌ ERROR: Failed to initialize MetaTrader 5 connection.")
        return None
    
    # Pulled 300 periods to guarantee a mathematically stable 200-period EMA window Calculation
    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 300)
    
    # Graceful resources termination post data extraction
    mt5.shutdown()
    
    if rates is None or len(rates) == 0:
        print(f"❌ ERROR: Subsystem failed to retrieve market data for symbol: {SYMBOL}")
        return None
    
    df = pd.DataFrame(rates)
    last_price = df['close'].iloc[-1]
    
    # Accurate exponential moving average processing on verified dataset size
    df['EMA200'] = df['close'].ewm(span=200, adjust=False).mean()
    last_ema200 = df['EMA200'].iloc[-1]
    
    trend = "صاعد 📈" if last_price > last_ema200 else "هابط 📉"
    
    return {
        "price": round(last_price, 2),
        "trend": trend
    }

def generate_and_send():
    """
    Main pipeline orchestration. Ingests mathematical data, passes contextual prompt 
    to Gemini 2.5 Flash, and publishes output payload to Telegram.
    """
    current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    print(f"⏳ [{current_time}] Ingesting market metrics and initiating generative synthesis...")
    
    data = get_gold_data()
    if data is None:
        print("⚠️ WARNING: Data ingestion block empty. Postponing cycle validation.")
        return False # Signal a failure state to the execution loop

    market_prompt = f"""
    أنت كبير محللي أسواق المال والخبير الاقتصادي الأول لأسواق المعادن الثمينة.
    المعطيات الفنية الحالية: السعر اللحظي للذهب هو {data['price']} دولار، والاتجاه الفني العام (بناءً على EMA 200) هو {data['trend']}.
    
    المطلوب منك صياغة تقرير شامل وموجز ومنظم ومناسب تماماً للمتداولين عبر الهاتف:
    1. الجانب الإخباري الأساسي: ابحث واذكر أهم الأحداث الاقتصادية الحالية (مثل بيانات التضخم الأمريكية، توجهات السياسة النقدية للفيدرالي، والتوترات الجيوسياسية) وأثرها الفعلي على تحركات الذهب الآن.
    2. الجانب الفني الكمي: ادمج مستويات السعر الحالية {data['price']} مع دلالة متوسط الـ 200 ساعة {data['trend']}.
    3. التوصية الاستراتيجية النهائية: حدد الموقف الصارم والواضح الآن (شراء / بيع / انتظار) مع ذكر السبب الفني باختصار شديد.
    4. إدارة المخاطر والأهداف الرقمية: حدد مستويات واضحة لكل من جني الأرباح (TP) ووقف الخسارة (SL) تتناسب منطقياً مع معطيات السعر الحالية.
    
    صغ التقرير بأسلوب احترافي مالي رفيع وجذاب لعين القارئ العربي باستخدام الرموز التعبيرية والتنسيق العريض (Markdown).
    """

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash", 
            contents=market_prompt
        )
        report_text = response.text
        
        final_message = (
            f"🌟 **رادار الذهب: تقرير شامل (فني + إخباري)** 🌟\n"
            f"⏰ التوقيت: {current_time}\n"
            f"────────────────\n"
            f"{report_text}\n"
            f"────────────────\n"
            f"📢 التحديث القادم تلقائياً بعد 8 ساعات."
        )

        bot.send_message(CHAT_ID, final_message, parse_mode="Markdown")
        print(f"✅ SUCCESS: Strategic market intelligence report deployed at price: ${data['price']}")
        return True # Signal a clean successful execution execution state
        
    except Exception as e:
        print(f"❌ CRITICAL: Generation or transmission pipeline failed: {e}")
        return False

if __name__ == "__main__":
    print("🚀 Sniper Market Intelligence Automation Subsystem Online... (8-Hour Cycle Interceptor)")
    
    SECONDS_IN_8_HOURS = 8 * 60 * 60
    RETRY_DELAY_SECONDS = 60 # Retry gap if connection or transmission drops
    
    while True:
        success = generate_and_send()
        
        if success:
            print(f"💤 Operational loop completed successfully. Sleeping for 8 hours...")
            time.sleep(SECONDS_IN_8_HOURS)
        else:
            print(f"⚠️ Pipeline deployment failed. Retrying network and data handshake in {RETRY_DELAY_SECONDS} seconds...")
            time.sleep(RETRY_DELAY_SECONDS)