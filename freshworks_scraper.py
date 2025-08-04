"""
Freshworks Partners Scraper
Extracts service partners from Freshworks partner directory
"""
import pandas as pd
import time
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from tqdm import tqdm
from utils import setup_logging, setup_selenium_driver, random_delay, safe_get_text, safe_get_attribute
from config import DATA_DIR, WEBSITES, SELENIUM_TIMEOUT

def scrape_freshworks_partners():
    """Scrape Freshworks service partners"""
    logger = setup_logging("freshworks_scraper")
    logger.info("Starting Freshworks partners scraping")
    
    driver = setup_selenium_driver(headless=False)  # Set to False to see what's happening
    partners = []
    
    try:
        # Navigate to the page
        url = WEBSITES["freshworks"]["url"]
        logger.info(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for page to load
        wait = WebDriverWait(driver, SELENIUM_TIMEOUT)
        
        # Look for service partners filter/button
        logger.info("Looking for service partners filter")
        try:
            # Try to find and click service partners filter
            service_partners_button = wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Service') or contains(text(), 'Services')]"))
            )
            driver.execute_script("arguments[0].click();", service_partners_button)
            logger.info("Clicked service partners filter")
            random_delay(2)
        except TimeoutException:
            # Try alternative selectors
            try:
                service_filter = driver.find_element(By.XPATH, "//span[contains(text(), 'Service')]/..")
                driver.execute_script("arguments[0].click();", service_filter)
                logger.info("Clicked service filter (alternative)")
                random_delay(2)
            except NoSuchElementException:
                logger.warning("Could not find service partners filter, proceeding with all partners")
        
        # Wait for results to load
        random_delay(3)
        
        # Find partner cards/listings
        partner_selectors = [
            "//div[contains(@class, 'partner')]",
            "//div[contains(@class, 'card')]",
            "//div[contains(@class, 'listing')]",
            "//article",
            "//li[contains(@class, 'partner')]"
        ]
        
        partner_elements = []
        for selector in partner_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements:
                    partner_elements = elements
                    logger.info(f"Found {len(elements)} partner elements using selector: {selector}")
                    break
            except Exception as e:
                continue
        
        if not partner_elements:
            logger.warning("No partner elements found, trying to find any clickable elements")
            # Fallback: look for any elements that might contain partner info
            partner_elements = driver.find_elements(By.XPATH, "//div[contains(@class, 'col') or contains(@class, 'item')]")
        
        logger.info(f"Processing {len(partner_elements)} potential partner elements")
        
        for i, element in enumerate(tqdm(partner_elements[:50], desc="Extracting partners")):  # Limit to first 50
            try:
                partner_data = extract_partner_info(element, driver, logger)
                if partner_data and partner_data.get('name'):
                    partners.append(partner_data)
                    logger.debug(f"Extracted partner: {partner_data.get('name')}")
                
                if i % 10 == 0:  # Add delay every 10 partners
                    random_delay(1)
                    
            except Exception as e:
                logger.error(f"Error processing partner element {i}: {e}")
                continue
    
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
    
    finally:
        driver.quit()
    
    # Save to CSV
    if partners:
        df = pd.DataFrame(partners)
        output_file = DATA_DIR / WEBSITES["freshworks"]["output_file"]
        df.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"Saved {len(partners)} partners to {output_file}")
    else:
        logger.warning("No partners found to save")
    
    return partners

def extract_partner_info(element, driver, logger):
    """Extract partner information from element"""
    try:
        # Try different selectors for partner name
        name_selectors = [
            ".//h1", ".//h2", ".//h3", ".//h4", ".//h5", ".//h6",
            ".//*[contains(@class, 'name')]",
            ".//*[contains(@class, 'title')]",
            ".//*[contains(@class, 'company')]",
            ".//a[contains(@class, 'partner')]",
            ".//strong", ".//b"
        ]
        
        name = ""
        for selector in name_selectors:
            try:
                name_element = element.find_element(By.XPATH, selector)
                name = safe_get_text(name_element)
                if name and len(name) > 2:
                    break
            except:
                continue
        
        # Try different selectors for description
        description_selectors = [
            ".//*[contains(@class, 'description')]",
            ".//*[contains(@class, 'summary')]",
            ".//p",
            ".//*[contains(@class, 'content')]"
        ]
        
        description = ""
        for selector in description_selectors:
            try:
                desc_element = element.find_element(By.XPATH, selector)
                description = safe_get_text(desc_element)
                if description and len(description) > 10:
                    break
            except:
                continue
        
        # Try to find website/link
        website = ""
        try:
            link_element = element.find_element(By.XPATH, ".//a[@href]")
            website = safe_get_attribute(link_element, "href")
        except:
            pass
        
        # Try to find location/region
        location_selectors = [
            ".//*[contains(@class, 'location')]",
            ".//*[contains(@class, 'region')]",
            ".//*[contains(@class, 'country')]",
            ".//*[contains(text(), 'Location')]/../following-sibling::*",
            ".//*[contains(text(), 'Region')]/../following-sibling::*"
        ]
        
        location = ""
        for selector in location_selectors:
            try:
                loc_element = element.find_element(By.XPATH, selector)
                location = safe_get_text(loc_element)
                if location:
                    break
            except:
                continue
        
        # Only return if we have at least a name
        if name:
            return {
                'name': name,
                'description': description,
                'website': website,
                'location': location,
                'source': 'Freshworks'
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting partner info: {e}")
        return None

if __name__ == "__main__":
    partners = scrape_freshworks_partners()
    print(f"Scraped {len(partners)} Freshworks partners")