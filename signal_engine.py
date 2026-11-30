# ============================================
# SIGNAL ENGINE — The Bot's Brain 🧠
#
# This file contains ALL the functions our bot 
# uses to decide: BUY, SELL, or SKIP.
#
# We build it piece by piece:
# 1. EMA (trend direction)
# 2. RSI (overbought/oversold check)
# 3. VWAP (fair price check)
# 4. Volume (enough activity check)
# 5. generate_signal() (combines everything)
# ============================================

import os
os.environ["YF_USE_CURL"] = "0"

import yfinance as yf
import pandas as pd
import numpy as np
import time
from datetime import datetime

# 'pandas' (pd) = tool for working with data tables
# 'numpy' (np) = tool for math calculations


# ========================================================
# MODULE 1: EMA (Exponential Moving Average)
# ========================================================
# 
# WHAT IS EMA?
# EMA = a "smart average" of recent prices.
# Unlike a simple average where all prices matter equally,
# EMA gives MORE importance to RECENT prices.
#
# WHY TWO EMAs?
# EMA-9 (fast) reacts quickly — like checking weather hourly
# EMA-21 (slow) reacts slowly — like checking weather weekly
#
# When fast EMA crosses ABOVE slow EMA:
#   → Recent prices are climbing → BUY signal
#
# When fast EMA is BELOW slow EMA:
#   → Recent prices are dropping → SKIP
# ========================================================

def calculate_ema(prices, period):
    """
    Calculate EMA for a given list of prices and period.
    
    'prices' = a column of closing prices from our data
    'period' = how many candles to look back (9 or 21)
    
    Returns: a list of EMA values (one for each price)
    """
    # pandas has a built-in EMA calculator — .ewm().mean()
    # ewm = "Exponential Weighted Moving average"
    # span = the period (9 or 21)
    # adjust=False = use the standard EMA formula
    
    ema = prices.ewm(span=period, adjust=False).mean()
    return ema
    
    # That's it! One line does all the complex math.
    # pandas is powerful — it calculates EMA for every 
    # single row automatically.


def check_ema_crossover(prices):
    """
    Check if EMA-9 has crossed ABOVE EMA-21.
    
    Returns: (True/False, ema9_value, ema21_value)
    
    True = BUY signal (fast crossed above slow)
    False = No signal
    """
    ema_9 = calculate_ema(prices, 9)
    ema_21 = calculate_ema(prices, 21)
    
    # Get the CURRENT (latest) values
    current_ema9 = float(ema_9.iloc[-1])
    current_ema21 = float(ema_21.iloc[-1])
    
    # Get the PREVIOUS candle's values
    # We need this to check if a CROSSOVER just happened
    prev_ema9 = float(ema_9.iloc[-2])
    prev_ema21 = float(ema_21.iloc[-2])
    
    # A crossover means:
    # PREVIOUSLY: EMA-9 was BELOW EMA-21 (prev_ema9 < prev_ema21)
    # NOW:        EMA-9 is ABOVE EMA-21 (current_ema9 > current_ema21)
    # 
    # Like a car overtaking — it was behind, now it's ahead
    
    crossover = (prev_ema9 <= prev_ema21) and (current_ema9 > current_ema21)
    
    # Also check if EMA-9 is simply above EMA-21 (bullish trend)
    # Even without a fresh crossover, being above means trend is UP
    bullish = current_ema9 > current_ema21
    
    # 'bullish' means "prices are expected to go UP"
    # (comes from a bull that thrusts its horns UPWARD)
    # 'bearish' means "prices are expected to go DOWN"
    # (comes from a bear that swipes its paws DOWNWARD)
    
    return {
        'crossover': crossover,    # Did a crossover JUST happen?
        'bullish': bullish,        # Is EMA-9 above EMA-21 right now?
        'ema_9': round(current_ema9, 2),
        'ema_21': round(current_ema21, 2)
    }
    # round(number, 2) = round to 2 decimal places
    # round(1234.5678, 2) = 1234.57


