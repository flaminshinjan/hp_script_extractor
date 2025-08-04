"""
Test script to verify scraper functionality
"""
import sys
from pathlib import Path
from utils import setup_selenium_driver, setup_logging
from config import DATA_DIR

def test_selenium_setup():
    """Test if Selenium is properly configured"""
    print("🧪 Testing Selenium setup...")
    
    try:
        driver = setup_selenium_driver(headless=True)
        driver.get("https://httpbin.org/user-agent")
        
        # Check if page loaded
        page_source = driver.page_source
        if "User-Agent" in page_source:
            print("  ✅ Selenium is working correctly")
            success = True
        else:
            print("  ❌ Selenium test failed - page didn't load correctly")
            success = False
            
        driver.quit()
        return success
        
    except Exception as e:
        print(f"  ❌ Selenium test failed: {e}")
        return False

def test_website_accessibility():
    """Test if target websites are accessible"""
    print("🌐 Testing website accessibility...")
    
    from config import WEBSITES
    import requests
    
    results = {}
    
    for name, config in WEBSITES.items():
        try:
            response = requests.get(config['url'], timeout=10, headers={
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
            
            if response.status_code == 200:
                print(f"  ✅ {name}: Accessible (Status: {response.status_code})")
                results[name] = True
            else:
                print(f"  ⚠️  {name}: Status {response.status_code}")
                results[name] = False
                
        except Exception as e:
            print(f"  ❌ {name}: {e}")
            results[name] = False
    
    return results

def test_data_directory():
    """Test if data directory is writable"""
    print("📁 Testing data directory...")
    
    try:
        DATA_DIR.mkdir(exist_ok=True)
        
        # Test write permission
        test_file = DATA_DIR / "test_write.txt"
        test_file.write_text("test")
        test_file.unlink()  # Remove test file
        
        print("  ✅ Data directory is writable")
        return True
        
    except Exception as e:
        print(f"  ❌ Data directory test failed: {e}")
        return False

def run_quick_scraper_test():
    """Run a quick test of one scraper"""
    print("🕷️  Running quick scraper test...")
    
    try:
        # Import and test a simple function from one scraper
        from freshworks_scraper import extract_partner_info
        from selenium.webdriver.common.by import By
        
        # Test with mock element (this won't extract real data but tests the function)
        driver = setup_selenium_driver(headless=True)
        driver.get("data:text/html,<html><body><h2>Test Company</h2><p>Test description</p></body></html>")
        
        element = driver.find_element(By.TAG_NAME, "body")
        logger = setup_logging("test")
        
        # This should not crash
        result = extract_partner_info(element, driver, logger)
        driver.quit()
        
        print("  ✅ Scraper function test passed")
        return True
        
    except Exception as e:
        print(f"  ❌ Scraper test failed: {e}")
        return False

def main():
    """Run all tests"""
    print("🔍 Running scraper tests...")
    print("=" * 40)
    
    tests = [
        ("Selenium Setup", test_selenium_setup),
        ("Website Accessibility", test_website_accessibility),
        ("Data Directory", test_data_directory),
        ("Scraper Functions", run_quick_scraper_test)
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        print(f"\n{test_name}:")
        results[test_name] = test_func()
    
    # Summary
    print("\n" + "=" * 40)
    print("📋 Test Summary")
    print("=" * 40)
    
    passed = sum(isinstance(result, bool) and result for result in results.values())
    total = len([r for r in results.values() if isinstance(r, bool)])
    
    print(f"✅ Passed: {passed}/{total} tests")
    
    for test_name, result in results.items():
        if isinstance(result, bool):
            status = "✅" if result else "❌"
            print(f"  {status} {test_name}")
        elif isinstance(result, dict):
            # Website accessibility results
            website_passed = sum(result.values())
            website_total = len(result)
            print(f"  📊 {test_name}: {website_passed}/{website_total} sites accessible")
    
    if passed == total:
        print("\n🎉 All tests passed! You're ready to run the scrapers.")
    else:
        print("\n⚠️  Some tests failed. Please check the issues above.")
        
    return passed == total

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)