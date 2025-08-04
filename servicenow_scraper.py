#!/usr/bin/env python3
"""
ServiceNow Partners Scraper - New Approach
Extracts partners from ServiceNow using text-based parsing
"""
import pandas as pd
import time
import re
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from tqdm import tqdm
from utils import setup_logging, setup_selenium_driver, random_delay, safe_get_text, safe_get_attribute
from config import DATA_DIR, WEBSITES, SELENIUM_TIMEOUT

def extract_servicenow_partners_from_text(page_text, logger):
    """Extract partner information from ServiceNow page text"""
    partners = []
    
    try:
        # Split text into sections that might contain partner info
        # Look for patterns like "ELITE\nCompany Name\nProduct Expertise..."
        
        # Find the section with partner results
        if "out of 268 Partners" in page_text or "out of" in page_text:
            # Find the section after the result count
            result_pattern = r"(\d+)-(\d+) out of (\d+) Partners"
            match = re.search(result_pattern, page_text)
            if match:
                total_partners = int(match.group(3))
                logger.info(f"Found result count: {total_partners} total partners")
        
        # Extract individual partner entries
        # Pattern: ELITE/GLOBAL ELITE followed by company name and details
        partner_pattern = r'(ELITE|GLOBAL ELITE|PREMIER|SPECIALIST)\s+([^\n]+)\s+Product Expertise \(PLA\)[^\:]*\:\s*(\d+)\s+Certified Resources \(CIS\)[^\:]*\:\s*(\d+)'
        
        matches = re.findall(partner_pattern, page_text, re.MULTILINE | re.IGNORECASE)
        
        for match in matches:
            tier = match[0].strip()
            company_name = match[1].strip()
            product_expertise = match[2].strip()
            certified_resources = match[3].strip()
            
            # Extract more details from the context around this company
            # Find the full section for this company
            company_start = page_text.find(company_name)
            if company_start > 0:
                # Look for the next company or end of section
                next_company_start = company_start + len(company_name)
                
                # Find the section that contains this company's details
                company_section = ""
                lines = page_text[company_start:company_start + 1000].split('\n')
                
                # Extract relevant lines for this company
                for i, line in enumerate(lines):
                    if line.strip():
                        if i < 15:  # Take first 15 relevant lines
                            company_section += line + " "
                        else:
                            break
                
                # Extract CSAT score if available
                csat_pattern = r'CSAT Score:\s*([\d\.]+)'
                csat_match = re.search(csat_pattern, company_section)
                csat_score = csat_match.group(1) if csat_match else ""
                
                # Extract programs/services
                programs_pattern = r'Designated partner programs:\s*([^\n]+)'
                programs_match = re.search(programs_pattern, company_section)
                programs = programs_match.group(1) if programs_match else ""
                
                # Create partner record
                partner = {
                    'name': company_name,
                    'tier': tier,
                    'product_expertise': product_expertise,
                    'certified_resources': certified_resources,
                    'csat_score': csat_score,
                    'programs': programs,
                    'description': f"{tier} partner with {certified_resources} certified resources and {product_expertise} product expertise",
                    'website': "",  # Not easily extractable from text
                    'location': "",  # Not easily extractable from text
                    'source': 'ServiceNow',
                    'source_url': WEBSITES["servicenow"]["url"]
                }
                
                partners.append(partner)
                logger.debug(f"Extracted partner: {company_name}")
        
        logger.info(f"Extracted {len(partners)} partners from text content")
        
    except Exception as e:
        logger.error(f"Error extracting partners from text: {e}")
    
    return partners

def scrape_servicenow_partners():
    """Scrape ServiceNow partner finder using text-based approach"""
    logger = setup_logging("servicenow_scraper")
    logger.info("Starting ServiceNow partners scraping")
    
    driver = setup_selenium_driver(headless=False)
    all_partners = []
    
    try:
        # Navigate to the page with filters already applied
        url = WEBSITES["servicenow"]["url"]
        logger.info(f"Navigating to {url}")
        driver.get(url)
        
        # Wait for page to load
        random_delay(10)
        
        # Handle cookie consent
        try:
            cookie_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Accept')]")
            driver.execute_script("arguments[0].click();", cookie_button)
            logger.info("Accepted cookies")
            random_delay(5)
        except:
            logger.info("No cookie consent found")
        
        # Apply filters manually if needed
        try:
            # Ensure Consulting & Implementation is selected
            impl_filter = driver.find_element(By.XPATH, "//*[contains(text(), 'Consulting & Implementation')]/ancestor::label//input")
            if not impl_filter.is_selected():
                driver.execute_script("arguments[0].click();", impl_filter)
                logger.info("Applied Consulting & Implementation filter")
                random_delay(3)
        except Exception as e:
            logger.info(f"Filter already applied or not found: {e}")
        
        # Handle pagination using URL modification (ServiceNow supports &page=X)
        current_page = 1
        max_pages = 3   # Test with 3 pages first to verify different content
        base_url = url.split('&page=')[0]  # Remove any existing page parameter
        
        while current_page <= max_pages:
            logger.info(f"Processing page {current_page}")
            
            # Navigate to specific page using URL parameter
            if current_page > 1:
                page_url = f"{base_url}&page={current_page}"
                logger.info(f"Navigating to page {current_page}: {page_url}")
                driver.get(page_url)
                random_delay(15)  # Longer wait for content to fully load
            
            # Scroll to ensure content is loaded
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            random_delay(2)
            driver.execute_script("window.scrollTo(0, 0);")
            random_delay(1)
            
            # Get page content and extract partners
            page_text = driver.find_element(By.TAG_NAME, "body").text
            page_partners = extract_servicenow_partners_from_text(page_text, logger)
            
            # Log the first few partner names for debugging
            if page_partners:
                logger.info(f"Page {current_page} first 3 partners: {[p['name'] for p in page_partners[:3]]}")
            
            all_partners.extend(page_partners)
            logger.info(f"Extracted {len(page_partners)} partners from page {current_page}. Total so far: {len(all_partners)}")
            
            # Check if we got partners from this page
            if len(page_partners) == 0:
                logger.info(f"No partners found on page {current_page}, stopping pagination")
                break
            
            current_page += 1
        
        # Remove duplicates based on company name
        if all_partners:
            df = pd.DataFrame(all_partners)
            df = df.drop_duplicates(subset=['name'])
            
            # Save to CSV
            output_file = DATA_DIR / WEBSITES["servicenow"]["output_file"]
            df.to_csv(output_file, index=False, encoding='utf-8')
            logger.info(f"Saved {len(df)} unique partners to {output_file}")
            
            partners = df.to_dict('records')
        else:
            logger.warning("No partners found")
            partners = []
    
    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        partners = []
    
    finally:
        driver.quit()
    
    logger.info(f"Total partners collected: {len(all_partners)}")
    return partners

if __name__ == "__main__":
    partners = scrape_servicenow_partners()
    print(f"Scraped {len(partners)} ServiceNow partners")