# ========================================================
# MODULE 2: RSI (Relative Strength Index)
# ========================================================
#
# WHAT IS RSI?
# RSI is a number from 0 to 100 that answers:
# "Has this stock been going up too much or down too much?"
#
# RSI > 70 → OVERBOUGHT (too many people bought → may crash)
# RSI < 30 → OVERSOLD (too many people sold → too risky)
# RSI 45-60 → SWEET SPOT (healthy buying → good for us!)
#
# HOW IS IT CALCULATED?
# 1. Look at last 14 candles
# 2. Separate the gains (price went up) from losses (price went down)
# 3. Average gain ÷ Average loss = "Relative Strength"
# 4. Convert to 0-100 scale
#
# Cricket analogy:
# RSI 30 = Batsman exhausted after long bowling attack
# RSI 50 = Batsman fresh and playing normal
# RSI 70 = Batsman on fire but tiring out, might get out soon
# ========================================================

def calculate_rsi(prices, period=14):
    """
    Calculate RSI (Relative Strength Index).
    
    'prices' = closing prices
    'period' = look back period (default 14 candles)
    
    Returns: the current RSI value (a number from 0 to 100)
    """
    # Step 1: Calculate price changes between consecutive candles
    # .diff() calculates the difference between each row and the previous row
    # Example: prices = [100, 102, 101, 104]
    # diff    =         [NaN,  +2,  -1,  +3]
    # NaN means "Not a Number" (first row has no previous row)
    
    delta = prices.diff()
    
    # Step 2: Separate gains and losses
    # .clip(lower=0) = keep positive values, replace negative with 0
    # Example: [NaN, +2, -1, +3] → gains = [NaN, 2, 0, 3]
    
    gains = delta.clip(lower=0)
    
    # For losses, we flip the sign and clip
    # (-delta) makes losses positive: [NaN, -2, +1, -3] 
    # .clip(lower=0) → [NaN, 0, 1, 0]
    
    losses = (-delta).clip(lower=0)
    
    # Step 3: Calculate average gain and average loss
    # We use EMA (exponential moving average) for smoothing
    # This gives more weight to recent gains/losses
    
    avg_gain = gains.ewm(
        com=period - 1,  # 'com' is another way to set the EMA period
        min_periods=period  # Need at least 'period' values to start
    ).mean()
    
    avg_loss = losses.ewm(
        com=period - 1,
        min_periods=period
    ).mean()
    
    # Step 4: Calculate RS (Relative Strength)
    # RS = Average Gain ÷ Average Loss
    # If avg_loss is 0, we'd divide by zero — pandas handles this
    # by returning infinity, which we'll handle below
    
    rs = avg_gain / avg_loss
    
    # Step 5: Convert RS to RSI (0-100 scale)
    # Formula: RSI = 100 - (100 ÷ (1 + RS))
    # When RS is high (many gains) → RSI approaches 100
    # When RS is low (many losses) → RSI approaches 0
    
    rsi = 100 - (100 / (1 + rs))
    
    # Return the latest RSI value
    current_rsi = float(rsi.iloc[-1])
    
    return round(current_rsi, 2)


def check_rsi(prices):
    """
    Check if RSI is in our acceptable range.
    
    Returns a dictionary with RSI value and whether it's okay to trade.
    """
    rsi_value = calculate_rsi(prices)
    
    # Our rules:
    # RSI > 70 → OVERBOUGHT → SKIP
    # RSI < 30 → OVERSOLD → SKIP  
    # RSI 45-60 → PERFECT → BUY zone
    # RSI 30-45 or 60-70 → CAUTION → Not ideal but not forbidden
    
    if rsi_value > 70:
        status = "OVERBOUGHT"
        ok_to_trade = False
        reason = f"RSI={rsi_value} is above 70 — stock is overbought, may crash"
    elif rsi_value < 30:
        status = "OVERSOLD"
        ok_to_trade = False
        reason = f"RSI={rsi_value} is below 30 — stock is oversold, too risky"
    elif 45 <= rsi_value <= 60:
        status = "PERFECT"
        ok_to_trade = True
        reason = f"RSI={rsi_value} is in sweet spot (45-60) — healthy momentum"
    else:
        status = "NEUTRAL"
        ok_to_trade = False
        reason = f"RSI={rsi_value} is outside our 45-60 sweet spot"
    
    return {
        'rsi': rsi_value,
        'status': status,
        'ok_to_trade': ok_to_trade,
        'reason': reason
    }


