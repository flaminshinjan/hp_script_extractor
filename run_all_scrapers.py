"""
Main script to run all partner directory scrapers
"""
import sys
import argparse
import time
from pathlib import Path
from utils import setup_logging
from config import DATA_DIR, WEBSITES

# Import all scrapers
from freshworks_scraper import scrape_freshworks_partners
from zendesk_scraper import scrape_zendesk_partners
from servicenow_scraper import scrape_servicenow_partners
from atlassian_scraper import scrape_atlassian_partners

def run_single_scraper(scraper_name: str):
    """Run a specific scraper"""
    scrapers = {
        'freshworks': scrape_freshworks_partners,
        'zendesk': scrape_zendesk_partners,
        'servicenow': scrape_servicenow_partners,
        'atlassian': scrape_atlassian_partners
    }
    
    if scraper_name not in scrapers:
        print(f"Error: Unknown scraper '{scraper_name}'")
        print(f"Available scrapers: {', '.join(scrapers.keys())}")
        return False
    
    print(f"\n{'='*50}")
    print(f"Running {scraper_name.upper()} scraper")
    print(f"{'='*50}")
    
    try:
        start_time = time.time()
        partners = scrapers[scraper_name]()
        end_time = time.time()
        
        duration = end_time - start_time
        print(f"\n✅ {scraper_name.upper()} scraper completed!")
        print(f"📊 Extracted {len(partners)} partners")
        print(f"⏱️  Duration: {duration:.2f} seconds")
        print(f"💾 Data saved to: {DATA_DIR / WEBSITES[scraper_name]['output_file']}")
        
        return True
        
    except Exception as e:
        print(f"\n❌ {scraper_name.upper()} scraper failed: {e}")
        return False

def run_all_scrapers():
    """Run all scrapers sequentially"""
    logger = setup_logging("run_all_scrapers")
    logger.info("Starting all partner scrapers")
    
    scrapers = ['freshworks', 'zendesk', 'servicenow', 'atlassian']
    results = {}
    total_partners = 0
    start_time = time.time()
    
    print("🚀 Starting all partner directory scrapers")
    print(f"📁 Output directory: {DATA_DIR}")
    print(f"🎯 Targets: {len(scrapers)} websites")
    
    for i, scraper_name in enumerate(scrapers, 1):
        print(f"\n🔄 [{i}/{len(scrapers)}] Starting {scraper_name.upper()}")
        
        success = run_single_scraper(scraper_name)
        results[scraper_name] = success
        
        if success:
            # Count partners from the CSV file
            try:
                import pandas as pd
                csv_file = DATA_DIR / WEBSITES[scraper_name]['output_file']
                if csv_file.exists():
                    df = pd.read_csv(csv_file)
                    partner_count = len(df)
                    total_partners += partner_count
                    print(f"📈 Running total: {total_partners} partners")
            except Exception as e:
                logger.error(f"Error counting partners for {scraper_name}: {e}")
        
        # Add delay between scrapers to be respectful
        if i < len(scrapers):
            print("⏸️  Waiting 10 seconds before next scraper...")
            time.sleep(10)
    
    # Summary
    end_time = time.time()
    total_duration = end_time - start_time
    
    print(f"\n{'='*60}")
    print("📋 SCRAPING SUMMARY")
    print(f"{'='*60}")
    
    successful = sum(results.values())
    failed = len(results) - successful
    
    print(f"✅ Successful: {successful}/{len(scrapers)} scrapers")
    print(f"❌ Failed: {failed}/{len(scrapers)} scrapers")
    print(f"📊 Total partners extracted: {total_partners}")
    print(f"⏱️  Total duration: {total_duration/60:.1f} minutes")
    
    print(f"\n📁 Output files:")
    for scraper_name, success in results.items():
        status = "✅" if success else "❌"
        output_file = DATA_DIR / WEBSITES[scraper_name]['output_file']
        print(f"  {status} {scraper_name}: {output_file}")
    
    if failed > 0:
        print(f"\n⚠️  {failed} scraper(s) failed. Check log files in logs/ directory for details.")
    
    logger.info(f"All scrapers completed. Success: {successful}/{len(scrapers)}, Total partners: {total_partners}")

def main():
    """Main function with argument parsing"""
    parser = argparse.ArgumentParser(description="Partner Directory Scrapers")
    parser.add_argument('--scraper', '-s', 
                       choices=['freshworks', 'zendesk', 'servicenow', 'atlassian', 'all'],
                       default='all',
                       help='Which scraper to run (default: all)')
    parser.add_argument('--list', '-l', action='store_true',
                       help='List available scrapers and their targets')
    
    args = parser.parse_args()
    
    if args.list:
        print("Available scrapers:")
        print("-" * 50)
        for name, config in WEBSITES.items():
            print(f"{name.upper()}:")
            print(f"  Target: {config['name']}")
            print(f"  URL: {config['url']}")
            print(f"  Output: {config['output_file']}")
            print()
        return
    
    # Ensure data directory exists
    DATA_DIR.mkdir(exist_ok=True)
    
    if args.scraper == 'all':
        run_all_scrapers()
    else:
        run_single_scraper(args.scraper)

if __name__ == "__main__":
    main()