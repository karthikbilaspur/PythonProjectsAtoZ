#!/usr/bin/env python3
"""
Currency Converter - Live exchange rates using ExchangeRate-API
Run: python currency_converter.py
Set EXCHANGE_API_KEY env var or edit API_KEY below
"""

import requests
import json
import os
import sys
import datetime
from typing import Dict, Any, Optional, Tuple
from pathlib import Path

# Config
API_KEY = os.getenv("EXCHANGE_API_KEY", "YOUR_API_KEY_HERE")
BASE_URL = "https://v6.exchangerate-api.com/v6"
CACHE_FILE = Path.home() / ".currency_cache.json"
CACHE_DURATION = 3600 # 1 hour cache in seconds

# Common currencies for quick menu
POPULAR_CURRENCIES = {
    "USD": "US Dollar",
    "EUR": "Euro",
    "GBP": "British Pound",
    "INR": "Indian Rupee",
    "JPY": "Japanese Yen",
    "AUD": "Australian Dollar",
    "CAD": "Canadian Dollar",
    "CHF": "Swiss Franc",
    "CNY": "Chinese Yuan",
    "SGD": "Singapore Dollar"
}

class CurrencyAPIError(Exception):
    """Custom exception for API errors"""
    pass

def check_api_key() -> bool:
    """Validate that API key is set"""
    if API_KEY == "YOUR_API_KEY_HERE" or not API_KEY:
        print("Error: ExchangeRate-API key not set.")
        print("Set EXCHANGE_API_KEY env variable or edit API_KEY in the script.")
        print("Get a free key at: https://www.exchangerate-api.com")
        return False
    return True

def load_cache() -> Dict[str, Any]:
    """Load cached rates from file"""
    if not CACHE_FILE.exists():
        return {}
    try:
        with open(CACHE_FILE, 'r') as f:
            data = json.load(f)
        # Check if cache is expired
        if datetime.datetime.now().timestamp() - data.get("timestamp", 0) > CACHE_DURATION:
            return {}
        return data
    except (json.JSONDecodeError, IOError):
        return {}

def save_cache(base: str, rates: Dict[str, float], timestamp: float) -> None:
    """Save rates to cache file"""
    try:
        cache_data = {
            "base": base,
            "rates": rates,
            "timestamp": timestamp,
            "date": datetime.datetime.fromtimestamp(timestamp).isoformat()
        }
        with open(CACHE_FILE, 'w') as f:
            json.dump(cache_data, f)
    except IOError:
        pass # Fail silently if we can't write cache

def make_request(endpoint: str, params: Optional[Dict] = None) -> Dict[str, Any]:
    """Make HTTP request to ExchangeRate API with error handling"""
    url = f"{BASE_URL}/{API_KEY}/{endpoint}"
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        if data.get("result") == "error":
            error_type = data.get("error-type", "unknown")
            if error_type == "invalid-key":
                raise CurrencyAPIError("Invalid API key. Check your ExchangeRate-API key.")
            elif error_type == "quota-reached":
                raise CurrencyAPIError("API quota exceeded. Try again later.")
            elif error_type == "unsupported-code":
                raise CurrencyAPIError("Unsupported currency code.")
            else:
                raise CurrencyAPIError(f"API Error: {error_type}")
        return data

    except requests.exceptions.HTTPError as e:
        raise CurrencyAPIError(f"HTTP Error {response.status_code}: {e}") from e
    except requests.exceptions.ConnectionError:
        raise CurrencyAPIError("Connection error. Check your internet connection.")
    except requests.exceptions.Timeout:
        raise CurrencyAPIError("Request timed out. Try again later.")
    except requests.exceptions.RequestException as e:
        raise CurrencyAPIError(f"Request failed: {e}")
    except json.JSONDecodeError:
        raise CurrencyAPIError("Failed to parse API response.")

def get_latest_rates(base: str = "USD") -> Tuple[Dict[str, float], str]:
    """Fetch latest rates for base currency. Uses cache if available"""
    base = base.upper()

    # Try cache first
    cache = load_cache()
    if cache.get("base") == base and "rates" in cache:
        return cache["rates"], cache["date"]

    # Fetch from API
    data = make_request(f"latest/{base}")
    rates = data["conversion_rates"]
    timestamp = datetime.datetime.now().timestamp()

    save_cache(base, rates, timestamp)
    date_str = datetime.datetime.fromtimestamp(timestamp).isoformat()
    return rates, date_str

