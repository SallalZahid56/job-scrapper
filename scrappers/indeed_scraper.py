import time
from bs4 import BeautifulSoup
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import undetected_chromedriver as uc
from utils import human_delay, save_to_csv

def scrape_indeed(urls):
    all_jobs = []

    # Chrome setup
    options = uc.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-blink-features=AutomationControlled")
    driver = uc.Chrome(options=options)
    wait = WebDriverWait(driver, 20)

    for link in urls:
        print(f"\n🔍 Scraping: {link}")
        driver.get(link)
        human_delay(3, 5)

        page = 1
        while True:
            print(f"📄 Page {page}...")
            soup = BeautifulSoup(driver.page_source, "html.parser")

            # This catches most job listing blocks (sponsored, organic, etc.)
            job_cards = soup.find_all("div", class_="job_seen_beacon")

            for job in job_cards:
                # Job title
                title_elem = job.find("h2", class_="jobTitle")
                if title_elem:
                    # Sometimes jobTitle contains nested spans with "new" or "urgent"
                    link_tag = title_elem.find("a", href=True)
                    title_text = link_tag.get_text(strip=True) if link_tag else title_elem.get_text(strip=True)
                else:
                    title_text = None

                # Company (multiple possible patterns)
                company_elem = job.find("span", class_="companyName") \
                               or job.find("span", attrs={"data-testid": "company-name"}) \
                               or job.find("a", class_="companyOverviewLink")
                company_text = company_elem.get_text(strip=True) if company_elem else None

                # Location
                location_elem = job.find("div", class_="companyLocation") \
                                 or job.find("div", attrs={"data-testid": "text-location"})
                location_text = location_elem.get_text(strip=True) if location_elem else None

                # Salary (Indeed shows it in multiple elements)
                salary_elem = job.find("div", class_="salary-snippet") \
                               or job.find("div", class_="attribute_snippet") \
                               or job.find("span", class_="estimated-salary")
                salary_text = salary_elem.get_text(strip=True) if salary_elem else None

                # Date posted
                date_elem = job.find("span", class_="date") \
                             or job.find("span", attrs={"data-testid": "myJobsStateDate"})
                date_text = date_elem.get_text(strip=True) if date_elem else None

                # Job link (always needs absolute URL)
                link_elem = job.find("a", href=True)
                job_link = None
                if link_elem:
                    job_link = link_elem["href"]
                    if job_link.startswith("/"):
                        job_link = "https://ca.indeed.com" + job_link

                all_jobs.append({
                    "Job Title": title_text,
                    "Company": company_text,
                    "Location": location_text,
                    "Salary": salary_text,
                    "Date Posted": date_text,
                    "Link": job_link
                })

            # Go to next page if available
            try:
                next_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, 'a[aria-label="Next"]')))
                next_button.click()
                page += 1
                human_delay(4, 6)
            except:
                print("✅ No more pages for this search.")
                break

    driver.quit()
    save_to_csv(all_jobs, "indeed_jobs.csv")
