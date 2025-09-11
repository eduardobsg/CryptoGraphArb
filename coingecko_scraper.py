import requests
import json

def get_coingecko_coins():
    """
    Returns all coins from CoinGecko.
    """
    url = "https://api.coingecko.com/api/v3/coins/list"
    try:
        r = requests.get(url)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching coins from CoinGecko: {e}")
        return None

if __name__ == "__main__":
    coins = get_coingecko_coins()
    if coins:
        print(json.dumps(coins[:10], indent=2))
