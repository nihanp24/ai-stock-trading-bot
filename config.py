# ============================================
# CONFIG.PY — All Bot Settings in One Place
#
# What is this file?
# Think of it as the "Settings" app on your phone.
# Every rule, every number, every stock is listed here.
# When you want to change something, you change it HERE
# and the entire bot automatically uses the new values.
#
# WHY a separate config file?
# Instead of hunting through 10 different files to 
# change a number, you change it in ONE place.
# Like having all your passwords in one notebook
# instead of scattered on random sticky notes.
# ============================================


# ============================================
# CAPITAL SETTINGS
# ============================================
TOTAL_CAPITAL = 5000           # Your total trading money in ₹
MAX_CAPITAL_PER_TRADE = 0.50   # 50% of capital per trade
# With ₹5,000: max ₹2,500 per trade


# ============================================
# RISK MANAGEMENT — NEVER CHANGE THESE CASUALLY
# ============================================
STOP_LOSS_PCT = 0.5            # Exit if price drops 0.5%
TARGET_PCT = 1.0               # Exit if price rises 1.0%
TRAILING_STOP_PCT = 0.6        # Trailing stop activates at +0.6%
MIN_RISK_REWARD = 2.0          # Minimum risk:reward ratio (1:2)
MAX_DAILY_LOSS_PCT = 2.0       # Stop ALL trading if daily loss hits 2%
# With ₹5,000: max daily loss = ₹100


# ============================================
# TRADE LIMITS
# ============================================
MAX_TRADES_PER_DAY = 5         # Hard cap: 5 trades max per day
STOP_ON_FIRST_LOSS = True      # Also stop after first losing trade
# Bot stops when EITHER condition is met:
#   → First loss (learn from it, come back tomorrow)
#   → 5 trades done (even if all winning)
#   → Daily loss limit hit (emergency stop)


# ============================================
# SIGNAL SETTINGS — What our indicators need
# ============================================
EMA_FAST = 9                   # Fast EMA period
EMA_SLOW = 21                  # Slow EMA period
RSI_PERIOD = 14                # RSI calculation period
RSI_MIN = 45                   # Minimum RSI for buy signal
RSI_MAX = 60                   # Maximum RSI for buy signal
RSI_OVERBOUGHT = 70            # Skip if RSI above this
RSI_OVERSOLD = 30              # Skip if RSI below this
VOLUME_THRESHOLD = 1.5         # Volume must be 1.5x 20-day average
MAX_PRICE_MOVE_PCT = 2.0       # Skip if stock moved >2% from open


# ============================================
# TRADING HOURS (IST — Indian Standard Time)
# ============================================
MARKET_OPEN_HOUR = 9
MARKET_OPEN_MIN = 15
TRADE_START_HOUR = 9           # Don't trade before 9:30
TRADE_START_MIN = 30
TRADE_END_HOUR = 14            # Don't start new trades after 2:45 PM
TRADE_END_MIN = 45
FORCE_CLOSE_HOUR = 15          # Force close ALL positions at 3:15 PM
FORCE_CLOSE_MIN = 15
MARKET_CLOSE_HOUR = 15
MARKET_CLOSE_MIN = 30


# ============================================
# WATCHLIST — Our 17 stocks to scan
# ============================================
WATCHLIST = [
    # AFFORDABLE (under ₹500) — can buy many shares
    "PNB.NS",          # Punjab National Bank ~₹100
    "NHPC.NS",         # NHPC Limited ~₹80
    "TATASTEEL.NS",    # Tata Steel ~₹140
    "SAIL.NS",         # Steel Authority ~₹115
    "ITC.NS",          # ITC Limited ~₹420
    "BPCL.NS",         # Bharat Petroleum ~₹290
    "ONGC.NS",         # Oil & Natural Gas ~₹240

    # MEDIUM (₹500-₹2,500) — can buy 1-5 shares
    "SBIN.NS",         # State Bank of India ~₹780
    "TATAMOTORS.NS",   # Tata Motors ~₹680
    "WIPRO.NS",        # Wipro ~₹520
    "AXISBANK.NS",     # Axis Bank ~₹1,100
    "LT.NS",           # Larsen & Toubro ~₹1,800
    "HINDALCO.NS",     # Hindalco ~₹620
    "ICICIBANK.NS",    # ICICI Bank ~₹1,280
    "INFY.NS",         # Infosys ~₹1,580
    "RELIANCE.NS",     # Reliance Industries ~₹1,400
    "HDFCBANK.NS",     # HDFC Bank ~₹1,650
]

# Quick reference:
WATCHLIST_COUNT = len(WATCHLIST)  # Should be 17


# ============================================
# YAHOO FINANCE SETTINGS
# ============================================
YF_DELAY_SECONDS = 2           # Wait 2 seconds between requests
# Prevents Yahoo from blocking us (Error 429)


# ============================================
# FILE PATHS — Where we save data
# ============================================
TRADE_LOG_FILE = "trade_log.csv"
DAILY_SUMMARY_FILE = "daily_summary.csv"
SIGNAL_LOG_FILE = "signal_log.csv"


