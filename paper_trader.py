# ============================================
# PAPER TRADER — Practice Mode (Fake Money)
#
# What this does:
# 1. Scans all 17 stocks in our watchlist
# 2. Runs signal engine on each stock
# 3. If BUY signal found → asks AI for confirmation
# 4. If AI says EXECUTE → "buys" with fake money
# 5. Monitors the trade → exits at target or stop-loss
# 6. Logs everything to CSV file for review
#
# No real money is used. This is a SIMULATOR.
# Run this for 30 days before using real money.
# ============================================

import os
os.environ["YF_USE_CURL"] = "0"  # Fix for Python 3.14

import csv
import time
from datetime import datetime

import yfinance as yf

from config import (
    WATCHLIST, TOTAL_CAPITAL, MAX_CAPITAL_PER_TRADE,
    STOP_LOSS_PCT, TARGET_PCT, TRAILING_STOP_PCT,
    MAX_TRADES_PER_DAY, MAX_DAILY_LOSS_PCT, STOP_ON_FIRST_LOSS,
    TRADE_START_HOUR, TRADE_START_MIN,
    TRADE_END_HOUR, TRADE_END_MIN,
    FORCE_CLOSE_HOUR, FORCE_CLOSE_MIN,
    YF_DELAY_SECONDS, TRADE_LOG_FILE,
    CURRENCY, DISPLAY_WIDTH
)

from signal_engine import generate_signal
from risk_calculator_v2 import RiskCalculator
from ai_advisor import AIAdvisor


