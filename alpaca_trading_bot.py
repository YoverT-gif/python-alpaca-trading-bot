"""
Alpaca Paper Trading Starter Script
------------------------------------
This script connects to Alpaca's PAPER TRADING account (fake money, real market data)
so you can test buying/selling stocks with code, with zero financial risk.

SETUP STEPS:
1. Create a free account at https://alpaca.markets
2. Go to your dashboard and switch to "Paper Trading"
3. Generate an API Key + Secret Key
4. Install the SDK:  pip install alpaca-py
5. Set your keys as environment variables (see CONFIG below)
"""

from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, TakeProfitRequest, StopLossRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderClass
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest, StockLatestQuoteRequest, StockLatestTradeRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.requests import GetOrdersRequest
from alpaca.trading.enums import QueryOrderStatus
from datetime import datetime, timedelta
import os
import time

# ---- CONFIG ----
# Keys are read from environment variables so they never end up in the code
# (or on GitHub). In Terminal, before running:
#   export ALPACA_API_KEY="your_key"
#   export ALPACA_SECRET_KEY="your_secret"
API_KEY = os.environ.get("ALPACA_API_KEY")
SECRET_KEY = os.environ.get("ALPACA_SECRET_KEY")
if not API_KEY or not SECRET_KEY:
    raise SystemExit("Set the ALPACA_API_KEY and ALPACA_SECRET_KEY environment variables first.")
PAPER = True  # keep this True unless you fully intend to trade real money

# ---- RISK MANAGEMENT SETTINGS ----
# These control the automatic sell triggers. Tune these however you want to test.
TAKE_PROFIT_PCT = 0.05   # sell automatically if price rises 5% from entry
STOP_LOSS_PCT = 0.03     # sell automatically if price drops 3% from entry

trading_client = TradingClient(API_KEY, SECRET_KEY, paper=PAPER)
data_client = StockHistoricalDataClient(API_KEY, SECRET_KEY)


def get_account_info():
    """Print basic account info: cash, buying power, portfolio value."""
    account = trading_client.get_account()
    print(f"Cash: ${account.cash}")
    print(f"Buying Power: ${account.buying_power}")
    print(f"Portfolio Value: ${account.portfolio_value}")


def get_current_price(symbol: str):
    """Get the latest traded price for a symbol (closer to what Alpaca
    uses internally as the order's base_price than a bid/ask quote is)."""
    request = StockLatestTradeRequest(symbol_or_symbols=symbol)
    trade = data_client.get_stock_latest_trade(request)
    return float(trade[symbol].price)


def buy_with_auto_exit(symbol: str, qty: float):
    """
    Place a BUY order that automatically sells itself later:
    - if price rises by TAKE_PROFIT_PCT -> sells for a profit
    - if price drops by STOP_LOSS_PCT -> sells to cut the loss
    This is called a 'bracket order' -- Alpaca manages the exit conditions
    on their end, so you don't need to keep this script running to catch it.
    """
    current_price = get_current_price(symbol)
    take_profit_price = round(current_price * (1 + TAKE_PROFIT_PCT), 2)
    # Small extra buffer (0.2%) so minor price movement between fetching the
    # quote and the order reaching Alpaca doesn't push the stop too close to
    # (or above) the real-time price and get rejected.
    stop_loss_price = round(current_price * (1 - STOP_LOSS_PCT - 0.002), 2)

    order = MarketOrderRequest(
        symbol=symbol,
        qty=qty,
        side=OrderSide.BUY,
        time_in_force=TimeInForce.GTC,  # keep the exit orders alive across multiple days
        order_class=OrderClass.BRACKET,
        take_profit=TakeProfitRequest(limit_price=take_profit_price),
        stop_loss=StopLossRequest(stop_price=stop_loss_price),
    )
    result = trading_client.submit_order(order)
    print(f"BUY {qty} {symbol} @ ~${current_price:.2f}")
    print(f"  -> will auto-SELL at ${take_profit_price} (take profit) "
          f"or ${stop_loss_price} (stop loss)")
    return result


def sell_stock(symbol: str, qty: float):
    """Place a market order to SELL a stock.

    Any open take-profit / stop-loss orders for the symbol are cancelled first,
    because they reserve the shares and would otherwise block this sell.
    """
    open_orders = trading_client.get_orders(
        filter=GetOrdersRequest(status=QueryOrderStatus.OPEN, symbols=[symbol])
    )
    for open_order in open_orders:
        trading_client.cancel_order_by_id(open_order.id)

    order = MarketOrderRequest(
        symbol=symbol,
        qty=qty,
        side=OrderSide.SELL,
        time_in_force=TimeInForce.DAY,
    )
    result = trading_client.submit_order(order)
    print(f"SELL order submitted: {qty} shares of {symbol}")
    return result


def get_recent_closes(symbol: str, lookback_days: int = 30):
    """Fetch recent daily closing prices for a symbol.

    Uses an explicit start/end date range (instead of just `limit`) and
    pads the range to account for weekends/holidays, since markets aren't
    open every calendar day.
    """
    end = datetime.now() - timedelta(minutes=16)  # avoid the most recent unsettled bar
    start = end - timedelta(days=int(lookback_days * 2.2) + 5)  # pad for weekends/holidays

    request = StockBarsRequest(
        symbol_or_symbols=symbol,
        timeframe=TimeFrame.Day,
        start=start,
        end=end,
    )
    bars = data_client.get_stock_bars(request)
    closes = [bar.close for bar in bars[symbol]]
    return closes


def simple_moving_average_strategy(symbol: str, qty: float, short_window=5, long_window=20):
    """
    Very basic example strategy:
    - If short-term average price > long-term average price -> BUY
    - If short-term average price < long-term average price -> SELL
    This is for learning purposes only, not financial advice.
    """
    closes = get_recent_closes(symbol, lookback_days=long_window + 5)

    if len(closes) < long_window:
        print("Not enough data yet.")
        return

    short_avg = sum(closes[-short_window:]) / short_window
    long_avg = sum(closes[-long_window:]) / long_window

    print(f"{symbol} — Short MA: {short_avg:.2f}, Long MA: {long_avg:.2f}")

    positions = {p.symbol: p for p in trading_client.get_all_positions()}

    if short_avg > long_avg and symbol not in positions:
        buy_with_auto_exit(symbol, qty)
    elif short_avg < long_avg and symbol in positions:
        sell_stock(symbol, qty)
    else:
        print("No action taken.")


def market_is_open():
    """Check whether the stock market is currently open."""
    clock = trading_client.get_clock()
    return clock.is_open


if __name__ == "__main__":
    get_account_info()

    CHECK_INTERVAL_SECONDS = 60 * 15  # re-check every 15 minutes
    SYMBOL = "AAPL"
    QTY = 1

    print(f"\nStarting continuous run — checking {SYMBOL} every "
          f"{CHECK_INTERVAL_SECONDS // 60} minutes while the market is open.")
    print("Leave this window open. Press Ctrl+C to stop.\n")

    while True:
        try:
            if market_is_open():
                simple_moving_average_strategy(SYMBOL, qty=QTY)
            else:
                print("Market is closed right now — waiting...")
        except Exception as e:
            # Don't let one bad request (e.g. a dropped connection) kill the loop
            print(f"Error during check: {e}")

        time.sleep(CHECK_INTERVAL_SECONDS)