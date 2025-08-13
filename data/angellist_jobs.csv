import time
import pandas as pd
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options

# --- Config Paths ---
chrome_driver_path = r'E:\Old Laptop Data\Python-script\chromedriver-win32\chromedriver.exe'
output_csv_path = r'E:\Old Laptop Data\Python-script\angel_jobs.csv'
url = "https://angel.co/jobs"

# --- Setup ---
options = Options()
options.add_argument("--start-maximized")
options.add_argument("--disable-blink-features=AutomationControlled")

service = Service(chrome_driver_path)
driver = webdriver.Chrome(service=service, options=options)

try:
    driver.get(url)
    print("⏳ Waiting for initial content to load...")
    time.sleep(5)

    # --- Scroll until all jobs are loaded ---
    last_height = driver.execute_script("return document.body.scrollHeight")
    while True:
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(3)
        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break
        last_height = new_height

    print("✅ All jobs loaded. Parsing HTML...")

    # --- Parse HTML ---
    soup = BeautifulSoup(driver.page_source, "lxml")
    jobs_data = []

    job_cards = soup.select("div.ml-4.flex-1")
    for job in job_cards:
        try:
            title = job.select_one("div.mb-1 a").get_text(strip=True)
            company = job.select_one("div.text-sm span").get_text(strip=True)
            details = job.select("div.text-sm span")[1].get_text(strip=True).split(" • ")

            location = details[1] if len(details) > 1 else ""
            salary = details[2] if len(details) > 2 else ""
            equity = details[3] if len(details) > 3 else ""
            posted = details[-1] if details else ""

            jobs_data.append({
                "Job Title": title,
                "Company": company,
                "Location": location,
                "Salary": salary,
                "Equity": equity,
                "Posted": posted
            })
        except Exception as e:
            print("⚠️ Error parsing job:", e)

    # --- Save to CSV ---
    df = pd.DataFrame(jobs_data)
    df.to_csv(output_csv_path, index=False, encoding="utf-8-sig")
    print(f"📁 Scraping complete! Data saved to {output_csv_path}")

finally:
    driver.quit()
