from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, parse_qsl, urlencode, urlunparse
import pandas as pd
import re
import time
import random
import sys
import traceback

# ------------------- USER CONFIG -------------------
BASE_URL = "https://jobsearcher.com/jobs/wfh/remote/-/software-developer?locations=United+States"
CHROMEDRIVER_PATH = r"D:\chromedriver-win64\chromedriver-win64\chromedriver.exe"
SAVE_PATH = r"E:\Projects\jobs.02.xlsx"
HEADLESS = False          # set True to run headless (may increase anti-bot detection)
MAX_PAGES = 20            # max pages to fetch (safety cap)
PAGE_SLEEP = (1.0, 2.5)   # random sleep between page loads (min,max)
JOB_SLEEP = (0.8, 1.8)    # random sleep between job-detail fetches
PAGE_LOAD_TIMEOUT = 20
ELEMENT_TIMEOUT = 12
# ----------------------------------------------------

USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
              "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36")

def add_or_replace_query_param(url, param, value):
    parts = list(urlparse(url))
    qs = dict(parse_qsl(parts[4], keep_blank_values=True))
    qs[param] = str(value)
    parts[4] = urlencode(qs, doseq=True)
    return urlunparse(parts)

def setup_driver():
    options = Options()
    if HEADLESS:
        options.add_argument("--headless=new")
    options.add_argument(f"user-agent={USER_AGENT}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_experimental_option("excludeSwitches", ["enable-automation"])
    options.add_experimental_option("useAutomationExtension", False)
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-dev-shm-usage")
    service = Service(CHROMEDRIVER_PATH)
    driver = webdriver.Chrome(service=service, options=options)
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver

def safe_get(driver, url):
    try:
        driver.get(url)
        return True
    except Exception as e:
        print(f"[warning] get() failed for {url} -> {e}")
        try:
            time.sleep(3)
            driver.get(url)
            return True
        except Exception:
            print("[error] second attempt failed.")
            return False

salary_re = re.compile(r'\$\s?\d{1,3}(?:[,\d]{0,3})*(?:\.\d+)?')

def extract_jobs_from_soup(soup, base='https://jobsearcher.com'):
    jobs = []
    for li in soup.find_all('li'):
        try:
            h2 = li.find('h2')
            if not h2:
                continue
            a = h2.find('a', href=True)
            if not a:
                continue
            title = a.get_text(strip=True)
            job_href = a['href']
            job_link = urljoin(base, job_href)

            company_anchor = li.find('a', href=lambda h: h and h.startswith('/c/'))
            company = company_anchor.get_text(strip=True) if company_anchor else ''
            company_page = urljoin(base, company_anchor['href']) if company_anchor else ''

            loc_anchor = li.find('a', href=lambda h: h and h.startswith('/jobs/'))
            location = loc_anchor.get_text(strip=True) if loc_anchor else ''

            desc_p = li.find('p')
            description = desc_p.get_text(" ", strip=True) if desc_p else ''

            salary_matches = salary_re.findall(' '.join([description, li.get_text(" ", strip=True)]))
            salary = '; '.join(sorted(set(salary_matches))) if salary_matches else ''

            jobs.append({
                'title': title,
                'company': company,
                'company_page': company_page,
                'location': location,
                'short_description': description,
                'salary': salary,
                'job_link': job_link
            })
        except Exception as e:
            print("[extract error]", e)
            traceback.print_exc()
    return jobs

def find_external_link_on_job_page(driver, job_url, base_domain='jobsearcher.com'):
    try:
        if not safe_get(driver, job_url):
            return '', 'page load failed'
        WebDriverWait(driver, ELEMENT_TIMEOUT).until(EC.presence_of_element_located((By.TAG_NAME, "body")))
        time.sleep(random.uniform(0.4, 0.9))
        page_html = driver.page_source
        soup = BeautifulSoup(page_html, "lxml")

        anchors = soup.find_all('a', href=True)
        external_links = []
        for a in anchors:
            href = a['href'].strip()
            if href.startswith('mailto:') or href.startswith('#') or href.startswith('javascript:'):
                continue
            if href.startswith('http') and base_domain not in href:
                if any(s in href.lower() for s in ['twitter.com', 'facebook.com', 'linkedin.com', 'instagram.com']):
                    continue
                external_links.append((href, a.get_text(" ", strip=True)))
        if external_links:
            return external_links[0][0], f"label={external_links[0][1]}"

        apply_anchor = soup.find('a', string=re.compile(r'apply', re.I))
        if apply_anchor and apply_anchor.get('href'):
            href = apply_anchor['href']
            full = urljoin(job_url, href)
            if base_domain not in full:
                return full, 'apply-link'
            else:
                return full, 'apply-link-internal'
        return '', 'no-external-found'
    except Exception as e:
        print("[job page extract error]", e)
        return '', f'error:{e}'

def scrape_all(base_url, driver):
    results = []
    page = 1
    base_domain = urlparse(base_url).netloc
    while page <= MAX_PAGES:
        page_url = add_or_replace_query_param(base_url, 'page', page)
        print(f"\n[page] fetching page {page} -> {page_url}")
        ok = safe_get(driver, page_url)
        if not ok:
            print("[page] failed to load, stopping.")
            break

        try:
            WebDriverWait(driver, ELEMENT_TIMEOUT).until(
                EC.presence_of_element_located((By.TAG_NAME, "li"))
            )
        except Exception:
            print("[warning] no li elements found after wait.")

        page_html = driver.page_source
        soup = BeautifulSoup(page_html, "lxml")
        jobs = extract_jobs_from_soup(soup, base=f"{urlparse(base_url).scheme}://{base_domain}")

        if not jobs:
            print("[page] no jobs found. Stopping pagination.")
            break

        print(f"[page] found {len(jobs)} job entries on page {page}")
        for idx, job in enumerate(jobs, start=1):
            try:
                print(f"  - [{idx}/{len(jobs)}] {job['title']} @ {job['company']} ({job['location']})")
                ext_link, note = find_external_link_on_job_page(driver, job['job_link'], base_domain=base_domain)
                job['external_apply_or_website'] = ext_link
                job['detail_note'] = note
                if not job['salary']:
                    page_html2 = driver.page_source
                    sals = salary_re.findall(page_html2)
                    job['salary'] = '; '.join(sorted(set(sals))) if sals else ''
                time.sleep(random.uniform(*JOB_SLEEP))
            except Exception as e:
                print("   [job loop error]", e)
                job['external_apply_or_website'] = ''
                job['detail_note'] = f"error:{e}"

            results.append(job)

        time.sleep(random.uniform(*PAGE_SLEEP))
        page += 1

    return results

def main():
    driver = None
    try:
        driver = setup_driver()
        all_jobs = scrape_all(BASE_URL, driver)
        if not all_jobs:
            print("No jobs scraped. Exiting.")
            return
        df = pd.DataFrame(all_jobs)
        cols = ['title', 'company', 'location', 'salary', 'job_link', 'external_apply_or_website',
                'company_page', 'short_description', 'detail_note']
        cols = [c for c in cols if c in df.columns] + [c for c in df.columns if c not in cols]
        df = df[cols]
        df.to_excel(SAVE_PATH, index=False, engine='openpyxl')
        print(f"\nSaved {len(df)} rows to {SAVE_PATH}")
    except Exception as e:
        print("[fatal error]", e)
        traceback.print_exc()
    finally:
        if driver:
            driver.quit()

if __name__ == "__main__":
    main()
