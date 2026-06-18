import os
import sys
import json
from pydantic import BaseModel, Field
import MetaTrader5 as mt5
import pandas as pd
from google import genai
from google.genai import types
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

# =========================================================================
# 📊 PYDANTIC SCHEMA FOR ENFORCED DETERMINISTIC JSON OUTPUTS
# =========================================================================
class SystemStatusSchema(BaseModel):
    status: str = Field(description="System current operational status node")
    msg: str = Field(description="Greeting or verification payload message from the model")

def test_everything_now():
    """
    Executes a complete systemic handshake across MetaTrader 5, Gemini LLM Node,
    and Telegram API gateway. Verifies pipeline readiness.
    """
    print("🔄 INITIALIZING: Commencing full diagnostic infrastructure checks...")

    # ---------------------------------------------------------------------
    # 1. METATRADER 5 CORE HANDSHAKE
    # ---------------------------------------------------------------------
    if not mt5.initialize():
        print("❌ CRITICAL ERROR: Connection protocol failed to initialize MetaTrader 5.")
        return
    
    # Requesting a single bar to verify active pricing streams
    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_M5, 0, 1)
    
    # Gracefully close connection immediately after verification to release socket locks
    mt5.shutdown()
    
    if rates is None or len(rates) == 0:
        print(f"❌ CRITICAL ERROR: Failed to fetch market price for {SYMBOL}. Ensure platform charts are active.")
        return
        
    price = rates[0]['close']
    print(f"✅ METATRADER 5: Connection secure. Current Gold Spot Price: ${price}")

    # ---------------------------------------------------------------------
    # 2. GEMINI 2.5 FLASH SCHEMA VERIFICATION
    # ---------------------------------------------------------------------
    print("🤖 GEMINI AI CORE: Dispatching verification payload...")
    try:
        prompt = "Provide a system status verification update. Acknowledge your active runtime deployment state."
        
        # Deploy Structured Outputs configuration to completely eliminate text parsers errors
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=SystemStatusSchema,
                temperature=0.1
            )
        )
        
        # Load safe structured deterministic JSON payload 
        ai_data = json.loads(response.text)
        ai_message = ai_data.get("msg", "No message payload returned.")
        print(f"✅ GEMINI AI CORE: Runtime verified. Response payload: '{ai_message}'")
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: Failed to compile or parse Gemini AI node payload: {e}")
        if 'response' in locals() and hasattr(response, 'text'):
            print(f"📝 Raw Received Payload Content: \n{response.text}")
        return

    # ---------------------------------------------------------------------
    # 3. TELEGRAM GATEWAY TRANSMISSION PIPELINE
    # ---------------------------------------------------------------------
    print("📱 TELEGRAM GATEWAY: Dispatching secure network payload...")
    try:
        # Enforced proper clean Markdown structure
        msg = (
            f"🚀 *نظام الرادار: فحص جاهزية النظام نجح* 🚀\n"
            f"───────────────────\n"
            f"💰 *سعر الذهب الحالي:* `${price}`\n"
            f"🤖 *محرك الذكاء الاصطناعي:* `Gemini 2.5 Flash` ✅\n"
            f"📱 *بوابة تليجرام الشبكية:* `متصلة وآمنة` ✅\n"
            f"───────────────────\n"
            f"🌟 *حالة النظام:* البنية التحتية جاهزة تماماً للعمل والإنتاج الحالي."
        )
        
        # Enforced correct parsemode configuration to render markdown tags properly
        bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
        print("✅ SUCCESS: Diagnostic report transmitted. Verify your mobile Telegram client now.")
        
    except Exception as e:
        print(f"❌ CRITICAL ERROR: Network payload transmission failed over Telegram API: {e}")

if __name__ == "__main__":
    test_everything_now()