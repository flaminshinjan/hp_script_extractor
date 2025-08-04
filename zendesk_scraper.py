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
        
        # Look for partner cards - use the exact selector found in testing
        partner_selectors = [
            "//a[@variant='partner']",  # Primary selector - found 24 elements
            "//div[contains(@class, 'MarketplaceTilestyle__Tile')]",
            "//div[contains(@class, 'marketplace-card')]"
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
        
        # Handle pagination - Zendesk uses numbered pagination
        all_partners = []
        current_page = 1
        max_pages = 5  # Expected to have ~50 partners across 3 pages (24+24+2)
        
        try:
            while current_page <= max_pages:
                logger.info(f"Processing page {current_page}")
                
                # Scroll to make sure all elements are loaded
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                random_delay(2)
                driver.execute_script("window.scrollTo(0, 0);")
                random_delay(1)
                
                # Find partner elements on current page
                current_page_elements = driver.find_elements(By.XPATH, "//a[@variant='partner']")
                logger.info(f"Found {len(current_page_elements)} partners on page {current_page}")
                
                # Extract partners from current page
                page_partners = []
                for element in current_page_elements:
                    try:
                        partner_data = extract_zendesk_partner_info(element, driver, logger)
                        if partner_data and partner_data.get('name'):
                            page_partners.append(partner_data)
                    except Exception as e:
                        logger.error(f"Error extracting partner on page {current_page}: {e}")
                
                all_partners.extend(page_partners)
                logger.info(f"Extracted {len(page_partners)} partners from page {current_page}. Total so far: {len(all_partners)}")
                
                # Look for next page button using the exact pagination structure
                next_page_clicked = False
                try:
                    # Based on the HTML structure you provided
                    next_page_selectors = [
                        f"//ul[@class='pagination-wrapper']//div[@class='pagination-numbers']//li[not(@class='selected')]//a[text()='{current_page + 1}']",
                        f"//div[@class='pagination-numbers']//li//a[text()='{current_page + 1}']",
                        f"//ul[contains(@class, 'pagination')]//li//a[text()='{current_page + 1}']",
                        "//li[@class='pagination-arrow']//a",  # Try the arrow button as fallback
                        f"//li[not(contains(@class, 'selected'))]//a[text()='{current_page + 1}']"
                    ]
                    
                    for selector in next_page_selectors:
                        try:
                            next_btn = driver.find_element(By.XPATH, selector)
                            if next_btn.is_displayed():
                                # Scroll to the pagination element first
                                driver.execute_script("arguments[0].scrollIntoView();", next_btn)
                                random_delay(1)
                                
                                # Use JavaScript click for JavaScript-based pagination
                                driver.execute_script("arguments[0].click();", next_btn)
                                logger.info(f"Clicked page {current_page + 1} button using selector: {selector}")
                                random_delay(5)  # Give more time for JS to load new content
                                next_page_clicked = True
                                break
                        except Exception as e:
                            logger.debug(f"Failed to click {selector}: {e}")
                            continue
                            
                except Exception as e:
                    logger.info(f"Error looking for next page: {e}")
                
                if not next_page_clicked:
                    logger.info(f"No more pages found after page {current_page}")
                    break
                
                current_page += 1
                
        except Exception as e:
            logger.error(f"Pagination handling error: {e}")
        
        partners = all_partners
        logger.info(f"Total partners collected from all pages: {len(partners)}")
    
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
    
    finally:
        driver.quit()
    
    # Save to CSV
    if partners:
        df = pd.DataFrame(partners)
        df = df.drop_duplicates(subset=['source_url'])  # Remove duplicates based on unique URL
        output_file = DATA_DIR / WEBSITES["zendesk"]["output_file"]
        df.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"Saved {len(df)} unique partners to {output_file}")
    else:
        logger.warning("No partners found to save")
    
    return partners

