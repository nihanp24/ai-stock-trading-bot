# ============================================
# RISK CALCULATOR V2 — Now uses config.py
#
# What changed from V1:
# - Reads all settings from config.py
# - 50% capital per trade (was 10%)
# - 5 trades max per day (was 3)
# - Stops on first loss (new feature)
# - Works with ₹5,000 capital
# ============================================

from datetime import datetime
from config import (
    TOTAL_CAPITAL, MAX_CAPITAL_PER_TRADE,
    STOP_LOSS_PCT, TARGET_PCT, TRAILING_STOP_PCT,
    MIN_RISK_REWARD, MAX_TRADES_PER_DAY,
    MAX_DAILY_LOSS_PCT, STOP_ON_FIRST_LOSS,
    CURRENCY, DISPLAY_WIDTH
)
# 'from config import ...' means:
# "Go to config.py and grab these specific values"
# Now we can use TOTAL_CAPITAL, STOP_LOSS_PCT, etc.
# directly in this file — and they'll always match
# whatever is set in config.py


class RiskCalculator:
    """
    The Safety System — calculates trade sizes and enforces rules.
    Updated to use settings from config.py.
    """

    def __init__(self, total_capital=None):
        """
        Initialize the calculator.
        If no capital given, uses the value from config.py.
        """
        # Use provided capital or fall back to config
        self.total_capital = total_capital or TOTAL_CAPITAL
        self.trades_today = 0
        self.daily_pnl = 0.0
        self.open_positions = []
        self.trade_history = []
        self.hit_first_loss = False  # NEW: tracks if we've lost today

        # Calculate limits from config
        self.max_per_trade = self.total_capital * MAX_CAPITAL_PER_TRADE
        self.max_daily_loss = self.total_capital * (MAX_DAILY_LOSS_PCT / 100)

    def is_trading_allowed(self):
        """
        Check ALL daily limits before allowing a new trade.
        Returns (True/False, reason).
        
        This is the BOUNCER at the door — checks your ID 
        before letting you into the trading club.
        """
        # Check 1: Max trades reached?
        if self.trades_today >= MAX_TRADES_PER_DAY:
            return False, (f"Max trades reached: {self.trades_today}"
                          f"/{MAX_TRADES_PER_DAY}")

        # Check 2: First loss rule
        if STOP_ON_FIRST_LOSS and self.hit_first_loss:
            return False, ("First loss hit — learning mode activated. "
                          "Come back tomorrow.")

        # Check 3: Daily loss limit
        if self.daily_pnl <= -self.max_daily_loss:
            return False, (f"Daily loss limit hit: "
                          f"{CURRENCY}{abs(self.daily_pnl):.2f} lost "
                          f"(max: {CURRENCY}{self.max_daily_loss:.2f})")

        return True, "Trading is allowed"

    def calculate_trade(self, entry_price, stock_symbol="UNKNOWN"):
        """
        Calculate everything needed for a safe trade.
        """
        print(f"\n{'─' * DISPLAY_WIDTH}")
        print(f"  🧮 RISK CALCULATOR — {stock_symbol}")
        print(f"{'─' * DISPLAY_WIDTH}")

        # First check if trading is even allowed
        allowed, allow_reason = self.is_trading_allowed()
        if not allowed:
            print(f"  🚫 BLOCKED: {allow_reason}")
            return {
                'symbol': stock_symbol,
                'approved': False,
                'rejection_reasons': [allow_reason],
                'entry_price': entry_price,
                'shares': 0,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }

        # ---- Calculate price levels ----
        stop_loss = round(entry_price * (1 - STOP_LOSS_PCT / 100), 2)
        target = round(entry_price * (1 + TARGET_PCT / 100), 2)
        trailing_activation = round(
            entry_price * (1 + TRAILING_STOP_PCT / 100), 2
        )

        # ---- Risk & Reward ----
        risk_per_share = round(entry_price - stop_loss, 2)
        reward_per_share = round(target - entry_price, 2)

        if risk_per_share > 0:
            risk_reward_ratio = round(reward_per_share / risk_per_share, 2)
        else:
            risk_reward_ratio = 0

        # ---- Position sizing ----
        if entry_price > 0:
            shares = int(self.max_per_trade / entry_price)
        else:
            shares = 0

        total_cost = round(shares * entry_price, 2)
        total_risk = round(shares * risk_per_share, 2)
        total_reward = round(shares * reward_per_share, 2)

        # ---- Safety checks ----
        approved = True
        rejection_reasons = []

        if shares < 1:
            approved = False
            rejection_reasons.append(
                f"Can't afford 1 share: {CURRENCY}{entry_price:.2f} > "
                f"max {CURRENCY}{self.max_per_trade:.2f}"
            )

        if risk_reward_ratio < MIN_RISK_REWARD:
            approved = False
            rejection_reasons.append(
                f"Risk:Reward {risk_reward_ratio:.2f} < "
                f"minimum {MIN_RISK_REWARD:.2f}"
            )

        # ---- Build result ----
        trade_plan = {
            'symbol': stock_symbol,
            'approved': approved,
            'rejection_reasons': rejection_reasons,
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'target': target,
            'trailing_activation': trailing_activation,
            'risk_per_share': risk_per_share,
            'reward_per_share': reward_per_share,
            'risk_reward_ratio': risk_reward_ratio,
            'shares': shares,
            'total_cost': total_cost,
            'total_risk': total_risk,
            'total_reward': total_reward,
            'capital': self.total_capital,
            'max_per_trade': self.max_per_trade,
            'trades_today': self.trades_today,
            'daily_pnl': round(self.daily_pnl, 2),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        # Display
        self._display_trade_plan(trade_plan)

        return trade_plan

    def _display_trade_plan(self, plan):
        """Pretty print the trade plan."""

        status = "✅ APPROVED" if plan['approved'] else "❌ REJECTED"

        print(f"\n  📋 TRADE PLAN — {plan['symbol']}")
        print(f"  {'─' * 48}")
        print(f"  Status:           {status}")
        print(f"  Entry Price:      {CURRENCY}{plan['entry_price']:,.2f}")
        print(f"  Stop-Loss:        {CURRENCY}{plan['stop_loss']:,.2f}  "
              f"(-{STOP_LOSS_PCT}%)")
        print(f"  Target:           {CURRENCY}{plan['target']:,.2f}  "
              f"(+{TARGET_PCT}%)")
        print(f"  Trailing Stop:    Activates at "
              f"{CURRENCY}{plan['trailing_activation']:,.2f}  "
              f"(+{TRAILING_STOP_PCT}%)")

        print(f"\n  💰 POSITION SIZING")
        print(f"  {'─' * 48}")
        print(f"  Capital:          {CURRENCY}{plan['capital']:,.2f}")
        print(f"  Max per Trade:    {CURRENCY}{plan['max_per_trade']:,.2f}  "
              f"({int(MAX_CAPITAL_PER_TRADE * 100)}%)")
        print(f"  Shares to Buy:    {plan['shares']}")
        print(f"  Total Cost:       {CURRENCY}{plan['total_cost']:,.2f}")

        print(f"\n  ⚖️  RISK vs REWARD")
        print(f"  {'─' * 48}")
        print(f"  Risk/Share:       {CURRENCY}{plan['risk_per_share']:.2f}")
        print(f"  Reward/Share:     {CURRENCY}{plan['reward_per_share']:.2f}")
        print(f"  Ratio:            1:{plan['risk_reward_ratio']:.1f}")
        print(f"  Total Risk:       {CURRENCY}{plan['total_risk']:.2f}")
        print(f"  Total Reward:     {CURRENCY}{plan['total_reward']:.2f}")

        print(f"\n  📊 DAILY STATUS")
        print(f"  {'─' * 48}")
        print(f"  Trades Today:     {plan['trades_today']}/{MAX_TRADES_PER_DAY}")
        print(f"  Daily P&L:        {CURRENCY}{plan['daily_pnl']:+,.2f}")
        print(f"  Max Daily Loss:   {CURRENCY}"
              f"{self.total_capital * MAX_DAILY_LOSS_PCT / 100:.2f}")

        if plan['total_cost'] > 0:
            risk_pct = (plan['total_risk'] / plan['capital']) * 100
            print(f"  Trade Risk:       {risk_pct:.2f}% of capital")

        if not plan['approved']:
            print(f"\n  🚫 REJECTION REASONS:")
            for i, reason in enumerate(plan['rejection_reasons'], 1):
                print(f"     {i}. {reason}")

        print()

    def record_trade(self, symbol, entry_price, exit_price, shares):
        """
        Record a completed trade.
        Updates daily P&L and checks if we should stop.
        """
        profit_loss = round((exit_price - entry_price) * shares, 2)

        self.trades_today += 1
        self.daily_pnl += profit_loss

        # Check if this was a loss
        if profit_loss < 0:
            self.hit_first_loss = True
            # 'hit_first_loss' is now True — the bouncer will 
            # block all future trades today

        trade_record = {
            'trade_number': self.trades_today,
            'symbol': symbol,
            'entry': entry_price,
            'exit': exit_price,
            'shares': shares,
            'pnl': profit_loss,
            'running_pnl': round(self.daily_pnl, 2),
            'result': '🟢 WIN' if profit_loss >= 0 else '🔴 LOSS',
            'timestamp': datetime.now().strftime('%H:%M:%S')
        }

        self.trade_history.append(trade_record)

        # Print trade result
        result_emoji = "📈" if profit_loss >= 0 else "📉"
        print(f"  {result_emoji} Trade {self.trades_today}: {symbol} → "
              f"{CURRENCY}{profit_loss:+,.2f}  "
              f"(Running P&L: {CURRENCY}{self.daily_pnl:+,.2f})")

        # Alert on first loss
        if profit_loss < 0 and STOP_ON_FIRST_LOSS:
            print(f"\n  🛑 FIRST LOSS DETECTED!")
            print(f"  📖 Learning moment: Why did {symbol} go against us?")
            print(f"  🧘 Take a break. Review the trade. Come back tomorrow.")
            print(f"  🚫 No more trades today.\n")

        # Alert on daily loss limit
        if self.daily_pnl <= -self.max_daily_loss:
            print(f"\n  🚨🚨🚨 DAILY LOSS LIMIT HIT! 🚨🚨🚨")
            print(f"  Lost {CURRENCY}{abs(self.daily_pnl):.2f} today "
                  f"(limit: {CURRENCY}{self.max_daily_loss:.2f})")
            print(f"  ALL TRADING STOPPED. Go outside. Breathe.\n")

        return trade_record

    def get_daily_summary(self):
        """End of day report card."""

        print(f"\n{'=' * DISPLAY_WIDTH}")
        print(f"  📊 DAILY TRADING SUMMARY")
        print(f"  {datetime.now().strftime('%Y-%m-%d')}")
        print(f"{'=' * DISPLAY_WIDTH}")

        ending_capital = self.total_capital + self.daily_pnl

        print(f"\n  Starting Capital:  {CURRENCY}{self.total_capital:,.2f}")
        print(f"  Trades Made:       {self.trades_today}/{MAX_TRADES_PER_DAY}")
        print(f"  Daily P&L:         {CURRENCY}{self.daily_pnl:+,.2f}")

        if self.total_capital > 0:
            pnl_pct = (self.daily_pnl / self.total_capital) * 100
            print(f"  Daily P&L %:       {pnl_pct:+.3f}%")

        print(f"  Ending Capital:    {CURRENCY}{ending_capital:,.2f}")

        if self.hit_first_loss:
            print(f"  Stopped Because:   🛑 First loss rule")
        elif self.trades_today >= MAX_TRADES_PER_DAY:
            print(f"  Stopped Because:   🔢 Max trades reached")

        if len(self.trade_history) > 0:
            print(f"\n  {'─' * 52}")
            print(f"  {'#':<4}{'Stock':<12}{'Entry':>8}{'Exit':>8}"
                  f"{'P&L':>10}{'Result':>10}")
            print(f"  {'─' * 52}")

            for t in self.trade_history:
                print(
                    f"  {t['trade_number']:<4}"
                    f"{t['symbol']:<12}"
                    f"{CURRENCY}{t['entry']:>6,.2f}"
                    f"  {CURRENCY}{t['exit']:>6,.2f}"
                    f"  {CURRENCY}{t['pnl']:>+7,.2f}"
                    f"  {t['result']}"
                )

            wins = [t for t in self.trade_history if t['pnl'] > 0]
            losses = [t for t in self.trade_history if t['pnl'] <= 0]
            win_rate = (len(wins) / len(self.trade_history)) * 100

            print(f"\n  Wins: {len(wins)}  |  Losses: {len(losses)}  "
                  f"|  Win Rate: {win_rate:.0f}%")

            if len(wins) > 0:
                avg_win = sum(t['pnl'] for t in wins) / len(wins)
                print(f"  Avg Win:  {CURRENCY}{avg_win:+,.2f}")
            if len(losses) > 0:
                avg_loss = sum(t['pnl'] for t in losses) / len(losses)
                print(f"  Avg Loss: {CURRENCY}{avg_loss:+,.2f}")
        else:
            print(f"\n  No trades made today.")

        print(f"\n{'=' * DISPLAY_WIDTH}")

        return {
            'trades': self.trades_today,
            'pnl': self.daily_pnl,
            'ending_capital': ending_capital
        }

    def reset_daily(self):
        """
        Reset everything for a new trading day.
        Called at the start of each day.
        Like erasing the whiteboard for a fresh start.
        """
        self.trades_today = 0
        self.daily_pnl = 0.0
        self.open_positions = []
        self.trade_history = []
        self.hit_first_loss = False
        print(f"  🔄 Daily reset complete. Fresh start!")


# ========================================================
# TEST: Simulate a full trading day
# ========================================================

if __name__ == "__main__":

    print("=" * DISPLAY_WIDTH)
    print("  🛡️ RISK CALCULATOR V2 — Full Day Simulation")
    print(f"  💰 Capital: {CURRENCY}{TOTAL_CAPITAL:,}")
    print(f"  📊 Max per Trade: {CURRENCY}"
          f"{TOTAL_CAPITAL * MAX_CAPITAL_PER_TRADE:,.0f} "
          f"({int(MAX_CAPITAL_PER_TRADE * 100)}%)")
    print("=" * DISPLAY_WIDTH)

    calc = RiskCalculator()

    # ---- Test affordable stocks ----
    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  📌 TEST 1: PNB at ₹100 (affordable)")
    print(f"{'━' * DISPLAY_WIDTH}")
    plan1 = calc.calculate_trade(100.00, "PNB")

    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  📌 TEST 2: Tata Steel at ₹140 (affordable)")
    print(f"{'━' * DISPLAY_WIDTH}")
    plan2 = calc.calculate_trade(140.00, "TATASTEEL")

    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  📌 TEST 3: HDFC Bank at ₹1,650 (expensive)")
    print(f"{'━' * DISPLAY_WIDTH}")
    plan3 = calc.calculate_trade(1650.00, "HDFCBANK")

    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  📌 TEST 4: TCS at ₹3,500 (too expensive?)")
    print(f"{'━' * DISPLAY_WIDTH}")
    plan4 = calc.calculate_trade(3500.00, "TCS")

    # ---- Simulate trades ----
    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  🎮 SIMULATING TRADES")
    print(f"{'━' * DISPLAY_WIDTH}")

    # Trade 1: WIN
    print(f"\n  Trade 1: Buy PNB at ₹100, sell at ₹101 (target hit)")
    calc.record_trade("PNB", 100, 101, 25)

    # Trade 2: WIN
    print(f"\n  Trade 2: Buy TATASTEEL at ₹140, sell at ₹141.40 (target)")
    calc.record_trade("TATASTEEL", 140, 141.40, 17)

    # Trade 3: LOSS — this should trigger STOP
    print(f"\n  Trade 3: Buy SBIN at ₹780, sell at ₹776.10 (stop-loss)")
    calc.record_trade("SBIN", 780, 776.10, 3)

    # Trade 4: Try to trade after first loss — should be BLOCKED
    print(f"\n{'━' * DISPLAY_WIDTH}")
    print(f"  📌 TEST 5: Trying to trade after first loss...")
    print(f"{'━' * DISPLAY_WIDTH}")
    plan5 = calc.calculate_trade(100.00, "PNB")

    # Show daily summary
    calc.get_daily_summary()