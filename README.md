# python-alpaca-trading-bot
# python-alpaca-trading-bot

Automated stock trading bot in Python using the Alpaca **paper-trading** API. It uses a moving average crossover strategy with bracket orders (take-profit / stop-loss) on a continuous polling loop. Built with Claude as an AI coding assistant.

> **Disclaimer:** This is an educational project that runs against Alpaca's paper-trading account (simulated money). It is not financial advice, and nothing here guarantees profit. Do not point it at a live account without fully understanding the risks.

## How it works

- Every 15 minutes, while the market is open, the bot pulls recent daily closing prices.
- If the 5-day average is above the 20-day average and there is no open position, it **buys** with a bracket order.
- The bracket order automatically sells at a take-profit price (default +5%) or a stop-loss price (default -3%), and stays active across days (GTC).
- If the 5-day average drops below the 20-day average while a position is open, it cancels the open exit orders and **sells**.

## Setup

1. Create a free account at [alpaca.markets](https://alpaca.markets) and switch to **Paper Trading**.
2. Generate an API key and secret.
3. Install the dependency:
   ```
   pip install alpaca-py
   ```
4. Set your keys as environment variables (never hardcode them or commit them):
   ```
   export ALPACA_API_KEY="your_key"
   export ALPACA_SECRET_KEY="your_secret"
   ```
5. Run the bot:
   ```
   python3 alpaca_trading_bot.py
   ```

Press `Ctrl+C` to stop it.

## Configuration

Edit the constants in `alpaca_trading_bot.py`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `TAKE_PROFIT_PCT` | `0.05` | Sell automatically after a 5% gain |
| `STOP_LOSS_PCT` | `0.03` | Sell automatically after a 3% loss |
| `SYMBOL` | `"AAPL"` | Stock to trade |
| `QTY` | `1` | Shares per trade |
| `CHECK_INTERVAL_SECONDS` | `900` | How often to re-check |

## Notes

- The script only runs while the terminal is open and the machine is awake.
- Keep `PAPER = True`. The bot is a learning tool, and the simple strategy has no proven edge.