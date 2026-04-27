import requests
import time
import csv
import os
import json
import argparse
from datetime import datetime
from typing import Dict, List, Optional
import matplotlib.pyplot as plt

class CryptoTracker:
    """Track crypto prices with alerts, history, and plotting."""

    def __init__(self, coins: List[str] = ["bitcoin", "ethereum"],
                 currencies: List[str] = ["usd", "eur", "inr"],
                 history_file: str = "price_history.csv",
                 config_file: str = "tracker_config.json"):
        self.base_url = "https://api.coingecko.com/api/v3"
        self.coins = coins
        self.currencies = currencies
        self.history_file = history_file
        self.config_file = config_file
        self.session = requests.Session()
        self.alerts = self._load_config()
        self._init_csv()

    def _load_config(self) -> Dict:
        """Load alert thresholds from config file."""
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except:
                pass
        return {"bitcoin": {}, "ethereum": {}}

    def _save_config(self) -> None:
        """Save alert config to disk."""
        with open(self.config_file, 'w') as f:
            json.dump(self.alerts, f, indent=2)

    def _init_csv(self) -> None:
        """Create CSV header if file doesn't exist."""
        if not os.path.exists(self.history_file):
            with open(self.history_file, 'w', newline='') as f:
                writer = csv.writer(f)
                header = ["timestamp", "coin"] + [f"{c}_price" for c in self.currencies]
                header += [f"{c}_change_24h" for c in self.currencies]
                writer.writerow(header)

    def get_prices(self) -> Optional[Dict]:
        """Fetch current prices with market data for all coins."""
        endpoint = f"{self.base_url}/simple/price"
        params = {
            "ids": ",".join(self.coins),
            "vs_currencies": ",".join(self.currencies),
            "include_market_cap": "true",
            "include_24hr_vol": "true",
            "include_24hr_change": "true",
            "include_last_updated_at": "true"
        }
        try:
            r = self.session.get(endpoint, params=params, timeout=10)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            print(f"API error: {e}")
            return None

    def get_detailed(self, coin_id: str) -> Optional[Dict]:
        """Get detailed data including 7d sparkline for one coin."""
        endpoint = f"{self.base_url}/coins/{coin_id}"
        params = {
            "localization": "false",
            "tickers": "false",
            "community_data": "false",
            "developer_data": "false",
            "sparkline": "true"
        }
        try:
            r = self.session.get(endpoint, params=params, timeout=10)
            r.raise_for_status()
            data = r.json()
            return {
                "name": data["name"],
                "symbol": data["symbol"].upper(),
                "price_usd": data["market_data"]["current_price"]["usd"],
                "market_cap": data["market_data"]["market_cap"]["usd"],
                "rank": data["market_cap_rank"],
                "ath": data["market_data"]["ath"]["usd"],
                "ath_date": data["market_data"]["ath_date"]["usd"][:10],
                "atl": data["market_data"]["atl"]["usd"],
                "circulating": data["market_data"]["circulating_supply"],
                "total_supply": data["market_data"]["total_supply"],
                "sparkline_7d": data["market_data"]["sparkline_7d"]["price"]
            }
        except requests.RequestException as e:
            print(f"Error fetching {coin_id}: {e}")
            return None

    def save_history(self, data: Dict) -> None:
        """Append current prices to CSV history file."""
        timestamp = datetime.now().isoformat()
        with open(self.history_file, 'a', newline='') as f:
            writer = csv.writer(f)
            for coin in self.coins:
                if coin not in data:
                    continue
                row = [timestamp, coin]
                row += [data[coin].get(c, "") for c in self.currencies]
                row += [data[coin].get(f"{c}_24h_change", "") for c in self.currencies]
                writer.writerow(row)

    def check_alerts(self, data: Dict) -> List[str]:
        """Check if any alert thresholds were crossed."""
        triggered = []
        for coin in self.coins:
            if coin not in data or coin not in self.alerts:
                continue
            price = data[coin].get("usd", 0)
            cfg = self.alerts[coin]
            if "above" in cfg and price > cfg["above"]:
                msg = f"ALERT: {coin.upper()} ${price:,.2f} > ${cfg['above']:,.2f}"
                triggered.append(msg)
                print(msg)
            if "below" in cfg and price < cfg["below"]:
                msg = f"ALERT: {coin.upper()} ${price:,.2f} < ${cfg['below']:,.2f}"
                triggered.append(msg)
                print(msg)
        return triggered

    def set_alert(self, coin: str, above: Optional[float] = None,
                  below: Optional[float] = None) -> None:
        """Set price alert thresholds for a coin."""
        if coin not in self.coins:
            print(f"Coin {coin} not tracked. Add to coins list first.")
            return
        if coin not in self.alerts:
            self.alerts[coin] = {}
        if above is not None:
            self.alerts[coin]["above"] = above
        if below is not None:
            self.alerts[coin]["below"] = below
        self._save_config()
        print(f"Alerts set for {coin}: {self.alerts[coin]}")

    def plot_sparkline(self, coin_id: str) -> None:
        """Plot 7-day price sparkline using matplotlib."""
        data = self.get_detailed(coin_id)
        if not data or not data["sparkline_7d"]:
            print(f"No sparkline data for {coin_id}")
            return
        prices = data["sparkline_7d"]
        plt.figure(figsize=(10, 4))
        plt.plot(prices, linewidth=2)
        plt.title(f"{data['name']} ({data['symbol']}) - 7 Day Price")
        plt.xlabel("Hours")
        plt.ylabel("USD")
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        fname = f"{coin_id}_7d.png"
        plt.savefig(fname)
        plt.close()
        print(f"Saved chart: {fname}")

    def print_summary(self, data: Dict) -> None:
        """Pretty print current prices and changes."""
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"\n=== Crypto Prices {ts} ===")
        for coin in self.coins:
            if coin not in data:
                continue
            d = data[coin]
            usd = d.get("usd", 0)
            change = d.get("usd_24h_change", 0)
            mcap = d.get("usd_market_cap", 0)
            print(f"{coin.upper():<10} ${usd:>12,.2f} {change:>+7.2f}% 24h MCap: ${mcap/1e9:.1f}B")
        print("=" * 50)

    def track_live(self, interval: int = 60, save: bool = True) -> None:
        """Live tracking loop. Ctrl+C to stop."""
        print(f"Tracking {', '.join(self.coins)}. Interval: {interval}s. Ctrl+C to stop.")
        try:
            while True:
                data = self.get_prices()
                if data:
                    self.print_summary(data)
                    self.check_alerts(data)
                    if save:
                        self.save_history(data)
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nStopped tracking.")

    def get_trending(self) -> Optional[List[Dict]]:
        """Fetch trending coins from CoinGecko."""
        endpoint = f"{self.base_url}/search/trending"
        try:
            r = self.session.get(endpoint, timeout=10)
            r.raise_for_status()
            return r.json()["coins"]
        except requests.RequestException as e:
            print(f"Error: {e}")
            return None

def main():
    parser = argparse.ArgumentParser(description="Crypto Price Tracker")
    parser.add_argument("--live", action="store_true", help="Live tracking mode")
    parser.add_argument("--interval", type=int, default=60, help="Seconds between updates")
    parser.add_argument("--plot", type=str, help="Plot 7d chart for coin ID")
    parser.add_argument("--alert", nargs=3, metavar=("COIN", "ABOVE", "BELOW"))
    args = parser.parse_args()

    tracker = CryptoTracker()

    if args.alert:
        coin, above, below = args.alert
        tracker.set_alert(coin, float(above) if above!= "0" else None,
                         float(below) if below!= "0" else None)
    elif args.plot:
        tracker.plot_sparkline(args.plot)
    elif args.live:
        tracker.track_live(interval=args.interval)
    else:
        data = tracker.get_prices()
        if data:
            tracker.print_summary(data)
            tracker.save_history(data)

if __name__ == "__main__":
    main()