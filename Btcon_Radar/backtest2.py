import os
import sys
from datetime import datetime, timedelta
import MetaTrader5 as mt5
import pandas as pd
import pandas_ta as ta

# =========================================================================
# ⚙️ SIMULATION CONFIGURATIONS (MATCHING LIVE INFRASTRUCTURE)
# =========================================================================
SYMBOL = "XAUUSDm" 
TIMEFRAME = mt5.TIMEFRAME_M5
INITIAL_BALANCE = 5000.0
RISK_PERCENT = 0.01          # 1% risk per position
FIXED_SL = 20.0              # $20 Stop Loss distance
FIXED_TP = 40.0              # $40 Take Profit distance (1:2 RR)
BE_TRIGGER = 20.0            # Break-Even trigger at $20 profit
SECURE_PROFIT = 10.0         # Locked secured profit (+0.5 RR)
MAX_DAILY_LOSS_PCT = 0.045    # Daily Circuit Breaker (4.5%)

# Historical Backtest Window (Last 2 Years)
END_DATE = datetime.now()
START_DATE = END_DATE - timedelta(days=365 * 2)

def run_ultimate_backtest():
    if not mt5.initialize():
        print("CRITICAL: Failed to initialize MetaTrader 5 historical engine.")
        return

    print(f"⏳ Ingesting M5 historical time-series data for {SYMBOL}...")
    rates = mt5.copy_rates_range(SYMBOL, TIMEFRAME, START_DATE, END_DATE)
    
    if rates is None or len(rates) == 0:
        print("CRITICAL: Zero data candles retrieved. Execution halted.")
        mt5.shutdown()
        return

    df = pd.DataFrame(rates)
    df['time'] = pd.to_datetime(df['time'], unit='s')
    
    print("📈 Generating advanced mathematical indicators (EMA & ADX)...")
    df["ema200"] = ta.ema(df["close"], length=200)
    df["ema21"] = ta.ema(df["close"], length=21)
    
    adx_df = ta.adx(df["high"], df["low"], df["close"])
    df["adx"] = adx_df["ADX_14"] if adx_df is not None else 0

    # Simulation Variables
    balance = INITIAL_BALANCE
    daily_pnl = 0.0
    last_day = None
    results = []
    active_pos = None

    print(f"🚀 Launching deterministic simulation engine over {len(df)} candles...")

    for i in range(200, len(df)):
        row = df.iloc[i]
        current_day = row['time'].date()

        # Reset daily PnL tracker at midnight
        if last_day != current_day:
            daily_pnl = 0.0
            last_day = current_day

        # 1. Daily Risk Protection Circuit Breaker
        if daily_pnl <= -(INITIAL_BALANCE * MAX_DAILY_LOSS_PCT):
            if active_pos: 
                active_pos = None  # Force close position on circuit breaker
            continue

        # 2. Friday Market Hours Risk Mitigation (Force Close at 21:00 UTC)
        if row['time'].weekday() == 4 and row['time'].hour >= 21:
            if active_pos:
                pnl = (row['close'] - active_pos['entry']) if active_pos['type'] == "BUY" else (active_pos['entry'] - row['close'])
                results.append(pnl / FIXED_SL)
                active_pos = None
            continue

        # 3. Position Strategy Execution
        if active_pos is None:
            # V2.6 Pure Trend Filtering Strategy Rules
            up = row["close"] > row["ema200"] and row["ema21"] > row["ema200"] and row["close"] < row["ema21"]
            dn = row["close"] < row["ema200"] and row["ema21"] < row["ema200"] and row["close"] > row["ema21"]
            
            if (up or dn) and row["adx"] > 25:
                active_pos = {
                    "type": "BUY" if up else "SELL",
                    "entry": row["close"],
                    "sl": row["close"] - FIXED_SL if up else row["close"] + FIXED_SL,
                    "tp": row["close"] + FIXED_TP if up else row["close"] - FIXED_TP,
                    "is_secured": False
                }
        
        else:
            # Position Dynamic Management Loop
            dist = abs(row["close"] - active_pos["entry"])
            
            # Active Risk Mitigation Logic (Locking in +0.5 RR)
            if not active_pos["is_secured"] and dist >= BE_TRIGGER:
                active_pos["is_secured"] = True
                active_pos["sl"] = active_pos["entry"] + (SECURE_PROFIT if active_pos["type"] == "BUY" else -SECURE_PROFIT)

            # Execution Bias Resolution (Checking if both targets hit in the same candle)
            hit_tp = (row["high"] >= active_pos["tp"]) if active_pos["type"] == "BUY" else (row["low"] <= active_pos["tp"])
            hit_sl = (row["low"] <= active_pos["sl"]) if active_pos["type"] == "BUY" else (row["high"] >= active_pos["sl"])

            if hit_tp and hit_sl:
                # Conservative bias assignment: If both hit, assume worst-case (Stop Loss / Secured Profit hit)
                trade_rr = 0.5 if active_pos["is_secured"] else -1.0
                results.append(trade_rr)
                daily_pnl += (trade_rr * (INITIAL_BALANCE * RISK_PERCENT))
                active_pos = None
            elif hit_tp:
                results.append(2.0)
                daily_pnl += (2.0 * (INITIAL_BALANCE * RISK_PERCENT))
                active_pos = None
            elif hit_sl:
                trade_rr = 0.5 if active_pos["is_secured"] else -1.0
                results.append(trade_rr)
                daily_pnl += (trade_rr * (INITIAL_BALANCE * RISK_PERCENT))
                active_pos = None

    # =========================================================================
    # 📊 QUANTITATIVE METRICS PERFORMANCE REPORT
    # =========================================================================
    if results:
        net_rr = sum(results)
        print("\n" + "="*40)
        print(f"🏆 PERFORMANCE REPORT: V2.6 ULTIMATE BACKTEST")
        print(f"📊 Total Executed Trades     : {len(results)}")
        print(f"💰 Net Risk-Reward (Net RR)  : {net_rr:.2f}")
        print(f"✅ Full Take-Profit Hits (2.0): {results.count(2.0)}")
        print(f"🛡️ Secured Capital Hits (0.5) : {results.count(0.5)}")
        print(f"❌ Initial Stop-Loss Hits (-1): {results.count(-1.0)}")
        print(f"📈 Projected Account Growth  : {((net_rr * RISK_PERCENT) * 100):.2f}%")
        print("="*40 + "\n")
    else:
        print("⚠️ Simulation concluded with zero executed trades.")
    
    mt5.shutdown()

if __name__ == "__main__":
    run_ultimate_backtest()