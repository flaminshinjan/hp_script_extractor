#!/bin/bash
# Quick script to activate virtual environment and run scrapers

echo "🐍 Activating virtual environment..."
source venv/bin/activate

echo "🕷️  Available commands:"
echo "1. Run all scrapers: python3 start.py scrape"
echo "2. Run specific scraper: python3 start.py --scraper zendesk"
echo "3. Analyze data: python3 start.py analyze"
echo "4. Test setup: python3 start.py test"
echo ""
echo "💡 Virtual environment is now active. Run your command:"

# Keep shell active with virtual environment
exec bash