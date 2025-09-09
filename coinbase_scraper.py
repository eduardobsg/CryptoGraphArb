import pandas as pd
import requests
import json
from tqdm import tqdm

def get_coinbase_pairs():
    """
    Returns all pairs from Coinbase.
    """
    url = "https://api.exchange.coinbase.com/products"
    r = requests.get(url)
    data = r.json()
    pairs = {}
    for product in data:
        base_asset = product['base_currency']
        quote_asset = product['quote_currency']
        if base_asset not in pairs:
            pairs[base_asset] = []
        pairs[base_asset].append(quote_asset)
    return pairs

def filter_connected_pairs(pairs):
    """
    Filters the pairs to keep only those with 3 or more connections.

    :param pairs: dict of pairs
    :type pairs: {str : str list}
    :return: 'connected' pairs, e.g {USDT:[BTC,ETH], ETH:[ADA, OMG]}
    :rtype: {str : str list} dict
    """
    return {k: v for k, v in pairs.items() if len(v) > 3}

def get_coinbase_tickers(pairs):
    """
    Downloads tickers for a given list of pairs.
    """
    tickers = []
    for base, quotes in tqdm(pairs.items()):
        for quote in quotes:
            product_id = f"{base}-{quote}"
            url = f"https://api.exchange.coinbase.com/products/{product_id}/ticker"
            try:
                r = requests.get(url)
                r.raise_for_status()  # Raise an exception for bad status codes
                ticker_data = r.json()
                ticker_data['product_id'] = product_id
                tickers.append(ticker_data)
            except requests.exceptions.HTTPError as err:
                # It's common for some pairs to not have a ticker, so we just ignore these errors.
                pass
    return tickers


def create_adj_matrix(tickers, outfile="snapshot.csv"):
    """
    Given a list of tickers, create an adjacency matrix and populate it
    with snapshot data, processing bids and asks appropriately.
    The resulting adjacency matrix is a pandas df.

    e.g col BTC row ETH is how much ETH you get for 1 BTC
    e.g col ETH row BTC is how much BTC you get for 1 ETH

    :param tickers: list of tickers from Coinbase API
    :type tickers: list
    :param outfile: name of output adjacency matrix file
    :type outfile: str
    """
    all_currencies = set()
    for ticker in tickers:
        base, quote = ticker['product_id'].split('-')
        all_currencies.add(base)
        all_currencies.add(quote)

    df = pd.DataFrame(columns=list(all_currencies), index=list(all_currencies))

    for ticker in tickers:
        base, quote = ticker['product_id'].split('-')

        bid_price = float(ticker['bid'])
        ask_price = float(ticker['ask'])

        if ask_price > 0:
            df.loc[quote, base] = bid_price
            df.loc[base, quote] = 1 / ask_price

    df.to_csv(outfile)


if __name__ == "__main__":
    all_pairs = get_coinbase_pairs()
    connected = filter_connected_pairs(all_pairs)
    print("Downloading snapshot...")
    tickers = get_coinbase_tickers(connected)
    print("Download finished. Creating adjacency matrix..")
    create_adj_matrix(tickers)
