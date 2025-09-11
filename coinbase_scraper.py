import requests
import json

def get_coinbase_products():
    """
    Fetches all trading products from the Coinbase API.
    """
    url = "https://api.exchange.coinbase.com/products"
    try:
        r = requests.get(url)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.RequestException as e:
        print(f"Error fetching products from Coinbase: {e}")
        return None

if __name__ == "__main__":
    products = get_coinbase_products()
    if products:
        for product in products:
            if product['id'].endswith('-USD'):
                print(product['id'])