# ========================================================
# MODULE 3: VWAP (Volume Weighted Average Price)
# ========================================================
#
# WHAT IS VWAP?
# VWAP = the "TRUE fair price" of a stock today.
# It considers both price AND how many shares were traded.
#
# If current price > VWAP → Buyers are strong → Good for buying
# If current price < VWAP → Sellers are strong → Skip
#
# Analogy:
# VWAP is like the average price MOST people paid today.
# If the current price is ABOVE that average, it means
# buyers are willing to pay MORE than most people did.
# That's a sign of strength.
# ========================================================

def calculate_vwap(high, low, close, volume):
    """
    Calculate VWAP for intraday data.
    
    VWAP = Sum(Typical Price × Volume) ÷ Sum(Volume)
    Typical Price = (High + Low + Close) ÷ 3
    
    'high'   = column of high prices for each candle
    'low'    = column of low prices for each candle
    'close'  = column of closing prices for each candle
    'volume' = column of volumes for each candle
    """
    # Step 1: Calculate "Typical Price" for each candle
    # Typical Price = average of High, Low, and Close
    # This represents a "fair" price for that candle
    
    typical_price = (high + low + close) / 3
    
    # Step 2: Multiply each typical price by its volume
    # This gives MORE weight to prices where LOTS of shares traded
    # If 1 million shares traded at ₹100 and only 1,000 at ₹110,
    # the weighted average will be much closer to ₹100
    
    tp_times_volume = typical_price * volume
    
    # Step 3: Running total (cumulative sum)
    # .cumsum() adds up all values from the start to current point
    # Example: [10, 20, 30].cumsum() = [10, 30, 60]
    
    cumulative_tp_vol = tp_times_volume.cumsum()
    cumulative_volume = volume.cumsum()
    
    # Step 4: VWAP = cumulative(TP × Vol) ÷ cumulative(Vol)
    vwap = cumulative_tp_vol / cumulative_volume
    
    # Return the latest VWAP value
    return float(vwap.iloc[-1])


def check_vwap(high, low, close, volume):
    """
    Check if current price is above VWAP.
    
    Returns dictionary with VWAP value and whether it's okay to trade.
    """
    vwap_value = calculate_vwap(high, low, close, volume)
    current_price = float(close.iloc[-1])
    
    above_vwap = current_price > vwap_value
    
    if above_vwap:
        reason = (f"Price ₹{current_price:.2f} is ABOVE "
                  f"VWAP ₹{vwap_value:.2f} — buyers are strong")
    else:
        reason = (f"Price ₹{current_price:.2f} is BELOW "
                  f"VWAP ₹{vwap_value:.2f} — sellers are strong")
    
    return {
        'vwap': round(vwap_value, 2),
        'current_price': round(current_price, 2),
        'above_vwap': above_vwap,
        'reason': reason
    }


# ========================================================
# MODULE 4: Volume Check
# ========================================================
#
# WHAT IS VOLUME CHECK?
# We want to make sure enough people are trading this stock.
# High volume = the price move is REAL and trustworthy.
# Low volume = the price move might be a fluke.
#
# Our rule: Today's volume must be at least 1.5× the 
# 20-day average volume.
#
# Analogy:
# If a cricket match usually has 30,000 spectators,
# and today has 50,000 — something exciting is happening!
# That's a 1.67× increase. We want at least 1.5×.
# ========================================================

