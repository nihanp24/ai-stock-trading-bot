# ============================================
# AI ADVISOR V4 — NVIDIA (Free) + Claude (Paid)
#
# Supports 4 AI providers:
#   nvidia → FREE, fast, smart (our default!)
#   claude → Paid, smartest (for real trading)
#   ollama → FREE, slow, local (backup)
#   none   → No AI (bot decides alone)
#
# Switch in config.py: AI_PROVIDER = "nvidia"
# ============================================

from datetime import datetime

from config import (
    STOP_LOSS_PCT, TARGET_PCT, MIN_RISK_REWARD,
    MAX_CAPITAL_PER_TRADE, TOTAL_CAPITAL, CURRENCY,
    DISPLAY_WIDTH, AI_PROVIDER, NVIDIA_MODEL,
    CLAUDE_MODEL
)

# Try to import API keys
try:
    from secrets import NVIDIA_API_KEY
except ImportError:
    NVIDIA_API_KEY = ""

try:
    from secrets import CLAUDE_API_KEY
except ImportError:
    CLAUDE_API_KEY = ""


# System prompt — same instructions for ALL AI providers
SYSTEM_PROMPT = (
    "You are a strict intraday trading risk advisor for "
    "the Indian stock market (NSE). You analyze trading "
    "signals and give a final verdict. You must respond "
    "in EXACTLY this format:\n"
    "VERDICT: EXECUTE or SKIP\n"
    "REASON: One sentence explanation.\n"
    "Be conservative. When in doubt, SKIP. "
    "Protecting capital is more important than profit. "
    "Keep your response under 50 words total."
)


