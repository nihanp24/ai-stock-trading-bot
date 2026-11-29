# AI-Assisted Stock Trading Bot

A Python-based **NSE paper-trading simulator** that combines rule-based technical signals, risk controls, and an LLM-assisted signal review workflow.

> **Important:** This project is described as a paper-trading simulator. It is not a live brokerage execution system, and its outputs are not financial advice. Simulated or historical performance does not guarantee future results.

## Project Overview

The simulator uses 5-minute market data obtained with `yfinance`. Its signal engine evaluates a combination of technical indicators and trading-session conditions. A risk manager applies predefined limits before a trade is accepted by the simulator. An LLM advisor can review generated signals using a configurable provider.

Trades are recorded to CSV files for later inspection.

## Features

### Market data
- Retrieves 5-minute market data with `yfinance`.
- Focuses on NSE stocks.

### Technical signal engine
The strategy combines:
- Exponential Moving Average (EMA) crossover
- Relative Strength Index (RSI)
- Volume Weighted Average Price (VWAP)
- Volume checks
- Time-of-day conditions

### Risk management
The risk manager includes:
- Stop-loss and profit-target levels
- Minimum 1:2 risk-reward requirement
- Per-trade capital cap
- Daily loss limit
- Maximum trade-count limit

### LLM-assisted signal review
The advisor supports switching between:
- NVIDIA
- Claude
- Ollama

The LLM advisor reviews signals produced by the strategy; it is an additional review step rather than a replacement for the rule-based signal engine.

### Trade records
- Logs simulated trades to CSV for review and analysis.

## Technology

| Area | Tools / Concepts |
|---|---|
| Language | Python |
| Market data | `yfinance`, 5-minute data |
| Indicators | EMA, RSI, VWAP, volume |
| Strategy filters | Time-of-day checks |
| AI assistance | NVIDIA, Claude, Ollama |
| Output | CSV trade logs |

## Trading Workflow

1. Retrieve 5-minute market data for an NSE symbol.
2. Evaluate EMA crossover, RSI, VWAP, volume, and time-of-day conditions.
3. Generate a candidate signal when the strategy conditions are satisfied.
4. Apply capital, stop-loss, target, daily-loss, trade-count, and risk-reward checks.
5. Send the signal for optional LLM-assisted review.
6. Record simulated trade activity to CSV.

## Repository Layout

The source archive has not yet been inspected in this environment. The exact module names, entry point, and directory tree will be documented after source files are available for review. No unverified file paths or run commands are listed here.

## Setup

Exact installation and execution commands will be added after verifying the source tree and its dependency manifest. Do not guess package versions or create API credentials from the examples in this README.

For any LLM provider credentials used by the project:
- Keep keys in local environment variables or an untracked `.env` file.
- Never commit API tokens, provider keys, account credentials, or local configuration containing secrets.
- Provide a sanitized `.env.example` only after the required variable names have been checked against the code.

## Limitations and Responsible Use

- This project is for paper trading and experimentation, not live order execution.
- Market data availability, delays, symbol formats, and provider limits may affect results.
- LLM output can be incorrect or inconsistent and should not be treated as a trading guarantee.
- Backtesting and paper-trading results do not guarantee future performance.
- Nothing in this repository should be interpreted as financial advice.

## Planned Documentation

- Verified project directory tree and entry point
- Dependency installation and configuration
- Strategy parameters and indicator calculations
- CSV output schema and sample paper-trade run
- Tests and reproducibility notes

## Author

**Nihan Pasha**  
GitHub: [@nihanp24](https://github.com/nihanp24)
