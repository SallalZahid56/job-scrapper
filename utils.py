import time
import random
import pandas as pd
import os

def human_delay(a=1.5, b=3.5):
    """Random pause to mimic human behavior."""
    time.sleep(random.uniform(a, b))

def save_to_csv(data, filename):
    """Saves scraped jobs to CSV in data/ folder."""
    os.makedirs("data", exist_ok=True)
    path = os.path.join("data", filename)
    df = pd.DataFrame(data)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"✅ Saved {len(data)} jobs to {path}")
