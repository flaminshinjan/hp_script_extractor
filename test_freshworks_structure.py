#!/usr/bin/env python3
"""
Test Freshworks partner structure to understand how to extract Service Partners
"""
import time
from selenium.webdriver.common.by import By
from utils import setup_selenium_driver, random_delay

def analyze_freshworks_structure():
    """Analyze Freshworks partner finder structure"""
    print("🔍 Analyzing Freshworks partner structure...")
    
    driver = setup_selenium_driver(headless=False)
    
    try:
        # Navigate to Freshworks partners page
        url = "https://www.freshworks.com/partners/find-partners/"
        driver.get(url)
        random_delay(10)
        
        # Handle any cookies/consent
        try:
            cookie_selectors = [
                "//button[contains(text(), 'Accept')]",
                "//button[contains(text(), 'OK')]", 
                "//button[contains(text(), 'Got it')]",
                "//button[contains(@class, 'cookie')]//span[contains(text(), 'Accept')]"
            ]
            for selector in cookie_selectors:
                try:
                    cookie_btn = driver.find_element(By.XPATH, selector)
                    cookie_btn.click()
                    print(f"✅ Accepted cookies with: {selector}")
                    random_delay(3)
                    break
                except:
                    continue
        except:
            print("ℹ️  No cookie consent found")
        
        print(f"📄 Current page title: {driver.title}")
        print(f"📄 Current URL: {driver.current_url}")
        
        # Look for "Service Partners" filter/tab
        print(f"\n🎯 Looking for 'Service Partners' section...")
        
        service_partner_selectors = [
            "//a[contains(text(), 'Service Partners')]",
            "//button[contains(text(), 'Service Partners')]",
            "//div[contains(text(), 'Service Partners')]",
            "//span[contains(text(), 'Service Partners')]",
            "//*[contains(text(), 'Service Partners')]",
            "//a[contains(text(), 'Services')]",
            "//button[contains(text(), 'Services')]"
        ]
        
        service_partner_element = None
        for selector in service_partner_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements:
                    print(f"   Found {len(elements)} 'Service Partners' elements with: {selector}")
                    for i, elem in enumerate(elements):
                        try:
                            text = elem.text.strip()
                            tag = elem.tag_name
                            is_clickable = elem.tag_name.lower() in ['a', 'button'] or elem.get_attribute('role') == 'button'
                            is_displayed = elem.is_displayed()
                            
                            print(f"     Element {i+1}: <{tag}> text='{text}', clickable={is_clickable}, displayed={is_displayed}")
                            
                            if is_clickable and is_displayed and not service_partner_element:
                                service_partner_element = elem
                                print(f"     ✅ Will use this element for clicking")
                        except Exception as e:
                            print(f"     Element {i+1}: Error reading - {e}")
            except Exception as e:
                print(f"   {selector}: Error - {e}")
        
        # Click on Service Partners if found
        if service_partner_element:
            print(f"\n🖱️  Clicking on Service Partners...")
            try:
                driver.execute_script("arguments[0].scrollIntoView();", service_partner_element)
                random_delay(2)
                service_partner_element.click()
                print(f"✅ Successfully clicked Service Partners!")
                random_delay(8)
            except Exception as e:
                print(f"❌ Failed to click Service Partners: {e}")
        else:
            print(f"⚠️  No clickable Service Partners element found")
        
        # Look for partner cards/listings
        print(f"\n🔍 Looking for partner cards/listings...")
        
        partner_card_selectors = [
            "//div[contains(@class, 'partner')]",
            "//div[contains(@class, 'card')]", 
            "//a[contains(@class, 'partner')]",
            "//div[contains(@class, 'listing')]",
            "//div[contains(@class, 'item')]",
            "//div[contains(@class, 'result')]",
            "//article[contains(@class, 'partner')]",
            "//li[contains(@class, 'partner')]"
        ]
        
        for selector in partner_card_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                print(f"   {selector}: Found {len(elements)} elements")
                
                if elements and len(elements) > 2:  # Promising if multiple elements
                    print(f"     🎯 This selector looks promising!")
                    for i, elem in enumerate(elements[:3]):
                        try:
                            text = elem.text.strip()[:100]  # First 100 chars
                            classes = elem.get_attribute('class')
                            print(f"       Element {i+1}: classes='{classes}', text='{text}...'")
                        except Exception as e:
                            print(f"       Element {i+1}: Error - {e}")
            except Exception as e:
                print(f"   {selector}: Error - {e}")
        
        # Look for pagination
        print(f"\n🔍 Looking for pagination...")
        
        pagination_selectors = [
            "//div[contains(@class, 'pagination')]",
            "//nav[contains(@class, 'pagination')]",
            "//ul[contains(@class, 'pagination')]",
            "//button[contains(text(), 'Next')]",
            "//a[contains(text(), 'Next')]",
            "//button[contains(text(), 'Load More')]",
            "//a[contains(text(), 'Load More')]",
            "//div[contains(@class, 'load-more')]",
            "//*[contains(text(), '1')]//parent::*[contains(text(), '2')]"  # Page numbers
        ]
        
        for selector in pagination_selectors:
            try:
                elements = driver.find_elements(By.XPATH, selector)
                if elements:
                    print(f"   {selector}: Found {len(elements)} elements")
                    for i, elem in enumerate(elements[:2]):
                        try:
                            text = elem.text.strip()
                            tag = elem.tag_name
                            classes = elem.get_attribute('class')
                            print(f"     Element {i+1}: <{tag}> text='{text}', class='{classes}'")
                        except Exception as e:
                            print(f"     Element {i+1}: Error - {e}")
            except Exception as e:
                print(f"   {selector}: Error - {e}")
        
        # Get page source sample to understand structure
        print(f"\n📄 Page text sample (first 500 chars):")
        try:
            body_text = driver.find_element(By.TAG_NAME, "body").text
            print(f"   {body_text[:500]}...")
            
            # Look for partner-related keywords
            partner_keywords = ['partner', 'company', 'service', 'implementation', 'consulting']
            for keyword in partner_keywords:
                count = body_text.lower().count(keyword)
                print(f"   Keyword '{keyword}': {count} occurrences")
                
        except Exception as e:
            print(f"   Error getting page text: {e}")
        
        # Check if we can find specific partner names in text
        print(f"\n🔍 Looking for potential partner company names...")
        try:
            page_text = driver.find_element(By.TAG_NAME, "body").text
            
            # Look for patterns that might be company names
            import re
            # Look for capitalized words that might be company names
            potential_companies = re.findall(r'\b[A-Z][a-zA-Z\s&,.-]{2,30}(?:Inc|LLC|Ltd|Corp|Corporation|Solutions|Technologies|Consulting|Services)?\b', page_text)
            
            if potential_companies:
                print(f"   Found {len(potential_companies)} potential company names:")
                for i, company in enumerate(potential_companies[:10]):
                    print(f"     {i+1}. {company}")
            else:
                print(f"   No obvious company name patterns found")
                
        except Exception as e:
            print(f"   Error analyzing company names: {e}")
        
        print(f"\n✅ Freshworks structure analysis complete!")
        
    except Exception as e:
        print(f"❌ Error during analysis: {e}")
    finally:
        input("Press Enter to close browser...")
        driver.quit()

if __name__ == "__main__":
    analyze_freshworks_structure()