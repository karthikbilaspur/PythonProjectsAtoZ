import requests
from bs4 import BeautifulSoup
import pandas as pd
import schedule
import time
import logging
from datetime import datetime
import os
from pathlib import Path

# === CONFIGURE THESE ===
TARGET_URL = "https://example.com/products"  # Replace with your target site
OUTPUT_DIR = "scraped_data"
CSV_FILENAME = "daily_scrape.csv"
SCRAPE_TIME = "09:00"  # 24h format, runs daily at 9am local time
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}
# =======================

Path(OUTPUT_DIR).mkdir(exist_ok=True)
OUTPUT_PATH = os.path.join(OUTPUT_DIR, CSV_FILENAME)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(OUTPUT_DIR, "scraper.log")),
        logging.StreamHandler()
    ]
)

def scrape_site():
    """Scrape target site and append data to CSV with timestamp"""
    try:
        logging.info(f"Starting scrape of {TARGET_URL}")
        response = requests.get(TARGET_URL, headers=HEADERS, timeout=15)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # === CUSTOMIZE THIS SELECTOR SECTION ===
        # Example: scraping product names + prices. Update selectors for your site.
        items = []
        for product in soup.select(".product-item"):  # Change this CSS selector
            name_elem = product.select_one(".product-name")  # Change
            price_elem = product.select_one(".price")        # Change
            
            name = name_elem.get_text(strip=True) if name_elem else "N/A"
            price = price_elem.get_text(strip=True) if price_elem else "N/A"
            
            items.append({
                "scraped_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "name": name,
                "price": price
            })
        # ========================================
        
        if not items:
            logging.warning("No items found. Check your CSS selectors.")
            return
            
        df_new = pd.DataFrame(items)
        
        # Append to existing CSV or create new one
        if os.path.exists(OUTPUT_PATH):
            df_new.to_csv(OUTPUT_PATH, mode='a', header=False, index=False)
            logging.info(f"Appended {len(items)} rows to {OUTPUT_PATH}")
        else:
            df_new.to_csv(OUTPUT_PATH, mode='w', header=True, index=False)
            logging.info(f"Created {OUTPUT_PATH} with {len(items)} rows")
            
    except requests.RequestException as e:
        logging.error(f"Network error: {e}")
    except Exception as e:
        logging.error(f"Scraping failed: {e}")

def run_scheduler():
    """Set up daily schedule and keep running"""
    schedule.every().day.at(SCRAPE_TIME).do(scrape_site)
    logging.info(f"Scheduler started. Will scrape daily at {SCRAPE_TIME}")
    logging.info(f"Output: {OUTPUT_PATH}")
    logging.info("Press Ctrl+C to stop")
    
    # Run once immediately on start, then follow schedule
    scrape_site()
    
    while True:
        schedule.run_pending()
        time.sleep(60)

if __name__ == "__main__":
    run_scheduler()