class AIAdvisor:
    """
    AI second opinion for trading decisions.
    Supports NVIDIA (free), Claude (paid), Ollama (local).
    """

    def __init__(self):
        """Set up AI based on config.py."""
        self.provider = AI_PROVIDER.lower()
        self.client = None
        self.model = None
        self.total_calls = 0

        print(f"  🤖 AI Provider: {self.provider.upper()}")

        if self.provider == "nvidia":
            self._setup_nvidia()
        elif self.provider == "claude":
            self._setup_claude()
        elif self.provider == "ollama":
            self._setup_ollama()
        elif self.provider == "none":
            print("  ℹ️  AI disabled. Bot decides on its own.")
        else:
            print(f"  ❌ Unknown provider: {self.provider}")
            self.provider = "none"

    def _setup_nvidia(self):
        """Set up NVIDIA API (FREE!)."""
        try:
            from openai import OpenAI

            if not NVIDIA_API_KEY or "paste" in NVIDIA_API_KEY:
                print("  ❌ NVIDIA API key not set in secrets.py")
                print("  → Get free key: https://build.nvidia.com/")
                self.client = None
                return

            # Create OpenAI client but point it to NVIDIA's servers
            # base_url tells the library "don't go to OpenAI, 
            # go to NVIDIA instead"
            self.client = OpenAI(
                base_url="https://integrate.api.nvidia.com/v1",
                api_key=NVIDIA_API_KEY
            )
            self.model = NVIDIA_MODEL

            print(f"  ✅ NVIDIA connected! Model: {NVIDIA_MODEL}")
            print(f"  💰 Cost: FREE (1000 credits included)")
            print(f"  ⚡ Speed: Very fast (NVIDIA supercomputers)")

        except ImportError:
            print("  ❌ OpenAI library not installed.")
            print("  → Run: pip install openai")
            self.client = None
        except Exception as e:
            print(f"  ❌ NVIDIA setup failed: {e}")
            self.client = None

    def _setup_claude(self):
        """Set up Claude API (paid)."""
        try:
            import anthropic

            if not CLAUDE_API_KEY or CLAUDE_API_KEY == "":
                print("  ❌ Claude API key not set in secrets.py")
                self.client = None
                return

            self.client = anthropic.Anthropic(api_key=CLAUDE_API_KEY)
            self.model = CLAUDE_MODEL
            print(f"  ✅ Claude connected! Model: {CLAUDE_MODEL}")
            print(f"  💰 Cost: ~₹0.012 per call")

        except ImportError:
            print("  ❌ Run: pip install anthropic")
            self.client = None
        except Exception as e:
            print(f"  ❌ Claude failed: {e}")
            self.client = None

    def _setup_ollama(self):
        """Set up Ollama (local, free)."""
        try:
            import ollama as ollama_lib
            self.client = ollama_lib

            from config import OLLAMA_MODEL
            self.model = OLLAMA_MODEL

            models = ollama_lib.list()
            model_names = [m.model for m in models.models]
            model_found = any(OLLAMA_MODEL in name for name in model_names)

            if model_found:
                print(f"  ✅ Ollama connected! Model: {OLLAMA_MODEL}")
                print(f"  💰 Cost: FREE (runs locally)")
            else:
                print(f"  ⚠️  Model not found. Run: ollama pull {OLLAMA_MODEL}")
                self.client = None

        except ImportError:
            print("  ❌ Run: pip install ollama")
            self.client = None
        except Exception as e:
            print(f"  ❌ Ollama failed: {e}")
            self.client = None

    def get_verdict(self, signal_data, risk_data):
        """
        Ask AI for trading verdict. Works with ANY provider.
        
        Returns same format regardless of which AI is used:
        {
            'verdict': 'EXECUTE' or 'SKIP',
            'reason': 'One sentence',
            'ai_available': True/False,
            'provider': 'nvidia'/'claude'/'ollama'/'none'
        }
        """
        # No AI? Use signal engine decision directly
        if self.client is None or self.provider == "none":
            return {
                'verdict': (
                    'EXECUTE' if signal_data.get('signal') == 'BUY'
                    else 'SKIP'
                ),
                'reason': 'AI not available — signal engine decision used.',
                'ai_available': False,
                'provider': 'none'
            }

        prompt = self._build_prompt(signal_data, risk_data)

        if self.provider == "nvidia":
            return self._ask_nvidia(prompt)
        elif self.provider == "claude":
            return self._ask_claude(prompt)
        elif self.provider == "ollama":
            return self._ask_ollama(prompt)

    def _ask_nvidia(self, prompt):
        """Send prompt to NVIDIA API."""
        try:
            print(f"  🤖 Asking NVIDIA AI...")

            # NVIDIA uses the same format as OpenAI
            # .chat.completions.create() sends our question
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                # Low temperature = strict, consistent answers
                max_tokens=100
                # Brief response — we want VERDICT + REASON only
            )

            # Extract the reply text
            ai_reply = response.choices[0].message.content.strip()
            # response.choices = list of possible replies
            # [0] = first (and only) reply
            # .message.content = the actual text

            self.total_calls += 1

            verdict, reason = self._parse_response(ai_reply)

            print(f"  🤖 NVIDIA says: {verdict}")
            print(f"  💬 Reason: {reason}")

            return {
                'verdict': verdict,
                'reason': reason,
                'ai_available': True,
                'provider': 'nvidia',
                'raw_response': ai_reply
            }

        except Exception as e:
            error_msg = str(e)
            print(f"  ❌ NVIDIA error: {error_msg[:150]}")

            if "401" in error_msg:
                print(f"  💡 Invalid API key. Check secrets.py")
            elif "429" in error_msg:
                print(f"  💡 Rate limited. Wait 1 minute.")
            elif "credits" in error_msg.lower():
                print(f"  💡 Free credits exhausted.")

            return {
                'verdict': 'SKIP',
                'reason': 'AI error — skipping for safety.',
                'ai_available': False,
                'provider': 'nvidia'
            }

    def _ask_claude(self, prompt):
        """Send prompt to Claude API."""
        try:
            import anthropic
            print(f"  🤖 Asking Claude...")

            response = self.client.messages.create(
                model=self.model,
                max_tokens=100,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}]
            )

            ai_reply = response.content[0].text.strip()
            self.total_calls += 1
            verdict, reason = self._parse_response(ai_reply)

            print(f"  🤖 Claude says: {verdict}")
            print(f"  💬 Reason: {reason}")

            return {
                'verdict': verdict,
                'reason': reason,
                'ai_available': True,
                'provider': 'claude',
                'raw_response': ai_reply
            }

        except Exception as e:
            print(f"  ❌ Claude error: {e}")
            return {
                'verdict': 'SKIP',
                'reason': 'AI error — skipping for safety.',
                'ai_available': False,
                'provider': 'claude'
            }

    def _ask_ollama(self, prompt):
        """Send prompt to Ollama (local)."""
        try:
            print(f"  🤖 Asking Ollama (local, may take 10-30s)...")

            response = self.client.chat(
                model=self.model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": prompt}
                ],
                options={"temperature": 0.1, "num_predict": 100}
            )

            ai_reply = response['message']['content'].strip()
            self.total_calls += 1
            verdict, reason = self._parse_response(ai_reply)

            print(f"  🤖 Ollama says: {verdict}")
            print(f"  💬 Reason: {reason}")

            return {
                'verdict': verdict,
                'reason': reason,
                'ai_available': True,
                'provider': 'ollama',
                'raw_response': ai_reply
            }

        except Exception as e:
            print(f"  ❌ Ollama error: {e}")
            return {
                'verdict': 'SKIP',
                'reason': 'AI error — skipping for safety.',
                'ai_available': False,
                'provider': 'ollama'
            }

    def _build_prompt(self, signal_data, risk_data):
        """Build trading analysis prompt for AI."""
        symbol = signal_data.get('symbol', 'UNKNOWN')
        details = signal_data.get('details', {})

        ema = details.get('ema', {})
        rsi = details.get('rsi', {})
        vwap = details.get('vwap', {})
        volume = details.get('volume', {})
        movement = details.get('movement', {})

        prompt = f"""INTRADAY TRADE ANALYSIS — Give verdict.

STOCK: {symbol}
SIGNAL: {signal_data.get('signal', 'UNKNOWN')}

EMA-9: {ema.get('ema_9', 'N/A')} | EMA-21: {ema.get('ema_21', 'N/A')} | Crossover: {ema.get('crossover', 'N/A')} | Bullish: {ema.get('bullish', 'N/A')}
RSI: {rsi.get('rsi', 'N/A')} ({rsi.get('status', 'N/A')})
Price: {vwap.get('current_price', 'N/A')} | VWAP: {vwap.get('vwap', 'N/A')} | Above: {vwap.get('above_vwap', 'N/A')}
Volume: {volume.get('ratio', 'N/A')}x (need 1.5x)
Day Move: {movement.get('move_pct', 'N/A')}% (max 2%)

Entry: {risk_data.get('entry_price', 'N/A')} | SL: {risk_data.get('stop_loss', 'N/A')} | Target: {risk_data.get('target', 'N/A')}
Shares: {risk_data.get('shares', 0)} | Risk: {risk_data.get('total_risk', 0)} | Reward: {risk_data.get('total_reward', 0)} | R:R 1:{risk_data.get('risk_reward_ratio', 0)}

VERDICT: EXECUTE or SKIP?
REASON: One sentence."""
        return prompt

    def _parse_response(self, ai_reply):
        """Extract VERDICT and REASON from AI response."""
        verdict = "SKIP"
        reason = "Could not parse AI response."

        upper = ai_reply.upper()

        if "EXECUTE" in upper:
            verdict = "EXECUTE"
        elif "SKIP" in upper:
            verdict = "SKIP"

        if "REASON:" in upper:
            idx = upper.index("REASON:") + 7
            reason = ai_reply[idx:].strip().strip('. \n')
            if reason:
                reason = reason[0].upper() + reason[1:]
        elif ai_reply:
            reason = ai_reply.strip()

        return verdict, reason

    def get_usage_report(self):
        """Show AI usage stats."""
        print(f"\n  🤖 AI USAGE REPORT")
        print(f"  {'─' * 40}")
        print(f"  Provider:    {self.provider.upper()}")
        print(f"  API Calls:   {self.total_calls}")

        if self.provider == "nvidia":
            print(f"  Cost:        {CURRENCY}0.00 (FREE!)")
            print(f"  Credits:     1000 free calls included")
            remaining = max(0, 1000 - self.total_calls)
            print(f"  Remaining:   ~{remaining} calls")
        elif self.provider == "claude":
            cost = self.total_calls * 0.012
            print(f"  Cost:        {CURRENCY}{cost:.2f}")
        else:
            print(f"  Cost:        {CURRENCY}0.00")

        return {'calls': self.total_calls, 'provider': self.provider}


