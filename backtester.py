import pandas as pd
import requests
import time

# --- CoinGecko API Functions ---
def get_top_10_coins():
    """Fetches the top 10 cryptocurrencies by market cap from CoinGecko."""
    url = "https://api.coingecko.com/api/v3/coins/markets"
    params = {
        "vs_currency": "usd",
        "order": "market_cap_desc",
        "per_page": 10,
        "page": 1,
        "sparkline": "false"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        return [coin['id'] for coin in response.json()]
    except requests.exceptions.RequestException as e:
        print(f"Error fetching top 10 coins: {e}")
        return None

def get_historical_data(coin_id, days=365):
    """Fetches historical market data for a specific coin from CoinGecko."""
    url = f"https://api.coingecko.com/api/v3/coins/{coin_id}/market_chart"
    params = {
        "vs_currency": "usd",
        "days": days,
        "interval": "daily"
    }
    try:
        response = requests.get(url, params=params)
        response.raise_for_status()
        data = response.json()
        df = pd.DataFrame(data['prices'], columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('date', inplace=True)
        return df[['price']]
    except requests.exceptions.RequestException as e:
        print(f"Error fetching historical data for {coin_id}: {e}")
        return None

# --- Backtesting Logic ---
def run_backtest(data, short_window=50, long_window=200, initial_capital=100000, transaction_cost_pct=0.001):
    """
    Runs a moving average crossover backtest on the given data.
    """
    if data is None or data.empty:
        return None

    signals = pd.DataFrame(index=data.index)
    signals['price'] = data['price']
    signals['short_mavg'] = data['price'].rolling(window=short_window, min_periods=1, center=False).mean()
    signals['long_mavg'] = data['price'].rolling(window=long_window, min_periods=1, center=False).mean()
    signals['signal'] = 0.0
    signals.loc[signals.index[short_window:], 'signal'] = (signals['short_mavg'][short_window:] > signals['long_mavg'][short_window:]).astype(float)
    signals['positions'] = signals['signal'].diff()

    # --- Portfolio Management ---
    portfolio = pd.DataFrame(index=signals.index).fillna(0.0)
    portfolio['total'] = float(initial_capital)
    portfolio['holdings'] = 0.0
    portfolio['cash'] = float(initial_capital)
    portfolio['trades'] = 0

    for i in range(1, len(portfolio.index)):
        # Carry forward previous day's values
        portfolio.loc[portfolio.index[i], 'holdings'] = portfolio.loc[portfolio.index[i-1], 'holdings']
        portfolio.loc[portfolio.index[i], 'cash'] = portfolio.loc[portfolio.index[i-1], 'cash']

        # Check for trade signal
        if signals.loc[signals.index[i], 'positions'] == 1.0: # Buy signal
            # Buy with all available cash
            trade_value = portfolio.loc[portfolio.index[i], 'cash']
            cost = trade_value * transaction_cost_pct
            shares_to_buy = (trade_value - cost) / signals.loc[signals.index[i], 'price']
            portfolio.loc[portfolio.index[i], 'holdings'] += shares_to_buy * signals.loc[signals.index[i], 'price']
            portfolio.loc[portfolio.index[i], 'cash'] -= trade_value
            portfolio.loc[portfolio.index[i], 'trades'] = 1


        elif signals.loc[signals.index[i], 'positions'] == -1.0: # Sell signal
            # Sell all holdings
            trade_value = portfolio.loc[portfolio.index[i], 'holdings']
            cost = trade_value * transaction_cost_pct
            portfolio.loc[portfolio.index[i], 'cash'] += trade_value - cost
            portfolio.loc[portfolio.index[i], 'holdings'] = 0
            portfolio.loc[portfolio.index[i], 'trades'] = 1


        # Update total portfolio value
        portfolio.loc[portfolio.index[i], 'total'] = portfolio.loc[portfolio.index[i], 'cash'] + portfolio.loc[portfolio.index[i], 'holdings']

    return portfolio, signals


# --- Main Execution ---
if __name__ == "__main__":
    top_10_coins = get_top_10_coins()

    if top_10_coins:
        for coin in top_10_coins:
            print(f"--- Backtesting for {coin} ---")
            historical_data = get_historical_data(coin)
            if historical_data is not None:
                portfolio, signals = run_backtest(historical_data)
                if portfolio is not None:
                    print(f"Final portfolio value: ${portfolio['total'].iloc[-1]:.2f}")
                    # Simple performance metric
                    returns = portfolio['total'].pct_change().dropna()
                    sharpe_ratio = returns.mean() / returns.std() * (365**0.5) # Annualized Sharpe
                    print(f"Annualized Sharpe Ratio: {sharpe_ratio:.2f}")
                else:
                    print("Could not generate portfolio.")
            else:
                print(f"Could not fetch historical data for {coin}.")
            print("\n")
            time.sleep(15) # To avoid hitting API rate limits
    else:
        print("Could not retrieve top 10 coins.")
