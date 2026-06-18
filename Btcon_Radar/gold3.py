import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
from google import genai
import telebot
import time
import json
from datetime import datetime

# =========================================================
# ACCOUNT SETTINGS
# =========================================================

ACCOUNT_ID = 262425081
ACCOUNT_PASSWORD = "GoldRadar1@"
ACCOUNT_SERVER = " Exness-MT5Trial16"

SYMBOL = "XAUUSDm"

# =========================================================
# TELEGRAM
# =========================================================

TELEGRAM_TOKEN = "8513076921:AAEfRYVcJf-N9oBgZjtz1P5MyueMXwEMEZE"
CHAT_ID = "1942509705"

# =========================================================
# GEMINI AI
# =========================================================

GEMINI_API_KEY = "GEMINI_API_KEY"

client = genai.Client(api_key=GEMINI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# =========================================================
# RISK SETTINGS
# =========================================================

MAX_DAILY_LOSS = 4
RISK_PER_TRADE = 1
MAX_TRADES = 3

# =========================================================
# CONNECT MT5
# =========================================================

def connect():

    if not mt5.initialize():
        print("MT5 init failed")
        quit()

    if not mt5.login(ACCOUNT_ID, password=ACCOUNT_PASSWORD, server=ACCOUNT_SERVER):
        print("Login failed")
        quit()

    print("Connected to account")


# =========================================================
# SESSION FILTER
# =========================================================
def session_filter():
    # استخدام التوقيت المحلي بدلاً من العالمي لسهولة الضبط
    now = datetime.now()
    hour = now.hour
    weekday = now.weekday()  # 0=الإثنين, 4=الجمعة, 5=السبت, 6=الأحد

    # 1. فلتر أيام العمل (سوق العملات يغلق السبت والأحد)
    if weekday >= 5:
        return False

    # 2. فلتر الساعات (من 9 صباحاً حتى 11 مساءً بتوقيت القاهرة/مكة)
    # هذه الفترة تغطي افتتاح لندن، سيولة نيويورك، وإغلاق اليوم
    if 9 <= hour <= 23:
        return True

    return False


# =========================================================
# SPREAD FILTER
# =========================================================

def spread_filter():

    info = mt5.symbol_info(SYMBOL)

    if info.spread > 30:
        return False

    return True


# =========================================================
# TREND FILTER H1
# =========================================================

def higher_trend():

    rates = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 200)

    df = pd.DataFrame(rates)

    df["ema50"] = df["close"].ewm(span=50).mean()
    df["ema200"] = df["close"].ewm(span=200).mean()

    last = df.iloc[-1]

    if last["ema50"] > last["ema200"]:
        return "BUY"

    return "SELL"


# =========================================================
# LOT SIZE
# =========================================================

def calculate_lot(sl_distance):

    acc = mt5.account_info()

    risk_money = acc.balance * (RISK_PER_TRADE / 100)

    lot = risk_money / (sl_distance * 100)

    lot = max(0.01, min(lot, 5))

    return round(lot,2)


# =========================================================
# BREAK EVEN
# =========================================================

def manage_positions():

    positions = mt5.positions_get(symbol=SYMBOL)

    if positions:

        for pos in positions:

            price = mt5.symbol_info_tick(SYMBOL).bid

            profit = abs(price - pos.price_open)

            risk = abs(pos.price_open - pos.sl)

            if profit >= risk:

                request = {
                    "action": mt5.TRADE_ACTION_SLTP,
                    "position": pos.ticket,
                    "sl": pos.price_open,
                    "tp": pos.tp
                }

                mt5.order_send(request)


# =========================================================
# AI DECISION
# =========================================================

def ai_decision(price,rsi):

    prompt = f"""
    Gold price {price}
    RSI {rsi}

    Decision BUY SELL WAIT
    Return JSON only
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt
    )

    text = response.text

    start = text.find("{")
    end = text.rfind("}") + 1

    data = json.loads(text[start:end])

    return data["decision"]


# =========================================================
# TRADE
# =========================================================

def open_trade(direction,price,atr):

    symbol = mt5.symbol_info(SYMBOL)

    distance = atr * 2

    if direction == "BUY":

        sl = price - distance
        tp = price + distance * 2
        order_type = mt5.ORDER_TYPE_BUY

    else:

        sl = price + distance
        tp = price - distance * 2
        order_type = mt5.ORDER_TYPE_SELL

    lot = calculate_lot(distance)

    request = {

        "action": mt5.TRADE_ACTION_DEAL,
        "symbol": SYMBOL,
        "volume": lot,
        "type": order_type,
        "price": price,
        "sl": round(sl,symbol.digits),
        "tp": round(tp,symbol.digits),
        "magic": 777,
        "type_time": mt5.ORDER_TIME_GTC,
        "type_filling": mt5.ORDER_FILLING_IOC

    }

    result = mt5.order_send(request)

    if result.retcode == mt5.TRADE_RETCODE_DONE:

        bot.send_message(
        CHAT_ID,
        f"Trade opened {direction} lot {lot}"
        )


# =========================================================
# MAIN LOOP
# =========================================================

def run_bot():

    connect()

    bot.send_message(CHAT_ID,"Sniper Pro 6.0 started")

    while True:

        try:

            if not session_filter():
                time.sleep(60)
                continue

            if not spread_filter():
                time.sleep(60)
                continue

            positions = mt5.positions_get(symbol=SYMBOL)

            if positions and len(positions) >= MAX_TRADES:

                manage_positions()
                time.sleep(60)
                continue

            rates = mt5.copy_rates_from_pos(
                SYMBOL,
                mt5.TIMEFRAME_M5,
                0,
                200
            )

            df = pd.DataFrame(rates)

            df["rsi"] = ta.rsi(df["close"],length=14)

            df["atr"] = ta.atr(
                df["high"],
                df["low"],
                df["close"],
                length=14
            )

            last = df.iloc[-1]

            trend = higher_trend()

            decision = ai_decision(
                last["close"],
                last["rsi"]
            )

            if decision == trend:

                tick = mt5.symbol_info_tick(SYMBOL)

                price = tick.ask if decision=="BUY" else tick.bid

                open_trade(
                    decision,
                    price,
                    last["atr"]
                )

            manage_positions()

            time.sleep(60)

        except Exception as e:

            print(e)

            time.sleep(10)


# =========================================================

if __name__ == "__main__":

    run_bot()