def check_volume(current_volume, historical_volumes, threshold=1.5):
    """
    Check if current volume is at least 1.5x the 20-day average.
    
    'current_volume' = today's volume (single number)
    'historical_volumes' = volume from last 20+ days (a column)
    'threshold' = how many times above average (default 1.5)
    """
    # Calculate average volume over last 20 days
    # .tail(20) = last 20 values
    # .mean() = calculate average
    
    avg_volume = float(historical_volumes.tail(20).mean())
    
    # Calculate the ratio
    if avg_volume == 0:
        # Avoid dividing by zero
        return {
            'ratio': 0,
            'ok_to_trade': False,
            'reason': "No historical volume data available"
        }
    
    volume_ratio = current_volume / avg_volume
    
    ok_to_trade = volume_ratio >= threshold
    
    if ok_to_trade:
        reason = (f"Volume ratio {volume_ratio:.2f}x is above "
                  f"{threshold}x threshold — strong activity")
    else:
        reason = (f"Volume ratio {volume_ratio:.2f}x is below "
                  f"{threshold}x threshold — weak activity")
    
    return {
        'current_volume': int(current_volume),
        'avg_volume': int(avg_volume),
        'ratio': round(volume_ratio, 2),
        'ok_to_trade': ok_to_trade,
        'reason': reason
    }


# ========================================================
# MODULE 5: Time Check
# ========================================================
#
# Our rules:
# • Don't trade between 9:15 - 9:30 AM (first 15 min chaos)
# • Don't trade after 2:45 PM (too close to market close)
# • Only trade between 9:30 AM and 2:45 PM
# ========================================================

def check_trading_time():
    """
    Check if current time is within our allowed trading window.
    Returns True if we're allowed to trade, False otherwise.
    """
    now = datetime.now()
    current_hour = now.hour
    current_minute = now.minute
    
    # Convert current time to minutes since midnight for easy comparison
    # Example: 9:30 AM = 9 × 60 + 30 = 570 minutes
    current_minutes = current_hour * 60 + current_minute
    
    market_start = 9 * 60 + 30   # 9:30 AM = 570 minutes
    market_end = 14 * 60 + 45    # 2:45 PM = 885 minutes
    
    if current_minutes < market_start:
        return {
            'ok_to_trade': False,
            'reason': f"Too early — market chaos zone. Wait until 9:30 AM."
        }
    elif current_minutes > market_end:
        return {
            'ok_to_trade': False,
            'reason': f"Too late — after 2:45 PM. No new trades allowed."
        }
    else:
        return {
            'ok_to_trade': True,
            'reason': f"Trading window is OPEN (9:30 AM - 2:45 PM)."
        }


# ========================================================
# MODULE 6: Price Movement Check
# ========================================================
#
# Our rule: Skip if stock has already moved more than 
# 2% from today's opening price.
# 
# Why? If a stock already jumped 3% today, we missed 
# the move. Jumping in now is like catching a train 
# that's already left the station — risky!
# ========================================================

def check_price_movement(open_price, current_price, max_move=2.0):
    """
    Check if the stock has moved more than 2% from day open.
    """
    move_pct = abs((current_price - open_price) / open_price) * 100
    
    # abs() = absolute value (makes negative numbers positive)
    # We don't care which DIRECTION it moved — just HOW MUCH
    # abs(-3.5) = 3.5 and abs(3.5) = 3.5
    
    ok_to_trade = move_pct <= max_move
    
    if ok_to_trade:
        reason = f"Stock moved {move_pct:.2f}% from open — within {max_move}% limit"
    else:
        reason = f"Stock moved {move_pct:.2f}% from open — exceeds {max_move}% limit, too late"
    
    return {
        'move_pct': round(move_pct, 2),
        'ok_to_trade': ok_to_trade,
        'reason': reason
    }


# ========================================================
# MODULE 7: THE MAIN SIGNAL GENERATOR 🧠
# ========================================================
#
# This is the BOSS function. It calls ALL the modules 
# above and combines their answers into one final decision:
# BUY, or SKIP (with a detailed reason).
#
# ALL conditions must be TRUE for a BUY signal.
# If even ONE condition fails → SKIP.
# ========================================================

