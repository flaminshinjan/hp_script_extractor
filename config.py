"""
Configuration file for web scraping scripts
"""
import os
from pathlib import Path

# Base directories
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
LOGS_DIR = BASE_DIR / "logs"

# Create directories if they don't exist
DATA_DIR.mkdir(exist_ok=True)
LOGS_DIR.mkdir(exist_ok=True)

# User agent for requests
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"

# Request settings
REQUEST_TIMEOUT = 30
REQUEST_DELAY = 1  # seconds between requests

# Selenium settings
SELENIUM_TIMEOUT = 20
PAGE_LOAD_TIMEOUT = 30

# CSV settings
CSV_ENCODING = "utf-8"

# Website configurations
WEBSITES = {
    "freshworks": {
        "name": "Freshworks Partners",
        "url": "https://www.freshworks.com/partners/find-partners/",
        "output_file": "freshworks_partners.csv"
    },
    "zendesk": {
        "name": "Zendesk Partners", 
        "url": "https://www.zendesk.com/in/marketplace/partners/?regions=North+America&services=Data+Migration",
        "output_file": "zendesk_partners.csv"
    },
    "servicenow": {
        "name": "ServiceNow Partners",
        "url": "https://www.servicenow.com/partners/partner-finder.html?servicenow-partner-type=provides-implementation-services&product-line-expertise=customer-service-management%24it-service-management-pro%24it-service-management-standard",
        "output_file": "servicenow_partners.csv"
    },
    "atlassian": {
        "name": "Atlassian Partners",
        "url": "https://partnerdirectory.atlassian.com/?f_solutions=it-service-management&f_services=consulting-services,implementation-services,managed-services-support",
        "output_file": "atlassian_partners.csv"
    }
}