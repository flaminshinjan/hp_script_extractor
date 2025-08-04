# Partner Directory Scrapers

A collection of web scrapers to extract partner information from various service provider directories.

## Target Websites

1. **Freshworks Partners** - Service partners (count varies)
2. **Zendesk Partners** - Data Migration services in North America (~50 companies)
3. **ServiceNow Partners** - Implementation services (~186 companies)
4. **Atlassian Partners** - IT service management consulting services (~268 companies)

## Features

- ✅ Selenium-based web scraping for dynamic content
- ✅ Robust error handling and retry logic
- ✅ Configurable delays to respect rate limits
- ✅ CSV output with clean, structured data
- ✅ Comprehensive logging for debugging
- ✅ Individual and batch scraper execution
- ✅ Progress tracking with progress bars
- ✅ Duplicate removal and data cleaning

## Installation

1. **Clone or download the project files**

2. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Chrome browser** (required for Selenium)
   - The scrapers use Chrome WebDriver which will be auto-installed

## Usage

### Run All Scrapers
```bash
python run_all_scrapers.py
```

### Run Individual Scrapers
```bash
# Run specific scraper
python run_all_scrapers.py --scraper freshworks
python run_all_scrapers.py --scraper zendesk
python run_all_scrapers.py --scraper servicenow
python run_all_scrapers.py --scraper atlassian

# Or run individual scripts directly
python freshworks_scraper.py
python zendesk_scraper.py
python servicenow_scraper.py
python atlassian_scraper.py
```

### List Available Scrapers
```bash
python run_all_scrapers.py --list
```

## Output

All scraped data is saved in the `data/` directory as CSV files:

- `data/freshworks_partners.csv`
- `data/zendesk_partners.csv`
- `data/servicenow_partners.csv`
- `data/atlassian_partners.csv`

### CSV Columns

Each CSV file contains the following columns (where available):

| Column | Description |
|--------|-------------|
| name | Company/partner name |
| description | Company description or summary |
| website | Partner website URL |
| location | Geographic location/region |
| services | Services offered or specializations |
| certification | Partner tier/certification level |
| company_size | Company size indicator |
| source | Source website (Freshworks, Zendesk, etc.) |

## Configuration

### Settings
Key settings can be modified in `config.py`:

- `REQUEST_DELAY`: Delay between requests (default: 1 second)
- `SELENIUM_TIMEOUT`: Maximum wait time for elements (default: 20 seconds)
- `USER_AGENT`: Browser user agent string

### Headless Mode
To run scrapers in headless mode (no browser window), edit the scraper files and change:
```python
driver = setup_selenium_driver(headless=True)  # Change to True
```

## Logging

Detailed logs are saved in the `logs/` directory:
- `logs/freshworks_scraper.log`
- `logs/zendesk_scraper.log`
- `logs/servicenow_scraper.log`
- `logs/atlassian_scraper.log`
- `logs/run_all_scrapers.log`

## Best Practices Implemented

1. **Respectful Scraping**
   - Random delays between requests
   - Rate limiting to avoid overwhelming servers
   - User-agent rotation

2. **Robust Error Handling**
   - Graceful handling of missing elements
   - Retry logic for failed requests
   - Detailed error logging

3. **Data Quality**
   - Text cleaning and normalization
   - Duplicate removal
   - Data validation

4. **Maintainability**
   - Modular code structure
   - Configurable settings
   - Comprehensive documentation

## Troubleshooting

### Common Issues

1. **Chrome WebDriver Issues**
   ```bash
   # The webdriver-manager should handle this automatically
   # If issues persist, try updating Chrome browser
   ```

2. **Timeout Errors**
   - Increase `SELENIUM_TIMEOUT` in `config.py`
   - Check internet connection
   - Some websites may be slow to load

3. **No Data Extracted**
   - Websites may have changed their structure
   - Check logs for specific error messages
   - Try running in non-headless mode to see what's happening

4. **Bot Detection**
   - Increase delays in `config.py`
   - Some sites may have anti-bot measures
   - Try running at different times

### Debug Mode

To see the browser in action (non-headless mode), edit the scraper files:
```python
driver = setup_selenium_driver(headless=False)
```

## Performance

Expected execution times:
- Freshworks: 2-5 minutes
- Zendesk: 3-7 minutes
- ServiceNow: 5-15 minutes (largest dataset)
- Atlassian: 5-15 minutes (largest dataset)
- **Total: 15-40 minutes for all scrapers**

## Legal Considerations

- ✅ Scrapers respect `robots.txt` where possible
- ✅ Rate limiting implemented to avoid overwhelming servers
- ✅ Only public directory information is extracted
- ⚠️ Always verify compliance with website terms of service
- ⚠️ Use responsibly and ethically

## Support

If you encounter issues:

1. Check the log files in `logs/` directory
2. Verify all dependencies are installed correctly
3. Ensure Chrome browser is installed and up to date
4. Try running individual scrapers to isolate issues

## File Structure

```
hp_script_extractor/
├── config.py              # Configuration settings
├── utils.py               # Utility functions
├── requirements.txt       # Python dependencies
├── run_all_scrapers.py   # Main runner script
├── freshworks_scraper.py # Freshworks scraper
├── zendesk_scraper.py    # Zendesk scraper
├── servicenow_scraper.py # ServiceNow scraper
├── atlassian_scraper.py  # Atlassian scraper
├── data/                 # Output CSV files
├── logs/                 # Log files
└── README.md            # This file
```