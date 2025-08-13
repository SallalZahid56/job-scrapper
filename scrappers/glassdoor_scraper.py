import os
import re
import time
import traceback
from datetime import datetime
from typing import Tuple, Optional, List, Dict

import pandas as pd
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

from utils import human_delay, save_to_csv  # same utils as Indeed scraper

# ---------- CONFIG ----------
CHROMEDRIVER_PATH = r"E:\Old Laptop Data\Python-script\job-scrapper\chromedriver-win32\chromedriver.exe"
GLASSDOOR_EMAIL = None
GLASSDOOR_PASSWORD = None
IMPLICIT_WAIT = 5
MAX_SHOW_MORE_CLICKS = 30
PAUSE_BETWEEN_ACTIONS = 1.0


# ---------- HELPERS ----------
def safe_text(el):
    return el.get_text(strip=True) if el else ""


def parse_salary_range(s: str) -> Tuple[Optional[int], Optional[int], str]:
    if not s or not s.strip():
        return None, None, ""
    orig = s.strip()
    s_clean = re.sub(r"\(.*?\)", "", orig).replace('\xa0', ' ').strip()
    unit = ""
    unit_match = re.search(r"(per hour|/hour|per year|per annum|year|hour|yr|annum)", s_clean, flags=re.I)
    if unit_match:
        unit = unit_match.group(0).lower()
    tokens = re.findall(r"[\$]?[\d\.,]+(?:[kKmM])?", s_clean)

    def tok_to_int(tok: str) -> Optional[int]:
        if not tok:
            return None
        t = tok.replace("$", "").replace(",", "").strip()
        mul = 1
        if t.lower().endswith("k"):
            mul = 1_000
            t = t[:-1]
        elif t.lower().endswith("m"):
            mul = 1_000_000
            t = t[:-1]
        try:
            return int(round(float(t) * mul))
        except:
            return None

    nums = [tok_to_int(t) for t in tokens if tok_to_int(t) is not None]
    if len(nums) == 1:
        return nums[0], nums[0], unit or orig
    elif len(nums) >= 2:
        return nums[0], nums[1], unit or orig
    else:
        return None, None, orig


def create_driver():
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-gpu")
    options.add_argument("--start-maximized")
    driver = uc.Chrome(driver_executable_path=CHROMEDRIVER_PATH, options=options)
    driver.implicitly_wait(IMPLICIT_WAIT)
    return driver


def click_show_more_until_end(driver):
    clicks = 0
    while clicks < MAX_SHOW_MORE_CLICKS:
        time.sleep(PAUSE_BETWEEN_ACTIONS)
        try:
            btn = None
            candidates = driver.find_elements(By.XPATH,
                "//button[contains(., 'Show more jobs') or contains(., 'Load more')]")
            if candidates:
                btn = candidates[0]
            if not btn:
                break
            driver.execute_script("arguments[0].scrollIntoView({behavior:'auto', block:'center'});", btn)
            time.sleep(0.5)
            driver.execute_script("arguments[0].click();", btn)
            clicks += 1
            time.sleep(1.0)
        except:
            break


def parse_listings_from_page(html: str, base_url: str) -> List[Dict]:
    soup = BeautifulSoup(html, "html.parser")
    results = []
    cards = soup.select("div.react-job-listing, li.jl, div.jobContainer, div.jobCard")
    for c in cards:
        try:
            title_el = c.find(["h2", "a"])
            company_el = c.find(["h3", "span"], {"data-test": "employerName"})
            loc_el = c.find(attrs={"data-test": "location"})
            sal_el = c.find(attrs={"data-test": "detailSalary"})
            title = safe_text(title_el)
            company = safe_text(company_el)
            location = safe_text(loc_el)
            salary_text = safe_text(sal_el)
            sal_low, sal_high, sal_unit = parse_salary_range(salary_text)
            job_link = None
            a = c.find("a", href=True)
            if a:
                job_link = a['href']
                if job_link.startswith("/"):
                    job_link = "https://www.glassdoor.com" + job_link
            results.append({
                "Job Title": title,
                "Company": company,
                "Location": location,
                "Salary": salary_text,
                "Salary Low": sal_low,
                "Salary High": sal_high,
                "Salary Unit": sal_unit,
                "Link": job_link
            })
        except:
            continue
    return results


# ---------- MAIN SCRAPER ----------
def scrape_glassdoor(urls):
    all_jobs = []
    driver = create_driver()

    for link in urls:
        print(f"\n🔍 Scraping Glassdoor: {link}")
        driver.get(link)
        human_delay(3, 5)
        click_show_more_until_end(driver)
        html = driver.page_source
        jobs = parse_listings_from_page(html, base_url=link)
        all_jobs.extend(jobs)

    driver.quit()

    # Save to CSV
    save_to_csv(all_jobs, "glassdoor_jobs.csv")
    print(f"✅ Glassdoor scraping complete. {len(all_jobs)} jobs saved.")


if __name__ == "__main__":
    import json
    with open("configs/links_config.json", "r") as f:
        links = json.load(f)
    if "glassdoor" in links:
        scrape_glassdoor(links["glassdoor"])