# ========================================================
# TEST
# ========================================================

if __name__ == "__main__":

    print("=" * DISPLAY_WIDTH)
    print(f"  🤖 AI ADVISOR V4 — Multi-Provider")
    print(f"  Current Provider: {AI_PROVIDER.upper()}")
    print("=" * DISPLAY_WIDTH)

    advisor = AIAdvisor()

    # Skip tests if AI not connected
    if advisor.client is None and advisor.provider != "none":
        print("\n  ⚠️  AI not connected. Fix the setup issue above first.")
        print("  Then run this test again.")
    else:
        # ---- TEST 1: Strong BUY ----
        print(f"\n{'━' * DISPLAY_WIDTH}")
        print(f"  📌 TEST 1: Strong BUY signal")
        print(f"{'━' * DISPLAY_WIDTH}")

        test_signal_1 = {
            'symbol': 'TATASTEEL.NS',
            'signal': 'BUY',
            'details': {
                'ema': {
                    'crossover': True, 'bullish': True,
                    'ema_9': 140.50, 'ema_21': 139.80
                },
                'rsi': {
                    'rsi': 52.3, 'status': 'PERFECT',
                    'ok_to_trade': True, 'reason': 'Sweet spot'
                },
                'vwap': {
                    'vwap': 139.20, 'current_price': 140.00,
                    'above_vwap': True, 'reason': 'Above VWAP'
                },
                'volume': {
                    'ratio': 1.85, 'ok_to_trade': True,
                    'reason': 'Strong volume'
                },
                'movement': {
                    'move_pct': 1.08, 'ok_to_trade': True,
                    'reason': 'Within limit'
                }
            }
        }

        test_risk_1 = {
            'entry_price': 140.00, 'stop_loss': 139.30,
            'target': 141.40, 'shares': 17,
            'total_risk': 11.90, 'total_reward': 23.80,
            'risk_reward_ratio': 2.0
        }

        result1 = advisor.get_verdict(test_signal_1, test_risk_1)

        # Brief pause between calls
        import time
        time.sleep(2)

        # ---- TEST 2: Should SKIP ----
        print(f"\n{'━' * DISPLAY_WIDTH}")
        print(f"  📌 TEST 2: Weak signal (overbought)")
        print(f"{'━' * DISPLAY_WIDTH}")

        test_signal_2 = {
            'symbol': 'RELIANCE.NS',
            'signal': 'SKIP',
            'details': {
                'ema': {
                    'crossover': False, 'bullish': True,
                    'ema_9': 1416.50, 'ema_21': 1414.20
                },
                'rsi': {
                    'rsi': 72.5, 'status': 'OVERBOUGHT',
                    'ok_to_trade': False, 'reason': 'Overbought'
                },
                'vwap': {
                    'vwap': 1412.30, 'current_price': 1414.00,
                    'above_vwap': True, 'reason': 'Above VWAP'
                },
                'volume': {
                    'ratio': 1.20, 'ok_to_trade': False,
                    'reason': 'Below threshold'
                },
                'movement': {
                    'move_pct': 1.14, 'ok_to_trade': True,
                    'reason': 'Within limit'
                }
            }
        }

        test_risk_2 = {
            'entry_price': 1414.00, 'stop_loss': 1406.93,
            'target': 1428.14, 'shares': 1,
            'total_risk': 7.07, 'total_reward': 14.14,
            'risk_reward_ratio': 2.0
        }

        result2 = advisor.get_verdict(test_signal_2, test_risk_2)

        # ---- SUMMARY ----
        advisor.get_usage_report()

        print(f"\n{'=' * DISPLAY_WIDTH}")
        print(f"  📋 RESULTS")
        print(f"  {'─' * 45}")
        print(f"  Test 1 (Strong BUY):  {result1['verdict']}")
        print(f"    → {result1['reason'][:60]}")
        print(f"  Test 2 (Overbought):  {result2['verdict']}")
        print(f"    → {result2['reason'][:60]}")
        print(f"\n  ✅ Expected: Test1=EXECUTE, Test2=SKIP")
        print(f"{'=' * DISPLAY_WIDTH}")