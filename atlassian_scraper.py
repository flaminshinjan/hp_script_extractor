"""
Atlassian Partners Scraper
Extracts IT service management partners from Atlassian partner directory
"""
import pandas as pd
import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from tqdm import tqdm
from utils import setup_logging, setup_selenium_driver, random_delay, safe_get_text, safe_get_attribute
from config import DATA_DIR, WEBSITES, SELENIUM_TIMEOUT

def scrape_atlassian_partners():
    """Scrape Atlassian partner directory"""
    logger = setup_logging("atlassian_scraper")
    # logger.setLevel(logging.DEBUG)  # Disable debug logging for now
    logger.info("Starting Atlassian partners scraping")
    
    driver = setup_selenium_driver(headless=True)  # Keep headless for now
    all_partners = []  # Collect all partners across pages
    
    try:
        # Navigate to the page
        url = WEBSITES["atlassian"]["url"]
        logger.info(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for page to load
        wait = WebDriverWait(driver, SELENIUM_TIMEOUT)
        random_delay(5)
        
        # Handle cookie consent if present
        try:
            cookie_selectors = [
                "//button[contains(text(), 'Accept')]",
                "//button[contains(text(), 'OK')]",
                "//button[contains(@id, 'consent')]",
                "//button[contains(@class, 'consent')]",
                "//button[contains(@aria-label, 'accept')]"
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
        
        # Wait for results to load
        random_delay(3)
        
        # Look for partner cards/results - Atlassian specific based on actual structure
        partner_selectors = [
            "//a[@data-test-service-partner-card]",  # This is the perfect selector - 11 partners per page
        ]
        
        partner_elements = []
        for selector in partner_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements and len(elements) > 5:  # Should find at least 5 partners per page
                    partner_elements = elements
                    logger.info(f"Found {len(elements)} partner elements using selector: {selector}")
                    break
            except Exception:
                continue
        
        # Try more generic selectors if specific ones don't work
        if not partner_elements:
            generic_selectors = [
                "//div[contains(@class, 'grid-cols')]//a",  # Based on the grid structure shown
                "//div[contains(@class, 'grid')]//a[contains(@class, 'text-text')]",
                "//main//a[contains(@class, 'shadow-2dp')]",  # Cards have shadow
                "//a[contains(@class, 'cursor-pointer') and contains(@class, 'bg-surface')]",
                "//div[contains(@data-test, 'grid')]//a"
            ]
            
            for selector in generic_selectors:
                try:
                    elements = driver.find_elements(By.XPATH, selector)
                    if elements and len(elements) > 5:
                        # Since we have specific selectors, just check for basic partner content
                        filtered_elements = []
                        for elem in elements:
                            try:
                                # Check if it has an href attribute (should be a link)
                                href = elem.get_attribute('href')
                                text_content = elem.text.strip()
                                
                                if (href and len(text_content) > 10 and 
                                    # Exclude obvious navigation/header elements
                                    not any(exclude in text_content.lower() for exclude in ['search', 'filter', 'clear all', 'get matched', 'meet the atlassian team'])):
                                    filtered_elements.append(elem)
                            except:
                                continue
                        
                        if len(filtered_elements) >= 5:
                            partner_elements = filtered_elements
                            logger.info(f"Found {len(filtered_elements)} filtered elements using selector: {selector}")
                            break
                except Exception:
                    continue
        
        # Define generic selectors for pagination use
        generic_selectors = [
            "//div[contains(@class, 'grid-cols')]//a",  # Based on the grid structure shown
            "//div[contains(@class, 'grid')]//a[contains(@class, 'text-text')]",
            "//main//a[contains(@class, 'shadow-2dp')]",  # Cards have shadow
            "//a[contains(@class, 'cursor-pointer') and contains(@class, 'bg-surface')]",
            "//div[contains(@data-test, 'grid')]//a"
        ]
        
        # Handle pagination - try multiple approaches
        try:
            # First, try to find pagination controls
            pagination_handled = False
            current_page = 1
            max_pages = 17  # Atlassian has 17 pages as shown
            
            while current_page <= max_pages and not pagination_handled:
                logger.info(f"Processing page {current_page}")
                
                # Scroll to load any lazy content on current page
                for scroll_attempt in range(3):
                    driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                    random_delay(2)
                
                # Extract partners from current page
                try:
                    current_page_elements = driver.find_elements(By.XPATH, "//a[@data-test-service-partner-card]")
                    logger.info(f"Found {len(current_page_elements)} partners on page {current_page}")
                    
                    # Extract data from current page partners
                    page_partners = []
                    for element in current_page_elements:
                        try:
                            partner_data = extract_atlassian_partner_info(element, driver, logger)
                            if partner_data and partner_data.get('name'):
                                page_partners.append(partner_data)
                        except Exception as e:
                            logger.error(f"Error extracting partner on page {current_page}: {e}")
                    
                    all_partners.extend(page_partners)
                    logger.info(f"Extracted {len(page_partners)} partners from page {current_page}. Total so far: {len(all_partners)}")
                    
                except Exception as e:
                    logger.error(f"Error processing partners on page {current_page}: {e}")
                
                # Try to find "Load More" or "Show More" buttons
                load_more_selectors = [
                    "//button[contains(text(), 'Load more')]",
                    "//button[contains(text(), 'Show more')]",
                    "//button[contains(text(), 'View more')]",
                    "//a[contains(text(), 'Load more')]",
                    "//button[contains(@class, 'load-more')]",
                    "//button[contains(@aria-label, 'Load more')]",
                    "//button[contains(@data-testid, 'load-more')]"
                ]
                
                load_more_clicked = False
                for selector in load_more_selectors:
                    try:
                        load_more_btn = driver.find_element(By.XPATH, selector)
                        if load_more_btn.is_displayed() and load_more_btn.is_enabled():
                            # Scroll to the button first
                            driver.execute_script("arguments[0].scrollIntoView(true);", load_more_btn)
                            random_delay(1)
                            driver.execute_script("arguments[0].click();", load_more_btn)
                            logger.info(f"Clicked load more button on page {current_page}")
                            random_delay(4)
                            load_more_clicked = True
                            break
                    except Exception as e:
                        continue
                
                # If no load more button, try numbered pagination
                if not load_more_clicked:
                    next_page_selectors = [
                        f"//a[contains(text(), '{current_page + 1}')]",
                        "//a[contains(@aria-label, 'Next page')]",
                        "//a[contains(@title, 'Next')]",
                        "//button[contains(@aria-label, 'Next page')]",
                        "//a[contains(@class, 'next')]",
                        "//button[contains(@class, 'next')]",
                        "//a[contains(text(), 'Next')]",
                        "//button[contains(text(), 'Next')]"
                    ]
                    
                    next_page_clicked = False
                    for selector in next_page_selectors:
                        try:
                            next_btn = driver.find_element(By.XPATH, selector)
                            if next_btn.is_displayed() and next_btn.is_enabled():
                                # Check if it's not disabled
                                classes = next_btn.get_attribute("class") or ""
                                if "disabled" not in classes.lower():
                                    driver.execute_script("arguments[0].scrollIntoView(true);", next_btn)
                                    random_delay(1)
                                    driver.execute_script("arguments[0].click();", next_btn)
                                    logger.info(f"Clicked next page button (page {current_page + 1})")
                                    random_delay(4)
                                    next_page_clicked = True
                                    break
                        except Exception:
                            continue
                    
                    if not next_page_clicked:
                        logger.info(f"No more pages found after page {current_page}")
                        pagination_handled = True
                        break
                
                # Re-find partner elements after pagination using the main selector
                new_partner_count = 0
                try:
                    new_elements = driver.find_elements(By.XPATH, "//a[@data-test-service-partner-card]")
                    if new_elements:
                        # For Atlassian, we expect ~11 partners per page, so total should grow
                        expected_min = current_page * 8  # At least 8 partners per page
                        if len(new_elements) >= expected_min:
                            partner_elements = new_elements
                            new_partner_count = len(new_elements)
                            logger.info(f"Found {new_partner_count} total partner elements after page {current_page}")
                        else:
                            logger.info(f"Only found {len(new_elements)} elements after page {current_page}, expected at least {expected_min}")
                except Exception as e:
                    logger.error(f"Error re-finding partner elements: {e}")
                
                # Also try the filtered approach for new content
                if new_partner_count == 0:
                    for selector in generic_selectors:
                        try:
                            elements = driver.find_elements(By.XPATH, selector)
                            if elements:
                                # Filter elements that likely contain partner info
                                filtered_elements = []
                                for elem in elements:
                                    try:
                                        text_content = elem.text.strip()
                                        # Same filtering as above
                                        if (len(text_content) > 100 and len(text_content) < 1000 and
                                            any(tier in text_content.upper() for tier in ['PLATINUM', 'GOLD', 'SILVER', 'CERTIFIED', 'PARTNER']) and
                                            any(keyword in text_content.lower() for keyword in ['consulting', 'implementation', 'services', 'solutions', 'technology', 'systems', 'software', 'jira', 'confluence']) and
                                            not any(exclude in text_content.lower() for exclude in ['navigation', 'menu', 'footer', 'header', 'cookie', 'privacy', 'terms', 'filters', 'search results', 'view all', 'let us match you', 'specialized partners', 'visit marketplace', 'join program']) and
                                            text_content.count('\n') >= 2):
                                            filtered_elements.append(elem)
                                    except:
                                        continue
                                
                                if len(filtered_elements) > len(partner_elements):
                                    partner_elements = filtered_elements
                                    new_partner_count = len(filtered_elements)
                                    logger.info(f"Found {new_partner_count} filtered elements after page {current_page}")
                                    break
                        except Exception:
                            continue
                
                current_page += 1
                
                # Don't stop early - continue through all pages
                # if current_page > 3 and new_partner_count == 0:
                #     logger.info("No new content found, stopping pagination")
                #     break
                
        except Exception as e:
            logger.error(f"Pagination handling error: {e}")
        
        # We've already collected partners during pagination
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
        output_file = DATA_DIR / WEBSITES["atlassian"]["output_file"]
        df.to_csv(output_file, index=False, encoding='utf-8')
        logger.info(f"Saved {len(df)} unique partners to {output_file}")
    else:
        logger.warning("No partners found to save")
    
    return partners

def extract_atlassian_partner_info(element, driver, logger):
    """Extract partner information from Atlassian element"""
    try:
        # Get the full text content - this works perfectly from our test
        element_text = safe_get_text(element)
        href = safe_get_attribute(element, "href")
        
        if not element_text or len(element_text) < 10:
            return None
            
        # Split text into lines for easier parsing
        lines = [line.strip() for line in element_text.split('\n') if line.strip()]
        
        name = ""
        description = ""
        certification = ""
        
        # The text comes as one line, so we need to parse it differently
        # Pattern: "PLATINUM SOLUTION PARTNER Valiantys - United States Valiantys transforms..."
        
        if len(lines) == 1:
            full_text = lines[0]
            
            # Extract certification (at the beginning)
            if 'SOLUTION PARTNER' in full_text.upper():
                parts = full_text.split(' ', 3)  # Split into max 4 parts
                if len(parts) >= 3:
                    certification = ' '.join(parts[:3])  # "PLATINUM SOLUTION PARTNER"
                    remaining = parts[3] if len(parts) > 3 else ""
                    
                    # Now find the company name - it should be before the description starts
                    # Look for patterns like "CompanyName Description..."
                    if remaining:
                        # Try to find where the description starts (usually with the company name again)
                        words = remaining.split()
                        if len(words) >= 2:
                            # Assume first few words are the company name
                            # Look for patterns: if the company name appears again later, that's where description starts
                            for i in range(1, min(8, len(words))):  # Check first 8 words for company name
                                potential_name = ' '.join(words[:i])
                                rest_text = ' '.join(words[i:])
                                
                                # If the potential name appears again in the rest, it's likely the company name
                                name_words = potential_name.split()
                                if len(name_words) >= 1 and any(word in rest_text for word in name_words[:2]):
                                    name = potential_name
                                    description = rest_text[:500]
                                    break
                            
                            # Fallback: just take first 2-4 words as name
                            if not name and len(words) >= 2:
                                if len(words) >= 4 and '-' in words[2]:  # Pattern like "Valiantys - United States"
                                    name = ' '.join(words[:4])
                                else:
                                    name = ' '.join(words[:2])
                                description = ' '.join(words[len(name.split()):])[:500]
        else:
            # Multi-line parsing (original logic)
            for i, line in enumerate(lines):
                if 'SOLUTION PARTNER' in line.upper():
                    certification = line.strip()
                    # Company name should be the next line
                    if i + 1 < len(lines):
                        name = lines[i + 1].strip()
                    # Description usually starts from line after company name
                    if i + 2 < len(lines):
                        description = ' '.join(lines[i + 2:])[:500]  # Limit description length
                    break
        
        # If we didn't find the structured format, try to extract name from first substantial line
        if not name:
            for line in lines:
                if (len(line) > 3 and len(line) < 100 and 
                    not any(skip in line.upper() for skip in ['PLATINUM', 'GOLD', 'SILVER', 'SOLUTION', 'PARTNER', 'TRANSFORMS', 'HELPS', 'LEADING'])):
                    name = line
                    break
        
        # Extract location from name if it contains location info (e.g. "Valiantys - United States")
        location = ""
        if name and ' - ' in name:
            parts = name.split(' - ')
            if len(parts) == 2:
                name = parts[0].strip()
                location = parts[1].strip()
        
        # Extract website from href (partner directory URL as reference)
        website = href if href and 'partnerdirectory.atlassian.com' not in href else ""
        source_url = href or ""
        
        # If location is still empty, try to extract from the description text that contains "- United States"
        if not location and description and description.startswith('- '):
            location_part = description.split(' ', 3)[:3]  # Get "- United States"
            if len(location_part) >= 3:
                location = ' '.join(location_part[1:3])  # "United States"
                description = description[len(' '.join(location_part)):].strip()  # Remove location from description
        
        # Only return if we have at least a name
        if name:
            return {
                'name': name,
                'description': description,
                'website': website,
                'location': location,
                'certification': certification,
                'source_url': source_url,
                'source': 'Atlassian'
            }
        
        return None
        
    except Exception as e:
        logger.error(f"Error extracting Atlassian partner info: {e}")
        return None

if __name__ == "__main__":
    partners = scrape_atlassian_partners()
    print(f"Scraped {len(partners)} Atlassian partners")