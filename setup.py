"""
Setup script for Partner Directory Scrapers
"""
import os
import subprocess
import sys
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("📦 Installing Python requirements...")
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])
        print("✅ Requirements installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error installing requirements: {e}")
        return False

def create_directories():
    """Create necessary directories"""
    print("📁 Creating directories...")
    
    directories = ['data', 'logs']
    
    for directory in directories:
        Path(directory).mkdir(exist_ok=True)
        print(f"  ✅ Created/verified: {directory}/")

def check_chrome():
    """Check if Chrome is installed"""
    print("🌐 Checking Chrome installation...")
    
    chrome_paths = [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',  # macOS
        'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',    # Windows
        'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',  # Windows 32-bit
        '/usr/bin/google-chrome',  # Linux
        '/usr/bin/chromium-browser',  # Linux Chromium
    ]
    
    for path in chrome_paths:
        if os.path.exists(path):
            print(f"  ✅ Found Chrome at: {path}")
            return True
    
    # Try to run chrome command
    try:
        subprocess.run(['google-chrome', '--version'], capture_output=True, check=True)
        print("  ✅ Chrome found in PATH")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    try:
        subprocess.run(['chromium-browser', '--version'], capture_output=True, check=True)
        print("  ✅ Chromium found in PATH")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        pass
    
    print("  ⚠️  Chrome not found. Please install Google Chrome browser.")
    print("     Download from: https://www.google.com/chrome/")
    return False

def run_test_scraper():
    """Run a quick test to verify everything works"""
    print("🧪 Running quick test...")
    
    try:
        from utils import setup_selenium_driver
        
        print("  Testing Selenium setup...")
        driver = setup_selenium_driver(headless=True)
        driver.get("https://www.google.com")
        title = driver.title
        driver.quit()
        
        if "Google" in title:
            print("  ✅ Selenium test passed")
            return True
        else:
            print("  ⚠️  Selenium test failed - unexpected page title")
            return False
            
    except Exception as e:
        print(f"  ❌ Selenium test failed: {e}")
        return False

def main():
    """Main setup function"""
    print("🚀 Setting up Partner Directory Scrapers")
    print("=" * 50)
    
    success_count = 0
    total_checks = 4
    
    # Install requirements
    if install_requirements():
        success_count += 1
    
    # Create directories
    create_directories()
    success_count += 1
    
    # Check Chrome
    if check_chrome():
        success_count += 1
    
    # Run test
    if run_test_scraper():
        success_count += 1
    
    print("\n" + "=" * 50)
    print("📋 Setup Summary")
    print("=" * 50)
    
    if success_count == total_checks:
        print("✅ Setup completed successfully!")
        print("\n🎯 Next steps:")
        print("  1. Run all scrapers: python run_all_scrapers.py")
        print("  2. Run specific scraper: python run_all_scrapers.py --scraper zendesk")
        print("  3. Analyze data: python analyze_data.py")
        print("\n📖 For more information, see README.md")
    else:
        print(f"⚠️  Setup completed with issues ({success_count}/{total_checks} checks passed)")
        print("\n🔧 Please resolve the issues above before running the scrapers.")
        
        if success_count >= 2:  # At least requirements and directories are OK
            print("\n💡 You may still be able to run the scrapers if Chrome is installed.")

if __name__ == "__main__":
    main()