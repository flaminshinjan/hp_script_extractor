"""
Zendesk Partners Scraper
Extracts partners from Zendesk marketplace with Data Migration services in North America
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

def scrape_zendesk_partners():
    """Scrape Zendesk marketplace partners"""
    logger = setup_logging("zendesk_scraper")
    logger.info("Starting Zendesk partners scraping")
    
    driver = setup_selenium_driver(headless=False)
    partners = []
    
    try:
        # Navigate to the page
        url = WEBSITES["zendesk"]["url"]
        logger.info(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for page to load
        wait = WebDriverWait(driver, SELENIUM_TIMEOUT)
        random_delay(3)
        
        # Handle cookie consent if present
        try:
            cookie_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Accept') or contains(text(), 'consent')]")
            driver.execute_script("arguments[0].click();", cookie_button)
            random_delay(1)
        except:
            pass
        
        # Look for partner cards
        partner_selectors = [
            "//div[contains(@class, 'partner-card')]",
            "//div[contains(@class, 'marketplace-card')]",
            "//div[contains(@class, 'listing')]",
            "//article[contains(@class, 'partner')]",
            "//div[contains(@data-testid, 'partner')]",
            "//div[contains(@class, 'grid-item')]",
            "//li[contains(@class, 'partner')]"
        ]
        
        partner_elements = []
        for selector in partner_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements and len(elements) > 5:  # Should have multiple partners
                    partner_elements = elements
                    logger.info(f"Found {len(elements)} partner elements using selector: {selector}")
                    break
            except Exception:
                continue
        
        # If no specific partner elements found, try more generic selectors
        if not partner_elements:
            generic_selectors = [
                "//div[contains(@class, 'col')]//div[contains(@class, 'card')]",
                "//div[contains(@class, 'row')]//div[contains(@class, 'item')]",
                "//section//div[contains(@class, 'partner')]"
            ]
            
            for selector in generic_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    if elements:
                        partner_elements = elements
                        logger.info(f"Found {len(elements)} elements using generic selector: {selector}")
                        break
                except Exception:
                    continue
        
        # Load more partners if pagination exists
        try:
            load_more_attempts = 0
            while load_more_attempts < 5:  # Try to load more up to 5 times
                load_more_selectors = [
                    "//button[contains(text(), 'Load more')]",
                    "//button[contains(text(), 'Show more')]",
                    "//a[contains(text(), 'More')]",
                    "//button[contains(@class, 'load-more')]"
                ]
                
                load_more_clicked = False
                for selector in load_more_selectors:
                    try:
                        load_more_btn = driver.find_element(By.XPATH, selector)
                        if load_more_btn.is_displayed() and load_more_btn.is_enabled():
                            driver.execute_script("arguments[0].click();", load_more_btn)
                            logger.info("Clicked load more button")
                            random_delay(3)
                            load_more_clicked = True
                            break
                    except:
                        continue
                
                if not load_more_clicked:
                    break
                    
                load_more_attempts += 1
                
                # Re-find partner elements after loading more
                for selector in partner_selectors:
                    try:
                        new_elements = driver.find_elements(By.XPATH, selector)
                        if new_elements and len(new_elements) > len(partner_elements):
                            partner_elements = new_elements
                            logger.info(f"Found {len(new_elements)} partner elements after loading more")
                            break
                    except Exception:
                        continue
                        
        except Exception as e:
            logger.info(f"No load more functionality or error: {e}")
        
        logger.info(f"Processing {len(partner_elements)} partner elements")
        
        for i, element in enumerate(tqdm(partner_elements, desc="Extracting partners")):
            try:
                partner_data = extract_zendesk_partner_info(element, driver, logger)
                if partner_data and partner_data.get('name'):
                    partners.append(partner_data)
                    logger.debug(f"Extracted partner: {partner_data.get('name')}")
                
                if i % 10 == 0:  # Add delay every 10 partners
                    random_delay(0.5)
                    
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
        df = df.drop_duplicates(subset=['name'])  # Remove duplicates
        output_file = DATA_DIR / WEBSITES["zendesk"]["output_file"]
        df.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"Saved {len(df)} unique partners to {output_file}")
    else:
        logger.warning("No partners found to save")
    
    return partners

def extract_zendesk_partner_info(element, driver, logger):
    """Extract partner information from Zendesk element"""
    try:
        # Partner name selectors
        name_selectors = [
            ".//h1", ".//h2", ".//h3", ".//h4",
            ".//*[contains(@class, 'name')]",
            ".//*[contains(@class, 'title')]",
            ".//*[contains(@class, 'company')]",
            ".//*[contains(@class, 'partner-name')]",
            ".//a[contains(@class, 'partner')]//text()[normalize-space()]",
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
        
        # Description selectors
        description_selectors = [
            ".//*[contains(@class, 'description')]",
            ".//*[contains(@class, 'summary')]",
            ".//*[contains(@class, 'excerpt')]",
            ".//p[not(contains(@class, 'meta'))]",
            ".//*[contains(@class, 'content')]",
            ".//*[contains(@class, 'partner-description')]"
        ]
        
        description = ""
        for selector in description_selectors:
            try:
                desc_element = element.find_element(By.XPATH, selector)
                desc_text = safe_get_text(desc_element)
                if desc_text and len(desc_text) > 20:
                    description = desc_text
                    break
            except:
                continue
        
        # Website/link
        website = ""
        try:
            link_selectors = [
                ".//a[contains(@href, 'http')]",
                ".//a[contains(@class, 'website')]",
                ".//a[contains(@class, 'partner-link')]"
            ]
            
            for selector in link_selectors:
                try:
                    link_element = element.find_element(By.XPATH, selector)
                    href = safe_get_attribute(link_element, "href")
                    if href and not href.startswith('#') and 'zendesk.com' not in href:
                        website = href
                        break
                except:
                    continue
        except:
            pass
        
        # Location/region
        location_selectors = [
            ".//*[contains(@class, 'location')]",
            ".//*[contains(@class, 'region')]",
            ".//*[contains(@class, 'country')]",
            ".//*[contains(@class, 'geography')]",
            ".//*[contains(text(), 'Location')]/../following-sibling::*",
            ".//*[contains(text(), 'Region')]/../following-sibling::*"
        ]
        
        location = ""
        for selector in location_selectors:
            try:
                loc_element = element.find_element(By.XPATH, selector)
                location = safe_get_text(loc_element)
                if location and len(location) > 2:
                    break
            except:
                continue
        
        # Services offered
        services_selectors = [
            ".//*[contains(@class, 'services')]",
            ".//*[contains(@class, 'specialties')]",
            ".//*[contains(@class, 'expertise')]",
            ".//*[contains(@class, 'tags')]"
        ]
        
        services = ""
        for selector in services_selectors:
            try:
                services_element = element.find_element(By.XPATH, selector)
                services = safe_get_text(services_element)
                if services:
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
                'services': services,
                'source': 'Zendesk'
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting Zendesk partner info: {e}")
        return None

if __name__ == "__main__":
    partners = scrape_zendesk_partners()
    print(f"Scraped {len(partners)} Zendesk partners")