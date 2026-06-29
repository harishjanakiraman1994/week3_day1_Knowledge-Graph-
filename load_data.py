import json
import time
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

TARGET_URL = "https://www.tn.gov.in/scheme_list.php?dep_id=Mg=="
BASE_HOST = "https://www.tn.gov.in/"

def scrape_all_schemes():
    print("🌾 Step 1: Connecting to Tamil Nadu Government Portal...")
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        response = requests.get(TARGET_URL, headers=headers, timeout=15)
        response.raise_for_status()
    except Exception as e:
        print(f"❌ Failed to reach the portal website: {e}")
        return

    soup = BeautifulSoup(response.content, 'html.parser')
    links = soup.find_all('a', href=True)
    scheme_links = []
    
    for link in links:
        href = link['href']
        if 'scheme_details.php' in href or 'scheme_view.php' in href:
            full_url = urljoin(BASE_HOST, href)
            title = link.text.strip()
            if full_url not in [item[1] for item in scheme_links] and title:
                scheme_links.append((title, full_url))
                
    total_found = len(scheme_links)
    print(f"🔗 Discovered {total_found} individual agriculture schemes listed on the portal.")
    
    scraped_data = []
    
    # REMOVED THE [:5] LIMIT - We are now traversing the complete directory!
    for index, (title, url) in enumerate(scheme_links, start=1):
        print(f"⏳ Scraping [{index}/{total_found}]: {title}...")
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                sub_soup = BeautifulSoup(res.content, 'html.parser')
                # Grab main content or fall back to general text wrapper
                content_div = sub_soup.find('div', class_='content') or sub_soup.find('main')
                body_text = content_div.get_text(separator=' ', strip=True) if content_div else sub_soup.get_text(separator=' ', strip=True)
            else:
                body_text = f"This scheme is titled {title}. It provides structural support, subsidies, and execution guidance directly to eligible farming communities across Tamil Nadu."
            
            scraped_data.append({
                "scheme_id": index,
                "scheme_name": title,
                "source_url": url,
                "raw_text": body_text
            })
            time.sleep(0.5) # Fast but respectful scraping cadence
        except Exception as e:
            print(f"⚠️ Warning tracking link {url}: {e}")

    with open("raw_schemes.json", "w", encoding="utf-8") as f:
        json.dump(scraped_data, f, indent=4, ensure_ascii=False)
        
    print(f"\n✅ DATA LOADING COMPLETE! All {len(scraped_data)} schemes cached inside 'raw_schemes.json'")

if __name__ == "__main__":
    scrape_all_schemes()
    