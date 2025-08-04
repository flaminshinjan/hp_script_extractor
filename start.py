#!/usr/bin/env python3
"""
Quick start script for Partner Directory Scrapers
"""
import sys
import argparse
from pathlib import Path

def main():
    """Main function with user-friendly interface"""
    
    print("🕷️  Partner Directory Scrapers")
    print("=" * 40)
    print("Extract partner data from major service provider directories")
    print()
    
    parser = argparse.ArgumentParser(description="Partner Directory Scrapers")
    parser.add_argument('action', nargs='?', default='menu',
                       choices=['setup', 'test', 'scrape', 'analyze', 'menu'],
                       help='Action to perform')
    parser.add_argument('--scraper', '-s', 
                       choices=['freshworks', 'zendesk', 'servicenow', 'atlassian'],
                       help='Specific scraper to run')
    
    args = parser.parse_args()
    
    if args.action == 'menu' or len(sys.argv) == 1:
        show_menu()
    elif args.action == 'setup':
        run_setup()
    elif args.action == 'test':
        run_tests()
    elif args.action == 'scrape':
        run_scrapers(args.scraper)
    elif args.action == 'analyze':
        run_analysis()

def show_menu():
    """Show interactive menu"""
    while True:
        print("\n📋 Available Actions:")
        print("1. 🛠️  Setup (install dependencies & check system)")
        print("2. 🧪 Test (verify everything works)")
        print("3. 🕷️  Scrape (extract partner data)")
        print("4. 📊 Analyze (analyze extracted data)")
        print("5. ❌ Exit")
        
        choice = input("\nSelect an option (1-5): ").strip()
        
        if choice == '1':
            run_setup()
        elif choice == '2':
            run_tests()
        elif choice == '3':
            scraper_menu()
        elif choice == '4':
            run_analysis()
        elif choice == '5':
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid choice. Please select 1-5.")

def scraper_menu():
    """Show scraper selection menu"""
    print("\n🕷️  Scraper Options:")
    print("1. 🌟 All scrapers (recommended)")
    print("2. 🔹 Freshworks partners")
    print("3. 🔹 Zendesk partners")
    print("4. 🔹 ServiceNow partners")
    print("5. 🔹 Atlassian partners")
    print("6. ⬅️  Back to main menu")
    
    choice = input("\nSelect scraper (1-6): ").strip()
    
    if choice == '1':
        run_scrapers(None)
    elif choice == '2':
        run_scrapers('freshworks')
    elif choice == '3':
        run_scrapers('zendesk')
    elif choice == '4':
        run_scrapers('servicenow')
    elif choice == '5':
        run_scrapers('atlassian')
    elif choice == '6':
        return
    else:
        print("❌ Invalid choice. Please select 1-6.")

def run_setup():
    """Run setup script"""
    print("\n🛠️  Running setup...")
    try:
        import setup
        setup.main()
    except ImportError:
        print("❌ Setup script not found. Please ensure setup.py exists.")

def run_tests():
    """Run test script"""
    print("\n🧪 Running tests...")
    try:
        import test_scrapers
        test_scrapers.main()
    except ImportError:
        print("❌ Test script not found. Please ensure test_scrapers.py exists.")

def run_scrapers(specific_scraper=None):
    """Run scrapers"""
    print(f"\n🕷️  Running scrapers...")
    
    try:
        import run_all_scrapers
        
        if specific_scraper:
            print(f"Running {specific_scraper} scraper...")
            run_all_scrapers.run_single_scraper(specific_scraper)
        else:
            print("Running all scrapers...")
            run_all_scrapers.run_all_scrapers()
            
    except ImportError as e:
        if "selenium" in str(e) or "pandas" in str(e) or "requests" in str(e):
            print("❌ Required packages not installed!")
            print("🛠️  Please run setup first:")
            print("   python3 start.py setup")
            print("   OR")
            print("   pip3 install -r requirements.txt")
        else:
            print("❌ Scraper scripts not found. Please ensure all scraper files exist.")
            print(f"   Import error: {e}")
    except Exception as e:
        print(f"❌ Error running scrapers: {e}")

def run_analysis():
    """Run data analysis"""
    print("\n📊 Running data analysis...")
    
    # Check if data files exist
    data_dir = Path("data")
    if not data_dir.exists() or not any(data_dir.glob("*.csv")):
        print("⚠️  No data files found. Please run scrapers first.")
        return
    
    try:
        import analyze_data
        analyze_data.main()
    except ImportError:
        print("❌ Analysis script not found. Please ensure analyze_data.py exists.")
    except Exception as e:
        print(f"❌ Error running analysis: {e}")

if __name__ == "__main__":
    main()