"""
Utility functions for web scraping
"""
import logging
import time
import random
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from config import LOGS_DIR, USER_AGENT, REQUEST_DELAY

def setup_logging(script_name: str) -> logging.Logger:
    """Setup logging for the script"""
    log_file = LOGS_DIR / f"{script_name}.log"
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger(script_name)

def setup_selenium_driver(headless: bool = True) -> webdriver.Chrome:
    """Setup Chrome driver with optimal settings"""
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument("--headless")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument(f"--user-agent={USER_AGENT}")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    
    # Execute script to remove webdriver property
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def random_delay(base_delay: float = REQUEST_DELAY) -> None:
    """Add random delay to avoid being detected as bot"""
    delay = base_delay + random.uniform(0.5, 2.0)
    time.sleep(delay)

def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    return " ".join(text.strip().split())

def safe_get_text(element, default: str = "") -> str:
    """Safely get text from element"""
    try:
        return clean_text(element.text) if element else default
    except Exception:
        return default

def safe_get_attribute(element, attribute: str, default: str = "") -> str:
    """Safely get attribute from element"""
    try:
        return element.get_attribute(attribute) if element else default
    except Exception:
        return default