# ============================================
# DISPLAY SETTINGS
# ============================================
CURRENCY = "₹"
DISPLAY_WIDTH = 60


# ============================================
# AI SETTINGS
# ============================================
# Choose your AI provider:
#   "nvidia"  = Free, fast, runs on NVIDIA's supercomputers
#   "claude"  = Paid ($5), smartest, for real trading
#   "ollama"  = Free, slow, runs on your laptop
#   "none"    = No AI, bot decides alone
AI_PROVIDER = "nvidia"

# NVIDIA settings (FREE — our default)
NVIDIA_MODEL = "meta/llama-3.1-70b-instruct"
# 70 billion parameter model — very smart and FREE!

# Ollama settings (backup — runs locally)
OLLAMA_MODEL = "llama3.2"

# Claude settings (for real trading later)
CLAUDE_MODEL = "claude-haiku-4-5-20241022"


# ============================================
# PRINT ALL SETTINGS (when this file is run directly)
# ============================================
if __name__ == "__main__":
    print("=" * DISPLAY_WIDTH)
    print("  ⚙️ BOT CONFIGURATION — All Settings")
    print("=" * DISPLAY_WIDTH)

    print(f"\n  💰 CAPITAL")
    print(f"  {'─' * 45}")
    print(f"  Total Capital:       {CURRENCY}{TOTAL_CAPITAL:,}")
    max_per_trade = TOTAL_CAPITAL * MAX_CAPITAL_PER_TRADE
    print(f"  Max per Trade:       {CURRENCY}{max_per_trade:,.0f} "
          f"({int(MAX_CAPITAL_PER_TRADE * 100)}%)")
    max_daily_loss = TOTAL_CAPITAL * (MAX_DAILY_LOSS_PCT / 100)
    print(f"  Max Daily Loss:      {CURRENCY}{max_daily_loss:,.0f} "
          f"({MAX_DAILY_LOSS_PCT}%)")

    print(f"\n  🛡️ RISK RULES")
    print(f"  {'─' * 45}")
    print(f"  Stop-Loss:           {STOP_LOSS_PCT}%")
    print(f"  Target:              {TARGET_PCT}%")
    print(f"  Trailing Stop:       +{TRAILING_STOP_PCT}% to activate")
    print(f"  Min Risk:Reward:     1:{MIN_RISK_REWARD}")
    print(f"  Max Trades/Day:      {MAX_TRADES_PER_DAY}")
    print(f"  Stop on First Loss:  {'YES' if STOP_ON_FIRST_LOSS else 'NO'}")

    print(f"\n  📈 SIGNAL SETTINGS")
    print(f"  {'─' * 45}")
    print(f"  EMA Fast/Slow:       {EMA_FAST}/{EMA_SLOW}")
    print(f"  RSI Period:          {RSI_PERIOD}")
    print(f"  RSI Buy Zone:        {RSI_MIN}-{RSI_MAX}")
    print(f"  RSI Overbought:      >{RSI_OVERBOUGHT}")
    print(f"  RSI Oversold:        <{RSI_OVERSOLD}")
    print(f"  Volume Threshold:    {VOLUME_THRESHOLD}x")
    print(f"  Max Price Move:      {MAX_PRICE_MOVE_PCT}%")

    print(f"\n  ⏰ TRADING HOURS")
    print(f"  {'─' * 45}")
    print(f"  Trade Window:        {TRADE_START_HOUR}:{TRADE_START_MIN:02d} - "
          f"{TRADE_END_HOUR}:{TRADE_END_MIN:02d}")
    print(f"  Force Close:         {FORCE_CLOSE_HOUR}:{FORCE_CLOSE_MIN:02d}")

    print(f"\n  🤖 AI SETTINGS")
    print(f"  {'─' * 45}")
    print(f"  Provider:            {AI_PROVIDER.upper()}")
    if AI_PROVIDER.lower() == "nvidia":
        print(f"  Model:               {NVIDIA_MODEL}")
        print(f"  Cost:                FREE (1000 credits)")
    elif AI_PROVIDER.lower() == "claude":
        print(f"  Model:               {CLAUDE_MODEL}")
        print(f"  Cost:                ~₹0.012 per call")
    elif AI_PROVIDER.lower() == "ollama":
        print(f"  Model:               {OLLAMA_MODEL}")
        print(f"  Cost:                FREE (local)")
    else:
        print(f"  Status:              Disabled")

    print(f"\n  📋 WATCHLIST ({WATCHLIST_COUNT} stocks)")
    print(f"  {'─' * 45}")
    for i, stock in enumerate(WATCHLIST, 1):
        name = stock.replace('.NS', '')
        print(f"  {i:>3}. {name}")

    print(f"\n{'=' * DISPLAY_WIDTH}")
    print(f"  ✅ Configuration loaded successfully!")
    print(f"  To change settings, edit config.py")
    print(f"{'=' * DISPLAY_WIDTH}")