def generate_signal(symbol):
    """
    The master function — analyzes a stock and returns a trading signal.
    
    'symbol' = stock symbol like "RELIANCE.NS"
    
    Returns a dictionary with:
    - signal: "BUY" or "SKIP"
    - reasons: list of why each check passed or failed
    - details: all the numbers (EMA, RSI, VWAP, etc.)
    """
    print(f"\n{'━' * 55}")
    print(f"  🧠 ANALYZING: {symbol}")
    print(f"{'━' * 55}")
    
    result = {
        'symbol': symbol,
        'signal': 'SKIP',
        'reasons': [],
        'details': {},
        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    
    # ---- CHECK 0: Trading Time ----
    time_check = check_trading_time()
    result['reasons'].append(f"⏰ Time: {time_check['reason']}")
    print(f"  ⏰ Time Check: {'✅' if time_check['ok_to_trade'] else '⛔'} "
          f"{time_check['reason']}")
    
    # Note: For testing, we'll continue even if time is wrong
    # In live trading, we would stop here if time check fails
    
    # ---- FETCH DATA ----
    try:
        print(f"  📡 Downloading data...")
        
        # Get intraday data (5-minute candles for today)
        intraday = yf.download(
            symbol, period="1d", interval="5m",
            progress=False, auto_adjust=True
        )
        
        # Get daily data (for volume comparison)
        daily = yf.download(
            symbol, period="1mo", interval="1d",
            progress=False, auto_adjust=True
        )
        
        # Fix multi-level columns
        if intraday.columns.nlevels > 1:
            intraday.columns = intraday.columns.droplevel('Ticker')
        if daily.columns.nlevels > 1:
            daily.columns = daily.columns.droplevel('Ticker')
        
        if len(intraday) < 25:
            result['reasons'].append("📊 Not enough candles (need 25+)")
            print(f"  📊 Data: ⛔ Only {len(intraday)} candles — need 25+")
            return result
        
        print(f"  📊 Data: ✅ Got {len(intraday)} intraday candles")
        
    except Exception as e:
        result['reasons'].append(f"📡 Data fetch failed: {e}")
        print(f"  📡 Data: ❌ Failed — {e}")
        return result
    
    # ---- Extract price columns ----
    close_prices = intraday['Close']
    high_prices = intraday['High']
    low_prices = intraday['Low']
    volumes = intraday['Volume']
    
    current_price = float(close_prices.iloc[-1])
    open_price = float(intraday['Open'].iloc[0])
    current_volume = float(volumes.sum())  # Total volume today
    
    result['details']['current_price'] = current_price
    result['details']['open_price'] = open_price
    
    # ---- CHECK 1: EMA Crossover ----
    ema_result = check_ema_crossover(close_prices)
    result['details']['ema'] = ema_result
    
    ema_pass = ema_result['bullish']  # EMA-9 above EMA-21
    status = '✅' if ema_pass else '⛔'
    
    if ema_result['crossover']:
        ema_msg = (f"EMA-9 (₹{ema_result['ema_9']}) JUST CROSSED above "
                   f"EMA-21 (₹{ema_result['ema_21']}) — Strong BUY signal!")
    elif ema_result['bullish']:
        ema_msg = (f"EMA-9 (₹{ema_result['ema_9']}) is above "
                   f"EMA-21 (₹{ema_result['ema_21']}) — Uptrend intact")
    else:
        ema_msg = (f"EMA-9 (₹{ema_result['ema_9']}) is BELOW "
                   f"EMA-21 (₹{ema_result['ema_21']}) — Downtrend")
    
    result['reasons'].append(f"📈 EMA: {ema_msg}")
    print(f"  📈 EMA:    {status} {ema_msg}")
    
    # ---- CHECK 2: RSI ----
    rsi_result = check_rsi(close_prices)
    result['details']['rsi'] = rsi_result
    
    rsi_pass = rsi_result['ok_to_trade']
    status = '✅' if rsi_pass else '⛔'
    
    result['reasons'].append(f"💪 RSI: {rsi_result['reason']}")
    print(f"  💪 RSI:    {status} {rsi_result['reason']}")
    
    # ---- CHECK 3: VWAP ----
    vwap_result = check_vwap(high_prices, low_prices, close_prices, volumes)
    result['details']['vwap'] = vwap_result
    
    vwap_pass = vwap_result['above_vwap']
    status = '✅' if vwap_pass else '⛔'
    
    result['reasons'].append(f"⚖️ VWAP: {vwap_result['reason']}")
    print(f"  ⚖️ VWAP:   {status} {vwap_result['reason']}")
    
    # ---- CHECK 4: Volume ----
    if len(daily) >= 5:
        vol_result = check_volume(current_volume, daily['Volume'])
        result['details']['volume'] = vol_result
        
        vol_pass = vol_result['ok_to_trade']
        status = '✅' if vol_pass else '⛔'
        
        result['reasons'].append(f"📊 Volume: {vol_result['reason']}")
        print(f"  📊 Volume: {status} {vol_result['reason']}")
    else:
        vol_pass = False
        result['reasons'].append("📊 Volume: Not enough historical data")
        print(f"  📊 Volume: ⛔ Not enough historical data")
    
    # ---- CHECK 5: Price Movement from Open ----
    move_result = check_price_movement(open_price, current_price)
    result['details']['movement'] = move_result
    
    move_pass = move_result['ok_to_trade']
    status = '✅' if move_pass else '⛔'
    
    result['reasons'].append(f"🏃 Movement: {move_result['reason']}")
    print(f"  🏃 Move:   {status} {move_result['reason']}")
    
    # ---- FINAL DECISION ----
    all_passed = ema_pass and rsi_pass and vwap_pass and vol_pass and move_pass
    
    # Count how many checks passed
    checks = [ema_pass, rsi_pass, vwap_pass, vol_pass, move_pass]
    passed_count = sum(checks)  # True counts as 1, False as 0
    total_checks = len(checks)
    
    print(f"\n  {'━' * 50}")
    if all_passed:
        result['signal'] = 'BUY'
        print(f"  🟢 SIGNAL: BUY — All {total_checks}/{total_checks} checks passed!")
    else:
        result['signal'] = 'SKIP'
        failed = total_checks - passed_count
        print(f"  🔴 SIGNAL: SKIP — {failed} check(s) failed "
              f"({passed_count}/{total_checks} passed)")
    print(f"  {'━' * 50}")
    
    return result


# ========================================================
# TEST: Run the signal engine on all 5 stocks
# ========================================================

if __name__ == "__main__":
    # __name__ == "__main__" means:
    # "Only run this part if I'm running this file directly"
    # "Don't run this if another file imports me"
    # 
    # Like saying "This section is for testing only"
    
    print("=" * 55)
    print("  🧠 SIGNAL ENGINE — Testing All 5 Stocks")
    print(f"  🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 55)
    
    watchlist = [
        "RELIANCE.NS",
        "TCS.NS",
        "INFY.NS",
        "HDFCBANK.NS",
        "SBIN.NS"
    ]
    
    # Store all results
    all_results = []
    
    for symbol in watchlist:
        result = generate_signal(symbol)
        all_results.append(result)
        
        # Wait 3 seconds between stocks (be polite to Yahoo)
        time.sleep(3)
    
    # ---- FINAL SUMMARY ----
    print(f"\n{'=' * 55}")
    print("  📋 FINAL SUMMARY")
    print(f"{'=' * 55}")
    
    buy_signals = []
    skip_signals = []
    
    for r in all_results:
        name = r['symbol'].replace('.NS', '')
        price = r['details'].get('current_price', 'N/A')
        
        if r['signal'] == 'BUY':
            buy_signals.append(name)
            if isinstance(price, float):
                print(f"  🟢 BUY:  {name:<12} at ₹{price:,.2f}")
            else:
                print(f"  🟢 BUY:  {name:<12}")
        else:
            skip_signals.append(name)
            if isinstance(price, float):
                print(f"  🔴 SKIP: {name:<12} at ₹{price:,.2f}")
            else:
                print(f"  🔴 SKIP: {name:<12}")
    
    print(f"\n  Total BUY signals:  {len(buy_signals)}")
    print(f"  Total SKIP signals: {len(skip_signals)}")
    
    if len(buy_signals) > 0:
        print(f"\n  🎯 Stocks to consider: {', '.join(buy_signals)}")
    else:
        print(f"\n  😴 No good opportunities right now. Wait and scan again.")
    
    print(f"\n{'=' * 55}")
    print("  ✅ Signal Engine test complete!")
    print(f"{'=' * 55}")