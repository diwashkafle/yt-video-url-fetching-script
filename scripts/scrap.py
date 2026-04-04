import requests
from bs4 import BeautifulSoup
import os
import time
import random

output_dir = "fakemayo"
os.makedirs(output_dir, exist_ok=True)

# Load cookies
def load_cookies(cookie_file):
    cookies = {}
    with open(cookie_file, 'r') as f:
        for line in f:
            if not line.startswith('#') and line.strip():
                parts = line.strip().split('\t')
                if len(parts) >= 7:
                    cookies[parts[5]] = parts[6]
    return cookies

cookies = load_cookies('cookies.txt')

headers = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

with open('urls.txt', 'r') as f:
    urls = [line.strip() for line in f if line.strip()]

print(f"Found {len(urls)} URLs to scrape")

for url in urls:
    try:
        response = requests.get(url, headers=headers, cookies=cookies)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        title = soup.find('h1')
        title_text = title.get_text(strip=True) if title else "untitled"
        
        article = soup.find('article') or soup.find('main')
        if article:
            for tag in article.find_all(['script', 'style', 'nav']):
                tag.decompose()
            content = article.get_text(separator='\n', strip=True)
        else:
            content = soup.get_text(separator='\n', strip=True)
        
        filename = title_text[:80].replace('/', '-').replace(':', '-') + '.txt'
        with open(f"{output_dir}/{filename}", 'w', encoding='utf-8') as f:
            f.write(f"TITLE: {title_text}\nURL: {url}\n\n{content}")
        
        print(f"✅ {title_text[:60]}")
        time.sleep(random.uniform(2, 4))
        
    except Exception as e:
        print(f"❌ {url} — {e}")

print(f"\nDone!")