class PaperTrader:
    """
    Paper Trading Simulator — Practice with fake money.
    
    'Simulator' means it PRETENDS to trade.
    It does everything a real trader would do,
    but writes trades to a CSV file instead of 
    sending real orders to a broker.
    
    Like a flight simulator — you practice flying
    without actually being in the air.
    """

    def __init__(self):
        """Set up the paper trader."""
        print("=" * DISPLAY_WIDTH)
        print("  🎮 PAPER TRADING BOT — Practice Mode")
        print(f"  💰 Virtual Capital: {CURRENCY}{TOTAL_CAPITAL:,}")
        print(f"  📊 Watchlist: {len(WATCHLIST)} stocks")
        print(f"  ⚠️  NO REAL MONEY — This is practice!")
        print("=" * DISPLAY_WIDTH)

        # Initialize components
        print(f"\n  🔧 Initializing components...")
        self.risk_calc = RiskCalculator()
        self.ai_advisor = AIAdvisor()

        # Paper trading state
        self.virtual_capital = TOTAL_CAPITAL
        self.current_position = None  # Currently held stock (if any)
        # 'None' means "nothing" — we don't hold any stock right now

        # Create trade log CSV if it doesn't exist
        self._setup_csv()

        print(f"\n  ✅ Paper Trader ready!")
        print(f"  📁 Trade log: {TRADE_LOG_FILE}")

    def _setup_csv(self):
        """
        Create the CSV trade log file with headers.
        CSV = Comma Separated Values — like a simple Excel file.
        """
        # Check if file already exists
        # os.path.exists() returns True if the file is already there
        if not os.path.exists(TRADE_LOG_FILE):
            with open(TRADE_LOG_FILE, 'w', newline='') as f:
                # 'w' = write mode (create new file)
                # 'newline=""' prevents blank lines between rows on Windows
                writer = csv.writer(f)
                # csv.writer creates a tool that writes CSV rows

                writer.writerow([
                    'Date', 'Time', 'Stock', 'Action',
                    'Entry_Price', 'Exit_Price',
                    'Stop_Loss', 'Target',
                    'Shares', 'Profit_Loss',
                    'Reason', 'AI_Verdict',
                    'RSI', 'EMA9', 'EMA21',
                    'Running_PnL', 'Capital'
                ])
                # writerow() writes one row to the CSV file
                # This first row is the HEADER (column names)

            print(f"  📝 Created new trade log: {TRADE_LOG_FILE}")
        else:
            print(f"  📝 Using existing trade log: {TRADE_LOG_FILE}")

    def scan_and_trade(self):
        """
        Main function — scan all stocks and execute paper trades.
        This is what you run during market hours.
        """
        print(f"\n{'=' * DISPLAY_WIDTH}")
        print(f"  🔍 SCANNING ALL STOCKS")
        print(f"  🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'=' * DISPLAY_WIDTH}")

        # Check if trading is allowed
        allowed, reason = self.risk_calc.is_trading_allowed()
        if not allowed:
            print(f"\n  🚫 Trading blocked: {reason}")
            return

        # Check if we already have an open position
        if self.current_position is not None:
            print(f"\n  📌 Already holding: {self.current_position['symbol']}")
            print(f"  → Checking if we should exit...")
            self._check_exit()
            return

        # Scan each stock in our watchlist
        buy_candidates = []
        # 'candidates' = stocks that MIGHT be good to buy

        for i, symbol in enumerate(WATCHLIST, 1):
            print(f"\n  [{i}/{len(WATCHLIST)}] Scanning {symbol}...")

            try:
                # Run signal engine
                signal_result = generate_signal(symbol)

                if signal_result['signal'] == 'BUY':
                    buy_candidates.append(signal_result)
                    print(f"  🟢 {symbol}: BUY signal found!")
                else:
                    print(f"  ⏭️  {symbol}: SKIP")

                # Be polite to Yahoo Finance
                time.sleep(YF_DELAY_SECONDS)

            except Exception as e:
                print(f"  ❌ {symbol}: Error — {e}")
                time.sleep(YF_DELAY_SECONDS)

        # Process buy candidates
        if len(buy_candidates) == 0:
            print(f"\n  😴 No BUY signals found. Waiting for next scan.")
            return

        print(f"\n{'━' * DISPLAY_WIDTH}")
        print(f"  🎯 Found {len(buy_candidates)} BUY candidate(s)!")
        print(f"{'━' * DISPLAY_WIDTH}")

        # Try each candidate until one gets approved
        for candidate in buy_candidates:
            # Check again if trading is still allowed
            allowed, reason = self.risk_calc.is_trading_allowed()
            if not allowed:
                print(f"\n  🚫 Trading blocked: {reason}")
                break

            result = self._process_buy_candidate(candidate)
            if result:
                break  # We made a trade, stop looking
            time.sleep(2)

    def _process_buy_candidate(self, signal_result):
        """
        Process a single BUY candidate through risk check and AI.
        Returns True if trade was executed, False if skipped.
        """
        symbol = signal_result['symbol']
        details = signal_result.get('details', {})
        current_price = details.get('current_price', 0)

        if current_price <= 0:
            print(f"  ⚠️  {symbol}: Invalid price. Skipping.")
            return False

        # Step 1: Risk Calculator
        print(f"\n  🛡️ Running risk calculator for {symbol}...")
        risk_result = self.risk_calc.calculate_trade(
            entry_price=current_price,
            stock_symbol=symbol.replace('.NS', '')
        )

        if not risk_result['approved']:
            print(f"  ⛔ Risk check FAILED for {symbol}")
            return False

        # Step 2: AI Second Opinion
        print(f"\n  🤖 Asking AI for second opinion on {symbol}...")
        ai_result = self.ai_advisor.get_verdict(signal_result, risk_result)

        if ai_result['verdict'] != 'EXECUTE':
            print(f"  ⛔ AI says SKIP: {ai_result['reason']}")
            self._log_trade(
                symbol=symbol, action='SKIP',
                entry_price=current_price, exit_price=0,
                stop_loss=risk_result['stop_loss'],
                target=risk_result['target'],
                shares=risk_result['shares'],
                pnl=0,
                reason=f"AI skip: {ai_result['reason'][:50]}",
                ai_verdict=ai_result['verdict'],
                rsi=details.get('rsi', {}).get('rsi', 0),
                ema9=details.get('ema', {}).get('ema_9', 0),
                ema21=details.get('ema', {}).get('ema_21', 0)
            )
            return False

        # Step 3: EXECUTE paper trade!
        print(f"\n  {'🟢' * 10}")
        print(f"  🟢 PAPER TRADE EXECUTED!")
        print(f"  🟢 Stock:      {symbol}")
        print(f"  🟢 Entry:      {CURRENCY}{current_price:.2f}")
        print(f"  🟢 Stop-Loss:  {CURRENCY}{risk_result['stop_loss']:.2f}")
        print(f"  🟢 Target:     {CURRENCY}{risk_result['target']:.2f}")
        print(f"  🟢 Shares:     {risk_result['shares']}")
        print(f"  🟢 AI Reason:  {ai_result['reason'][:60]}")
        print(f"  {'🟢' * 10}")

        # Store the position
        self.current_position = {
            'symbol': symbol,
            'entry_price': current_price,
            'stop_loss': risk_result['stop_loss'],
            'target': risk_result['target'],
            'trailing_activation': risk_result['trailing_activation'],
            'shares': risk_result['shares'],
            'trailing_active': False,
            'highest_price': current_price,
            'entry_time': datetime.now(),
            'rsi': details.get('rsi', {}).get('rsi', 0),
            'ema9': details.get('ema', {}).get('ema_9', 0),
            'ema21': details.get('ema', {}).get('ema_21', 0),
            'ai_reason': ai_result['reason']
        }

        return True

    def _check_exit(self):
        """
        Check if we should exit our current position.
        Checks: stop-loss, target, trailing stop, force close time.
        """
        if self.current_position is None:
            return

        pos = self.current_position
        symbol = pos['symbol']

        # Fetch current price
        try:
            data = yf.download(symbol, period="1d", interval="1m",
                              progress=False, auto_adjust=True)

            if data.columns.nlevels > 1:
                data.columns = data.columns.droplevel('Ticker')

            if len(data) == 0:
                print(f"  ⚠️  No data for {symbol}. Market closed?")
                return

            current_price = float(data['Close'].iloc[-1])

        except Exception as e:
            print(f"  ❌ Error fetching {symbol}: {e}")
            return

        # Update highest price seen (for trailing stop)
        if current_price > pos['highest_price']:
            pos['highest_price'] = current_price

        # Calculate current P&L
        pnl_per_share = current_price - pos['entry_price']
        pnl_pct = (pnl_per_share / pos['entry_price']) * 100
        total_pnl = pnl_per_share * pos['shares']

        print(f"\n  📊 Position: {symbol}")
        print(f"  Entry: {CURRENCY}{pos['entry_price']:.2f} → "
              f"Current: {CURRENCY}{current_price:.2f} "
              f"({pnl_pct:+.2f}%)")

        exit_reason = None
        exit_price = current_price

        # Check 1: Stop-loss hit?
        if current_price <= pos['stop_loss']:
            exit_reason = f"Stop-loss hit at {CURRENCY}{pos['stop_loss']:.2f}"

        # Check 2: Target hit?
        elif current_price >= pos['target']:
            exit_reason = f"Target hit at {CURRENCY}{pos['target']:.2f}"

        # Check 3: Activate trailing stop?
        elif current_price >= pos['trailing_activation'] and not pos['trailing_active']:
            pos['trailing_active'] = True
            new_stop = current_price * (1 - STOP_LOSS_PCT / 100)
            if new_stop > pos['stop_loss']:
                pos['stop_loss'] = round(new_stop, 2)
            print(f"  🔄 Trailing stop ACTIVATED! New SL: "
                  f"{CURRENCY}{pos['stop_loss']:.2f}")

        # Check 4: Update trailing stop if active
        elif pos['trailing_active']:
            new_stop = pos['highest_price'] * (1 - STOP_LOSS_PCT / 100)
            if new_stop > pos['stop_loss']:
                pos['stop_loss'] = round(new_stop, 2)
                print(f"  🔄 Trailing stop moved up: "
                      f"{CURRENCY}{pos['stop_loss']:.2f}")

            if current_price <= pos['stop_loss']:
                exit_reason = (f"Trailing stop hit at "
                              f"{CURRENCY}{pos['stop_loss']:.2f}")

        # Check 5: Force close time?
        now = datetime.now()
        force_close_minutes = FORCE_CLOSE_HOUR * 60 + FORCE_CLOSE_MIN
        current_minutes = now.hour * 60 + now.minute

        if current_minutes >= force_close_minutes:
            exit_reason = "Force close — market closing soon"

        # EXIT if any reason triggered
        if exit_reason:
            total_pnl = round((current_price - pos['entry_price']) * pos['shares'], 2)

            emoji = "📈" if total_pnl >= 0 else "📉"
            print(f"\n  {emoji} EXITING: {exit_reason}")
            print(f"  {emoji} P&L: {CURRENCY}{total_pnl:+.2f}")

            # Record the trade
            self.risk_calc.record_trade(
                symbol=pos['symbol'].replace('.NS', ''),
                entry_price=pos['entry_price'],
                exit_price=current_price,
                shares=pos['shares']
            )

            # Log to CSV
            self._log_trade(
                symbol=pos['symbol'],
                action='BUY→SELL',
                entry_price=pos['entry_price'],
                exit_price=current_price,
                stop_loss=pos['stop_loss'],
                target=pos['target'],
                shares=pos['shares'],
                pnl=total_pnl,
                reason=exit_reason,
                ai_verdict='EXECUTED',
                rsi=pos['rsi'],
                ema9=pos['ema9'],
                ema21=pos['ema21']
            )

            # Clear the position
            self.current_position = None
        else:
            print(f"  ⏳ Holding... SL: {CURRENCY}{pos['stop_loss']:.2f} "
                  f"| Target: {CURRENCY}{pos['target']:.2f}")

    def _log_trade(self, symbol, action, entry_price, exit_price,
                   stop_loss, target, shares, pnl, reason,
                   ai_verdict, rsi, ema9, ema21):
        """
        Write one trade record to the CSV file.
        Like writing one line in your trading diary.
        """
        now = datetime.now()

        with open(TRADE_LOG_FILE, 'a', newline='') as f:
            # 'a' = append mode (add to end, don't overwrite)
            writer = csv.writer(f)
            writer.writerow([
                now.strftime('%Y-%m-%d'),
                now.strftime('%H:%M:%S'),
                symbol.replace('.NS', ''),
                action,
                round(entry_price, 2),
                round(exit_price, 2),
                round(stop_loss, 2),
                round(target, 2),
                shares,
                round(pnl, 2),
                reason[:60],
                ai_verdict,
                round(rsi, 2),
                round(ema9, 2),
                round(ema21, 2),
                round(self.risk_calc.daily_pnl, 2),
                round(self.virtual_capital + self.risk_calc.daily_pnl, 2)
            ])

    def show_status(self):
        """Show current bot status — like a dashboard."""
        print(f"\n{'=' * DISPLAY_WIDTH}")
        print(f"  📊 BOT STATUS")
        print(f"  🕐 {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'=' * DISPLAY_WIDTH}")

        print(f"\n  💰 Capital:       {CURRENCY}{self.virtual_capital:,.2f}")
        print(f"  📈 Daily P&L:     {CURRENCY}{self.risk_calc.daily_pnl:+,.2f}")
        print(f"  🔢 Trades Today:  {self.risk_calc.trades_today}/"
              f"{MAX_TRADES_PER_DAY}")

        if self.current_position:
            pos = self.current_position
            print(f"\n  📌 OPEN POSITION:")
            print(f"     Stock:  {pos['symbol']}")
            print(f"     Entry:  {CURRENCY}{pos['entry_price']:.2f}")
            print(f"     SL:     {CURRENCY}{pos['stop_loss']:.2f}")
            print(f"     Target: {CURRENCY}{pos['target']:.2f}")
            print(f"     Shares: {pos['shares']}")
            trailing = "YES" if pos['trailing_active'] else "NO"
            print(f"     Trailing: {trailing}")
        else:
            print(f"\n  📌 No open position")

        allowed, reason = self.risk_calc.is_trading_allowed()
        status = "🟢 ACTIVE" if allowed else f"🔴 STOPPED ({reason})"
        print(f"\n  🤖 Status: {status}")
        print(f"{'=' * DISPLAY_WIDTH}")

    def run_once(self):
        """
        Run one complete scan-and-trade cycle.
        Call this every 5 minutes during market hours.
        """
        self.show_status()
        self.scan_and_trade()
        self.show_status()

    def end_of_day(self):
        """
        End of day cleanup.
        Force close any open positions.
        Show daily summary.
        """
        print(f"\n{'=' * DISPLAY_WIDTH}")
        print(f"  🌅 END OF DAY ROUTINE")
        print(f"{'=' * DISPLAY_WIDTH}")

        # Force close open position
        if self.current_position:
            print(f"\n  ⚠️  Force closing: {self.current_position['symbol']}")
            self._check_exit()

        # Show daily summary
        self.risk_calc.get_daily_summary()

        # AI usage report
        self.ai_advisor.get_usage_report()


# ========================================================
# RUN: Paper Trading Test
# ========================================================

if __name__ == "__main__":

    print("=" * DISPLAY_WIDTH)
    print("  🎮 PAPER TRADING BOT — Test Run")
    print(f"  ⚠️  Using FAKE money — no real trades!")
    print("=" * DISPLAY_WIDTH)

    # Create the paper trader
    trader = PaperTrader()

    # Run one scan cycle
    print(f"\n  🚀 Starting single scan...")
    print(f"  This will scan all 17 stocks.")
    print(f"  It may take 2-3 minutes (Yahoo rate limits).\n")

    trader.run_once()

    # Show end of day summary
    trader.end_of_day()

    print(f"\n{'=' * DISPLAY_WIDTH}")
    print(f"  ✅ Paper trading test complete!")
    print(f"  📁 Check {TRADE_LOG_FILE} for trade records")
    print(f"{'=' * DISPLAY_WIDTH}")