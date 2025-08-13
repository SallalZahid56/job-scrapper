name: Master Job Scraper
description: |
  Master Job Scraper is a Python-based tool that automatically scrapes job listings from multiple job portals — Indeed, Glassdoor, and AngelList (Wellfound) — in one run.
  It processes each site sequentially:
    1. Indeed → Scrapes multiple search links for job postings.
    2. Glassdoor → Collects jobs from configured search result pages.
    3. AngelList (Wellfound) → Gathers startup job listings.
  For each job, it extracts:
    - Job Title
    - Company Name
    - Location
    - Salary (if available)
    - Job Link

features:
  - Sequential scraping from multiple job portals
  - Randomized human-like delays to reduce blocking
  - Automatic handling of pagination
  - CSV export for each platform
  - Configurable search links via JSON file
  - Works with dynamic JavaScript-rendered pages using undetected_chromedriver

file_structure: |
  master_scraper/
  ├── master_scraper.py        # Main runner script
  ├── indeed_scraper.py        # Indeed scraping logic
  ├── glassdoor_scraper.py     # Glassdoor scraping logic
  ├── angel_scraper.py         # AngelList/Wellfound scraping logic
  ├── utils.py                 # Helper functions (delays, CSV saving, etc.)
  ├── configs/
  │   └── links_config.json    # Search URLs for each platform
  └── data/
      ├── indeed_jobs.csv
      ├── glassdoor_jobs.csv
      └── angel_jobs.csv

installation:
  steps:
    - step: Clone the repository
      command: |
        git clone https://github.com/yourusername/master-job-scraper.git
        cd master-job-scraper
    - step: Install dependencies
      command: |
        pip install -r requirements.txt
      dependencies:
        - beautifulsoup4
        - pandas
        - undetected-chromedriver
        - selenium

configuration:
  file: configs/links_config.json
  example: |
    {
      "indeed": [
        "https://ca.indeed.com/jobs?q=data+analyst&l=Canada",
        "https://ca.indeed.com/jobs?q=python+developer&l=Canada"
      ],
      "glassdoor": [
        "https://www.glassdoor.ca/Job/canada-data-analyst-jobs-SRCH_IL.0,6_IN3_KO7,19.htm"
      ],
      "angel": [
        "https://wellfound.com/role/data-analyst"
      ]
    }

usage:
  command: python master_scraper.py
  process:
    - Scrapes Indeed links first
    - Scrapes Glassdoor links second
    - Scrapes AngelList/Wellfound links third
    - Saves results into data/ as CSV files

output:
  files:
    - data/indeed_jobs.csv
    - data/glassdoor_jobs.csv
    - data/angel_jobs.csv
  columns:
    - Job Title
    - Company
    - Location
    - Salary
    - Link

notes:
  - Use reasonable delays (human_delay() is already built-in)
  - Avoid running the scraper too frequently to prevent IP blocking
  - Some job listings may not have salary information — this will appear as blank in the CSV
  - Ensure chromedriver is installed and compatible with your Chrome version

license: |
  This project is for educational and personal use only.
  Respect the terms of service of each job portal you scrape.