def extract_zendesk_partner_info(element, driver, logger):
    """Extract partner information from Zendesk element"""
    try:
        # Get the full text from the element (like Atlassian approach)
        element_text = safe_get_text(element)
        href = safe_get_attribute(element, "href")
        
        if not element_text or len(element_text) < 10:
            return None
            
        lines = [line.strip() for line in element_text.split('\n') if line.strip()]
        
        name = ""
        location = ""
        description = ""
        
        # Parse using regex for more reliable extraction
        # Pattern: "Company Name City, Country Description..."
        import re
        
        if len(lines) == 1:
            full_text = lines[0]
            
            # Use regex to find the pattern: Company Name + Location + Description
            # Pattern matches: "Company Name City, Country" followed by description
            # More flexible pattern to capture company names with multiple words
            pattern = r'^(.+?)\s+([A-Za-z\s]+,\s*(?:United States|Canada|Mexico|Denmark|Belgium|Australia|Chile|United Kingdom))\s+(.+)$'
            match = re.match(pattern, full_text)
            
            if match:
                potential_name = match.group(1).strip()
                location = match.group(2).strip()
                description = match.group(3).strip()[:500]
                
                # Ensure company name has at least 2 characters and isn't just a single word if description starts with same word
                words_in_name = potential_name.split()
                description_words = description.split()
                
                # If the description starts with a word that could be part of the company name, include it
                if (len(words_in_name) == 1 and len(description_words) > 0 and 
                    description_words[0].lower() not in ['is', 'are', 'was', 'were', 'the', 'a', 'an', 'as', 'at']):
                    name = potential_name + ' ' + description_words[0]
                    description = ' '.join(description_words[1:])[:500]
                else:
                    name = potential_name
            else:
                # Fallback: Look for country names and split there
                countries = ['United States', 'Canada', 'Mexico', 'Denmark', 'Belgium', 'Australia', 'Chile', 'United Kingdom']
                
                for country in countries:
                    if country in full_text:
                        # Find the position of the country
                        country_pos = full_text.find(country)
                        country_end = country_pos + len(country)
                        
                        # Everything before country (minus some words) is likely the company name
                        before_country = full_text[:country_pos].strip()
                        
                        # Try to find company name (usually 1-3 words at the beginning)
                        words_before = before_country.split()
                        if len(words_before) >= 2:
                            # Take first 1-2 words as company name
                            if len(words_before) <= 3:
                                name = ' '.join(words_before[:-1])  # All but last word
                                location = words_before[-1] + ', ' + country
                            else:
                                name = ' '.join(words_before[:2])  # First 2 words
                                location = ' '.join(words_before[2:]) + ', ' + country
                        else:
                            name = words_before[0] if words_before else "Unknown"
                            location = country
                        
                        # Description is everything after the country
                        description = full_text[country_end:].strip()[:500]
                        break
                
                # Final fallback if no country found
                if not name:
                    words = full_text.split()
                    if len(words) >= 2:
                        name = ' '.join(words[:2])  # First 2 words as name
                        description = ' '.join(words[2:])[:500]
                    else:
                        name = words[0] if words else "Unknown"
                        description = full_text[:500]
        else:
            # Multi-line fallback (though not expected for Zendesk)
            if len(lines) >= 1:
                name = lines[0].strip()
            if len(lines) >= 2:
                location = lines[1].strip()
            if len(lines) >= 3:
                description = ' '.join(lines[2:])[:500]
        
        # Clean up name - remove common prefixes/suffixes that might be artifacts
        if name:
            # Remove rating stars and other artifacts
            name = name.replace('★', '').replace('☆', '').strip()
            
            # If name is too short or looks like it's not a company name, skip
            if len(name) < 2 or name.lower() in ['partners', 'marketplace', 'zendesk']:
                return None
        
        # Website URL - use the href from the partner card link
        website = href if href and 'zendesk.com' not in href else ""
        source_url = href or ""
        
        # Only return if we have at least a name
        if name:
            return {
                'name': name,
                'description': description,
                'website': website,
                'location': location,
                'source_url': source_url,
                'source': 'Zendesk'
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting Zendesk partner info: {e}")
        return None

if __name__ == "__main__":
    partners = scrape_zendesk_partners()
    print(f"Scraped {len(partners)} Zendesk partners")