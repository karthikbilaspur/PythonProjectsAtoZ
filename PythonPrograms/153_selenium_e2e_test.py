"""
153_selenium_e2e_test.py
E2E browser automation + testing with Selenium
Run: python 153_selenium_e2e_test.py
Requires: pip install selenium webdriver-manager pytest
"""
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service as ChromeService
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
import pytest

# ==================== DRIVER SETUP ====================
def get_driver(headless: bool = True) -> webdriver.Chrome:
    """Create Chrome driver with webdriver-manager. No manual chromedriver.exe needed."""
    options = Options()
    if headless:
        options.add_argument("--headless=new") # new headless mode
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    
    service = ChromeService(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    driver.implicitly_wait(0) # We use explicit waits instead
    return driver

# ==================== PAGE OBJECT PATTERN ====================
class GooglePage:
    """Page Object: encapsulate selectors + actions for Google homepage"""
    URL = "https://www.google.com"
    
    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
    
    def load(self) -> "GooglePage":
        self.driver.get(self.URL)
        # Handle consent popup if it appears
        try:
            accept_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[.//div[contains(text(), 'Accept all')]]"))
            )
            accept_btn.click()
        except:
            pass # No popup, continue
        return self
    
    def search(self, query: str) -> "GoogleResultsPage":
        search_box = self.wait.until(
            EC.element_to_be_clickable((By.NAME, "q"))
        )
        search_box.clear()
        search_box.send_keys(query)
        search_box.send_keys(Keys.RETURN)
        return GoogleResultsPage(self.driver)

class GoogleResultsPage:
    def __init__(self, driver: webdriver.Chrome):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)
    
    def get_result_stats(self) -> str:
        """Get 'About X results' text"""
        stats = self.wait.until(
            EC.visibility_of_element_located((By.ID, "result-stats"))
        )
        return stats.text
    
    def get_first_result_title(self) -> str:
        first_link = self.wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "h3"))
        )
        return first_link.text
    
    def click_first_result(self) -> None:
        first_link = self.wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "h3"))
        )
        first_link.click()

# ==================== PYTEST TESTS ====================
@pytest.fixture(scope="function")
def driver():
    """Pytest fixture: fresh browser per test"""
    drv = get_driver(headless=True) # Set False to watch it run
    yield drv
    drv.quit() # Always close browser after test

def test_google_search_returns_results(driver):
    """E2E test: search Google and verify results appear"""
    page = GooglePage(driver).load()
    results = page.search("selenium python")
    
    stats_text = results.get_result_stats()
    assert "results" in stats_text.lower()
    assert results.get_first_result_title() != ""

def test_google_search_specific_site(driver):
    """E2E test: search for site and verify it appears"""
    page = GooglePage(driver).load()
    results = page.search("site:pypi.org selenium")
    
    title = results.get_first_result_title()
    assert "selenium" in title.lower()
    assert "pypi" in driver.current_url or "pypi" in driver.page_source.lower()

# ==================== STANDALONE SCRIPT MODE ====================
def demo_automation():
    """Run without pytest to see browser automation in action"""
    print("Running Selenium demo with visible browser...")
    driver = get_driver(headless=False)
    try:
        page = GooglePage(driver).load()
        print("Loaded Google")
        time.sleep(1)
        
        results = page.search("selenium webdriver")
        print("Searched for 'selenium webdriver'")
        time.sleep(1)
        
        print(f"Stats: {results.get_result_stats()}")
        print(f"First result: {results.get_first_result_title()}")
        time.sleep(2)
        
    finally:
        driver.quit()
        print("Browser closed")

if __name__ == "__main__":
    # Run as script: python 153_selenium_e2e_test.py
    demo_automation()
    
    # To run tests: pytest 153_selenium_e2e_test.py -v -s
    # -s shows print statements, -v verbose