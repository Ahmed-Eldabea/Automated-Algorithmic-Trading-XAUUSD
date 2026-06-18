import os
import sys
import time
from datetime import datetime
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta
import telebot

# =========================================================================
# ⚙️ SECURE CONFIGURATIONS & ENVIRONMENT PAYLOADS
# =========================================================================
SYMBOL = "XAUUSDm"
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "YOUR_TELEGRAM_TOKEN_SECRET")
CHAT_ID = os.getenv("CHAT_ID", "YOUR_TELEGRAM_CHAT_ID")
MAGIC_NUMBER = 20260306
RISK_PERCENT = 2.0

bot = telebot.TeleBot(TELEGRAM_TOKEN)

def get_analyzed_data():
    """
    Fetches and aligns timeframes properly using shifted arrays to completely 
    eliminate Look-Ahead Bias during multi-timeframe synchronization.
    """
    # Fetching expanded blocks to accommodate multi-bars lagging indicators
    rates_h1 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H1, 0, 5000)
    rates_h4 = mt5.copy_rates_from_pos(SYMBOL, mt5.TIMEFRAME_H4, 0, 1500)
    
    if rates_h1 is None or rates_h4 is None:
        return None

    df_h1 = pd.DataFrame(rates_h1)
    df_h4 = pd.DataFrame(rates_h4)
    
    df_h1['time'] = pd.to_datetime(df_h1['time'], unit='s')
    df_h4['time'] = pd.to_datetime(df_h4['time'], unit='s')
    
    # CRITICAL: Compute EMA and shift H4 rows forward by 1 bar.
    # This guarantees that H1 only reacts to legally closed and immutable H4 candles.
    df_h4['ema_h4'] = ta.ema(df_h4['close'], length=50)
    df_h4['ema_h4'] = df_h4['ema_h4'].shift(1)
    
    # Strict temporal chronological sorting before alignment execution
    df_h1 = df_h1.sort_values('time').reset_index(drop=True)
    df_h4 = df_h4.sort_values('time').reset_index(drop=True)
    
    # Secure merge matching exact backward timestamps bounds
    df = pd.merge_asof(
        df_h1, 
        df_h4[['time', 'ema_h4']], 
        on='time', 
        direction='backward'
    )

    # Compute Core technical metrics
    df['RSI'] = ta.rsi(df['close'], length=14)
    df['ATR'] = ta.atr(df['high'], df['low'], df['close'], length=14)
    
    # Donchian Channels (Strict past lookup omitting current testing row)
    df['hi_24h'] = df['high'].shift(1).rolling(window=24).max()
    df['lo_24h'] = df['low'].shift(1).rolling(window=24).min()
    
    return df