def get_supported_codes() -> Dict[str, str]:
    """Get all supported currency codes and names"""
    data = make_request("codes")
    return {code: name for code, name in data["supported_codes"]}

def convert_amount(amount: float, from_curr: str, to_curr: str) -> Dict[str, Any]:
    """Convert amount between two currencies using pair endpoint"""
    from_curr = from_curr.upper()
    to_curr = to_curr.upper()

    data = make_request(f"pair/{from_curr}/{to_curr}/{amount}")
    return {
        "from": from_curr,
        "to": to_curr,
        "amount": amount,
        "result": data["conversion_result"],
        "rate": data["conversion_rate"],
        "updated": data["time_last_update_utc"]
    }

def format_currency(amount: float, currency: str) -> str:
    """Format amount with proper decimals and symbol"""
    # Most currencies use 2 decimals, some use 0 like JPY
    zero_decimal = {"JPY", "KRW", "VND", "CLP", "ISK"}
    decimals = 0 if currency in zero_decimal else 2
    return f"{amount:,.{decimals}f} {currency}"

def display_popular_rates(base: str, rates: Dict[str, float], date: str) -> None:
    """Show table of popular currency rates"""
    print("\n" + "=" * 70)
    print(f"Live Exchange Rates - Base: {base}")
    print(f"Last updated: {date}")
    print("=" * 70)

    for code, name in POPULAR_CURRENCIES.items():
        if code == base:
            continue
        if code in rates:
            rate = rates[code]
            print(f"1 {base:<3} = {rate:>12,.4f} {code:<3} | {name}")
    print("=" * 70 + "\n")

def display_conversion(result: Dict[str, Any]) -> None:
    """Pretty print conversion result"""
    from_amt = format_currency(result["amount"], result["from"])
    to_amt = format_currency(result["result"], result["to"])

    print("\n" + "=" * 60)
    print("Conversion Result")
    print("=" * 60)
    print(f"{from_amt} = {to_amt}")
    print(f"Rate: 1 {result['from']} = {result['rate']:.6f} {result['to']}")
    print(f"Updated: {result['updated']}")
    print("=" * 60 + "\n")

def list_all_currencies() -> None:
    """Display all supported currencies"""
    try:
        codes = get_supported_codes()
        print("\n" + "=" * 70)
        print(f"Supported Currencies ({len(codes)} total)")
        print("=" * 70)

        # Print in 3 columns
        items = sorted(codes.items())
        for i in range(0, len(items), 3):
            row = items[i:i+3]
            line = ""
            for code, name in row:
                line += f"{code:<4} {name[:18]:<20} "
            print(line)
        print("=" * 70 + "\n")
    except CurrencyAPIError as e:
        print(f"\nError: {e}\n")

def run_cli() -> None:
    """Main CLI loop"""
    if not check_api_key():
        sys.exit(1)

    print("Currency Converter - Live Rates via ExchangeRate-API")

    while True:
        print("\nOptions:")
        print("1. Quick convert")
        print("2. Show popular rates for base currency")
        print("3. List all supported currencies")
        print("4. Clear cache")
        print("5. Exit")
        choice = input("\nSelect option [1-5]: ").strip()

        if choice == "5":
            print("Goodbye!")
            break

        if choice == "4":
            if CACHE_FILE.exists():
                CACHE_FILE.unlink()
                print("Cache cleared.")
            else:
                print("No cache to clear.")
            continue

        if choice == "3":
            list_all_currencies()
            continue

        if choice == "2":
            base = input("Enter base currency code [USD]: ").strip().upper() or "USD"
            try:
                rates, date = get_latest_rates(base)
                display_popular_rates(base, rates, date)
            except CurrencyAPIError as e:
                print(f"\nError: {e}\n")
            continue

        if choice == "1":
            try:
                from_curr = input("From currency [USD]: ").strip().upper() or "USD"
                to_curr = input("To currency [EUR]: ").strip().upper() or "EUR"
                amount_str = input("Amount: ").strip()
                amount = float(amount_str)

                if amount <= 0:
                    print("Amount must be positive.")
                    continue

                result = convert_amount(amount, from_curr, to_curr)
                display_conversion(result)

            except ValueError:
                print("Invalid amount. Enter a number.")
            except CurrencyAPIError as e:
                print(f"\nError: {e}\n")
            except KeyboardInterrupt:
                print("\nOperation cancelled.")
            except Exception as e:
                print(f"\nUnexpected error: {e}\n")
            continue

        print("Invalid choice. Try again.")

if __name__ == "__main__":
    run_cli()