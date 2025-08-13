import json
from scrappers.indeed_scraper import scrape_indeed
from scrappers.glassdoor_scraper import scrape_glassdoor

print("🚀 Starting Job Scraper...\n")

with open("configs/links_config.json", "r") as f:
    links = json.load(f)

if "indeed" in links:
    scrape_indeed(links["indeed"])

if "glassdoor" in links:
    scrape_glassdoor(links["glassdoor"])

print("\n🎯 All scraping tasks completed!")