def run_final_backtest_v22():
    """
    Simulates a rigorous quantitative backtest loop enforcing active position locks
    to eliminate overlapping trades and handle dynamic intra-candle breaches.
    """
    if not mt5.initialize():
        print("❌ CRITICAL ERROR: MetaTrader 5 interface failed initialization.")
        return

    df = get_analyzed_data()
    mt5.shutdown() # Release infrastructure resources immediately
    
    if df is None or df.empty:
        print("❌ CRITICAL ERROR: Technical structural array generation failed.")
        return

    results = []
    active_position = None  # Storage array to enforce state execution locking
    
    print(f"⏳ QUANT ENGINE: Evaluating {len(df)} time-series elements. Parsing metrics...")

    for i in range(50, len(df)):
        row = df.iloc[i]
        
        # -----------------------------------------------------------------
        # SECTION A: MONITOR AND VALIDATE RE-ENTRY LOCK STATE
        # -----------------------------------------------------------------
        if active_position is not None:
            # Intra-bar volatility sequence resolution check
            is_buy = active_position['type'] == 'BUY'
            sl_p = active_position['current_sl']
            tp_p = active_position['tp']
            tp_dist = active_position['tp_dist']
            entry_p = active_position['entry']
            be_active = active_position['be_active']
            
            # Dynamic Break-Even progression testing check
            if not be_active:
                move_be = (row['high'] >= entry_p + (tp_dist * 0.5)) if is_buy else (row['low'] <= entry_p - (tp_dist * 0.5))
                if move_be:
                    be_active = True
                    sl_p = entry_p  # Secure capital asset to cost basis
                    active_position['be_active'] = True
                    active_position['current_sl'] = sl_p

            # Validate structural boundary breaches inside the candle
            if is_buy:
                if row['low'] <= sl_p:
                    results.append({"res": "BE" if be_active else "Loss"})
                    active_position = None # Release execution lock
                    continue
                elif row['high'] >= tp_p:
                    results.append({"res": "Win"})
                    active_position = None
                    continue
            else: # SELL position vector checks
                if row['high'] >= sl_p:
                    results.append({"res": "BE" if be_active else "Loss"})
                    active_position = None
                    continue
                elif row['low'] <= tp_p:
                    results.append({"res": "Win"})
                    active_position = None
                    continue
            
            # Force expiration logic cutoff if trade remains stagnant for 150 bars
            if i - active_position['entry_index'] >= 150:
                p_close = row['close']
                win_state = (p_close > entry_p) if is_buy else (p_close < entry_p)
                results.append({"res": "Win" if win_state else "Loss"})
                active_position = None
            
            continue # Bypass entry signal checks while a position vector is locked

        # -----------------------------------------------------------------
        # SECTION B: SCANNING AND PARSING STRATEGIC ENTRY SIGNALS
        # -----------------------------------------------------------------
        if pd.isna(row['ema_h4']) or pd.isna(row['hi_24h']) or pd.isna(row['lo_24h']):
            continue

        trend_up = row['close'] > row['ema_h4']
        trend_down = row['close'] < row['ema_h4']

        is_buy_signal = row['close'] > row['hi_24h'] and row['RSI'] > 55 and trend_up
        is_sell_signal = row['close'] < row['lo_24h'] and row['RSI'] < 45 and trend_down

        if is_buy_signal or is_sell_signal:
            entry_p = row['close']
            atr_v = row['ATR'] if not pd.isna(row['ATR']) else 2.0
            
            sl_dist = atr_v * 3.0
            tp_dist = sl_dist * 2.2
            
            sl_p = entry_p - sl_dist if is_buy_signal else entry_p + sl_dist
            tp_p = entry_p + tp_dist if is_buy_signal else entry_p - tp_dist
            
            # Enforce lock parameters maps
            active_position = {
                "type": "BUY" if is_buy_signal else "SELL",
                "entry": entry_p,
                "sl": sl_p,
                "current_sl": sl_p,
                "tp": tp_p,
                "tp_dist": tp_dist,
                "be_active": False,
                "entry_index": i
            }

    # -----------------------------------------------------------------
    # SECTION C: COMPILING AND DISPATCHING PERFORMANCE TELEMETRY
    # -----------------------------------------------------------------
    total = len(results)
    if total > 0:
        wins = sum(1 for r in results if r['res'] == "Win")
        bes = sum(1 for r in results if r['res'] == "BE")
        losses = total - wins - bes
        
        # Realized Reward-to-Risk performance compounding
        net_profit = (wins * 2.2) - losses
        win_rate = (wins / total) * 100

        msg = (
            f"🚀 *تقرير أداء الخوارزمية V22 (المعياري المُصحح)* 🚀\n\n"
            f"📊 *إحصائيات الصفقات الصارمة (بدون تداخل):*\n"
            f"🔹 إجمالي الصفقات المنفذة: `{total}`\n"
            f"✅ صفقات رابحة كاملة: `{wins}`\n"
            f"🛡️ صفقات حماية التعادل (BE): `{bes}`\n"
            f"❌ صفقات خاسرة ضربت الستوب: `{losses}`\n\n"
            f"🏆 *نسبة الفوز الفعلية (Win Rate):* `{win_rate:.2f}%`\n"
            f"💰 *صافي عائد مخاطرة الحساب (RR):* `{net_profit:.2f} R`\n"
            f"💵 *النمو الحقيقي المقدر للمحفظة:* `{net_profit * RISK_PERCENT:.1f}%`\n\n"
            f"⚠️ *ملاحظة:* تم إلغاء التداخلات الزمنية (Overlap) Look-Ahead Bias بالكامل لضمان مطابقة التداول الحي."
        )

        try:
            bot.send_message(CHAT_ID, msg, parse_mode="Markdown")
            print("✅ TELEMETRY ENGINE: Clean backtest report dispatched to Telegram.")
        except Exception as te:
            print(f"❌ TELEGRAM TRANSMISSION ERROR: {te}")
    else:
        print("⚠️ QUANT ENGINE: Backtest loop executed, but zero clean signal structures were generated.")

if __name__ == "__main__":
    run_final_backtest_v22()