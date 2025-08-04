"""
ServiceNow Partners Scraper
Extracts implementation services partners from ServiceNow partner finder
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

def scrape_servicenow_partners():
    """Scrape ServiceNow partner finder"""
    logger = setup_logging("servicenow_scraper")
    logger.info("Starting ServiceNow partners scraping")
    
    driver = setup_selenium_driver(headless=False)
    partners = []
    
    try:
        # Navigate to the page
        url = WEBSITES["servicenow"]["url"]
        logger.info(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for page to load
        wait = WebDriverWait(driver, SELENIUM_TIMEOUT)
        random_delay(5)  # ServiceNow pages can be slow to load
        
        # Handle cookie consent if present
        try:
            cookie_selectors = [
                "//button[contains(text(), 'Accept')]",
                "//button[contains(text(), 'OK')]",
                "//button[contains(@id, 'consent')]",
                "//button[contains(@class, 'consent')]"
            ]
            
            for selector in cookie_selectors:
                try:
                    cookie_button = driver.find_element(By.XPATH, selector)
                    driver.execute_script("arguments[0].click();", cookie_button)
                    logger.info("Accepted cookies")
                    random_delay(2)
                    break
                except:
                    continue
        except:
            pass
        
        # Wait for partner results to load
        random_delay(3)
        
        # Look for partner cards/results
        partner_selectors = [
            "//div[contains(@class, 'partner-card')]",
            "//div[contains(@class, 'partner-tile')]",
            "//div[contains(@class, 'partner-result')]",
            "//div[contains(@class, 'search-result')]",
            "//article[contains(@class, 'partner')]",
            "//div[contains(@data-testid, 'partner')]",
            "//div[contains(@class, 'card')]//div[contains(@class, 'partner')]",
            "//li[contains(@class, 'partner')]",
            "//div[contains(@class, 'listing-item')]"
        ]
        
        partner_elements = []
        for selector in partner_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements and len(elements) > 10:  # ServiceNow should have many partners
                    partner_elements = elements
                    logger.info(f"Found {len(elements)} partner elements using selector: {selector}")
                    break
            except Exception:
                continue
        
        # Try more generic selectors if specific ones don't work
        if not partner_elements:
            generic_selectors = [
                "//div[contains(@class, 'row')]//div[contains(@class, 'col')]",
                "//section//div[contains(@class, 'card')]",
                "//div[contains(@class, 'results')]//div[contains(@class, 'item')]"
            ]
            
            for selector in generic_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    if elements and len(elements) > 5:
                        # Filter elements that likely contain partner info
                        filtered_elements = []
                        for elem in elements:
                            try:
                                text_content = elem.text.strip()
                                if len(text_content) > 50:  # Has substantial content
                                    filtered_elements.append(elem)
                            except:
                                continue
                        
                        if filtered_elements:
                            partner_elements = filtered_elements
                            logger.info(f"Found {len(filtered_elements)} filtered elements using selector: {selector}")
                            break
                except Exception:
                    continue
        
        # Handle pagination or "load more" functionality
        try:
            page_attempts = 0
            max_pages = 10  # Limit to avoid infinite loops
            
            while page_attempts < max_pages:
                # Try to load more results
                load_more_selectors = [
                    "//button[contains(text(), 'Load more')]",
                    "//button[contains(text(), 'Show more')]",
                    "//button[contains(text(), 'View more')]",
                    "//a[contains(text(), 'Next')]",
                    "//button[contains(@class, 'load-more')]",
                    "//button[contains(@aria-label, 'more')]"
                ]
                
                load_more_clicked = False
                for selector in load_more_selectors:
                    try:
                        load_more_btn = driver.find_element(By.XPATH, selector)
                        if load_more_btn.is_displayed() and load_more_btn.is_enabled():
                            driver.execute_script("arguments[0].click();", load_more_btn)
                            logger.info(f"Clicked load more button (attempt {page_attempts + 1})")
                            random_delay(4)
                            load_more_clicked = True
                            break
                    except:
                        continue
                
                if not load_more_clicked:
                    # Try pagination
                    try:
                        next_page = driver.find_element(By.XPATH, "//a[contains(@aria-label, 'Next') or contains(@title, 'Next')]")
                        if next_page.is_displayed() and next_page.is_enabled():
                            driver.execute_script("arguments[0].click();", next_page)
                            logger.info(f"Clicked next page (attempt {page_attempts + 1})")
                            random_delay(4)
                            load_more_clicked = True
                    except:
                        pass
                
                if not load_more_clicked:
                    break
                    
                page_attempts += 1
                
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
            logger.info(f"Pagination handling error: {e}")
        
        logger.info(f"Processing {len(partner_elements)} partner elements")
        
        for i, element in enumerate(tqdm(partner_elements, desc="Extracting partners")):
            try:
                partner_data = extract_servicenow_partner_info(element, driver, logger)
                if partner_data and partner_data.get('name'):
                    partners.append(partner_data)
                    logger.debug(f"Extracted partner: {partner_data.get('name')}")
                
                if i % 15 == 0:  # Add delay every 15 partners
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
        output_file = DATA_DIR / WEBSITES["servicenow"]["output_file"]
        df.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"Saved {len(df)} unique partners to {output_file}")
    else:
        logger.warning("No partners found to save")
    
    return partners

def extract_servicenow_partner_info(element, driver, logger):
    """Extract partner information from ServiceNow element"""
    try:
        # Partner name selectors
        name_selectors = [
            ".//h1", ".//h2", ".//h3", ".//h4", ".//h5",
            ".//*[contains(@class, 'name')]",
            ".//*[contains(@class, 'title')]",
            ".//*[contains(@class, 'company')]",
            ".//*[contains(@class, 'partner-name')]",
            ".//*[contains(@class, 'org-name')]",
            ".//a[contains(@class, 'partner')]",
            ".//strong[not(ancestor::p)]", 
            ".//b[not(ancestor::p)]"
        ]
        
        name = ""
        for selector in name_selectors:
            try:
                name_element = element.find_element(By.XPATH, selector)
                potential_name = safe_get_text(name_element)
                if potential_name and len(potential_name) > 2 and len(potential_name) < 100:
                    name = potential_name
                    break
            except:
                continue
        
        # Description selectors
        description_selectors = [
            ".//*[contains(@class, 'description')]",
            ".//*[contains(@class, 'summary')]",
            ".//*[contains(@class, 'overview')]",
            ".//*[contains(@class, 'excerpt')]",
            ".//p[contains(@class, 'description')]",
            ".//div[contains(@class, 'content')]//p",
            ".//*[contains(@class, 'partner-description')]"
        ]
        
        description = ""
        for selector in description_selectors:
            try:
                desc_element = element.find_element(By.XPATH, selector)
                desc_text = safe_get_text(desc_element)
                if desc_text and len(desc_text) > 30:
                    description = desc_text[:500]  # Limit description length
                    break
            except:
                continue
        
        # Website/link
        website = ""
        try:
            link_selectors = [
                ".//a[contains(@href, 'http') and not(contains(@href, 'servicenow.com'))]",
                ".//a[contains(@class, 'website')]",
                ".//a[contains(@class, 'partner-url')]",
                ".//a[contains(@class, 'external')]"
            ]
            
            for selector in link_selectors:
                try:
                    link_element = element.find_element(By.XPATH, selector)
                    href = safe_get_attribute(link_element, "href")
                    if href and not href.startswith('#') and 'servicenow.com' not in href:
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
            ".//*[contains(@class, 'address')]",
            ".//*[contains(text(), 'Location')]/../following-sibling::*",
            ".//*[contains(text(), 'Region')]/../following-sibling::*",
            ".//*[contains(text(), 'Country')]/../following-sibling::*"
        ]
        
        location = ""
        for selector in location_selectors:
            try:
                loc_element = element.find_element(By.XPATH, selector)
                loc_text = safe_get_text(loc_element)
                if loc_text and len(loc_text) > 2 and len(loc_text) < 100:
                    location = loc_text
                    break
            except:
                continue
        
        # Specialties/expertise
        expertise_selectors = [
            ".//*[contains(@class, 'specialties')]",
            ".//*[contains(@class, 'expertise')]",
            ".//*[contains(@class, 'capabilities')]",
            ".//*[contains(@class, 'services')]",
            ".//*[contains(@class, 'focus-areas')]",
            ".//*[contains(@class, 'tags')]"
        ]
        
        expertise = ""
        for selector in expertise_selectors:
            try:
                exp_element = element.find_element(By.XPATH, selector)
                exp_text = safe_get_text(exp_element)
                if exp_text and len(exp_text) > 5:
                    expertise = exp_text[:300]  # Limit expertise length
                    break
            except:
                continue
        
        # Partner tier/level
        tier_selectors = [
            ".//*[contains(@class, 'tier')]",
            ".//*[contains(@class, 'level')]",
            ".//*[contains(@class, 'status')]",
            ".//*[contains(text(), 'Tier')]",
            ".//*[contains(text(), 'Level')]"
        ]
        
        tier = ""
        for selector in tier_selectors:
            try:
                tier_element = element.find_element(By.XPATH, selector)
                tier_text = safe_get_text(tier_element)
                if tier_text and len(tier_text) > 2 and len(tier_text) < 50:
                    tier = tier_text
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
                'expertise': expertise,
                'tier': tier,
                'source': 'ServiceNow'
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting ServiceNow partner info: {e}")
        return None

if __name__ == "__main__":
    partners = scrape_servicenow_partners()
    print(f"Scraped {len(partners)} ServiceNow partners")