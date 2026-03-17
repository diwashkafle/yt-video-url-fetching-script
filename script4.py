"""
SaaS Case Study Crawler
───────────────────────
Usage:
    python crawler.py "Notion"
    python crawler.py "Linear"
    python crawler.py "Superhuman"

What it does:
    1. Fires multiple targeted search queries about the SaaS
    2. Collects & deduplicates all URLs found
    3. Scrapes + cleans text from each page
    4. Compiles everything into a structured markdown case study

Requirements:
    pip install requests beautifulsoup4 duckduckgo-search
"""

import sys
import os
import time
import re
import textwrap
from datetime import datetime
from urllib.parse import urlparse, urljoin

import requests
from bs4 import BeautifulSoup
from ddgs import DDGS

# ─────────────────────────────────────────────────────────────
# CONFIG
# ─────────────────────────────────────────────────────────────

OUTPUT_DIR        = "case_studies"
MAX_URLS          = 30          # max pages to scrape
MAX_RESULTS_PER_Q = 5           # search results per query
MIN_TEXT_LENGTH   = 300         # skip pages with less than this many chars
REQUEST_DELAY     = 1.5         # seconds between requests (be polite)
REQUEST_TIMEOUT   = 10

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# Domains to skip (paywalls, auth walls, noise)
SKIP_DOMAINS = {
    "twitter.com", "x.com", "facebook.com", "instagram.com",
    "linkedin.com", "reddit.com", "youtube.com", "tiktok.com",
    "pinterest.com", "amazon.com", "apple.com", "play.google.com",
}

# ─────────────────────────────────────────────────────────────
# SEARCH QUERIES
# ─────────────────────────────────────────────────────────────

def build_queries(saas_name: str) -> list[str]:
    """
    Build a diverse set of search queries to cover the full story:
    founding, growth, revenue, funding, pivots, lessons.
    """
    n = saas_name
    return [
        f"{n} founder story how it started",
        f"{n} SaaS startup origin story",
        f"{n} growth story from zero to revenue",
        f"{n} first customers early traction",
        f"{n} funding rounds investors history",
        f"{n} ARR revenue milestones",
        f"{n} product market fit story",
        f"{n} pivot challenges early days",
        f"{n} CEO founder interview how they built it",
        f"{n} case study startup lessons learned",
        f"{n} indiehackers OR producthunt launch story",
        f"how {n} grew to 1 million users",
        f"{n} business model how it makes money",
        f"{n} YCombinator OR techcrunch startup story",
    ]

# ─────────────────────────────────────────────────────────────
# URL COLLECTION
# ─────────────────────────────────────────────────────────────

def collect_urls(queries: list[str]) -> list[str]:
    """Search DuckDuckGo for each query, collect unique URLs."""
    seen = set()
    urls = []

    print(f"\n[SEARCH] Running {len(queries)} queries...\n")

    with DDGS() as ddgs:
        for query in queries:
            try:
                results = ddgs.text(query, max_results=MAX_RESULTS_PER_Q, region="us-en")
                for r in results:
                    url = r.get("href", "")
                    domain = urlparse(url).netloc.replace("www.", "")

                    if not url or url in seen:
                        continue
                    if any(skip in domain for skip in SKIP_DOMAINS):
                        continue

                    seen.add(url)
                    urls.append(url)
                    print(f"  [+] {url}")

                time.sleep(REQUEST_DELAY)

            except Exception as e:
                print(f"  [WARN] Query failed: {query} → {e}")
                continue

    print(f"\n[SEARCH] Found {len(urls)} unique URLs\n")
    return urls[:MAX_URLS]

# ─────────────────────────────────────────────────────────────
# PAGE SCRAPER
# ─────────────────────────────────────────────────────────────

def scrape_page(url: str) -> dict | None:
    """Fetch a URL and extract clean text + title."""
    try:
        resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)

        if resp.status_code != 200:
            print(f"  [SKIP] {resp.status_code} → {url}")
            return None

        content_type = resp.headers.get("Content-Type", "")
        if "text/html" not in content_type:
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # Remove noise
        for tag in soup(["script", "style", "nav", "footer", "header",
                          "aside", "form", "noscript", "iframe", "ads"]):
            tag.decompose()

        # Title
        title = ""
        if soup.title:
            title = soup.title.get_text(strip=True)

        # Try to find the main content block
        main = (
            soup.find("article") or
            soup.find("main") or
            soup.find(class_=re.compile(r"post|article|content|blog|entry", re.I)) or
            soup.find("body")
        )

        if not main:
            return None

        # Extract paragraphs
        paragraphs = main.find_all(["p", "h1", "h2", "h3", "h4", "li"])
        lines = []
        for p in paragraphs:
            text = p.get_text(separator=" ", strip=True)
            if len(text) > 40:  # skip tiny fragments
                tag = p.name
                if tag in ("h1", "h2"):
                    lines.append(f"\n## {text}\n")
                elif tag in ("h3", "h4"):
                    lines.append(f"\n### {text}\n")
                else:
                    lines.append(text)

        full_text = "\n".join(lines)

        if len(full_text) < MIN_TEXT_LENGTH:
            print(f"  [SKIP] Too short ({len(full_text)} chars) → {url}")
            return None

        print(f"  [OK]   {len(full_text):,} chars → {url}")
        return {
            "url": url,
            "title": title,
            "text": full_text,
            "domain": urlparse(url).netloc.replace("www.", ""),
        }

    except Exception as e:
        print(f"  [ERR]  {url} → {e}")
        return None

# ─────────────────────────────────────────────────────────────
# SCRAPE ALL URLS
# ─────────────────────────────────────────────────────────────

def scrape_all(urls: list[str]) -> list[dict]:
    """Scrape all URLs with delay between requests."""
    print(f"[SCRAPE] Scraping {len(urls)} pages...\n")
    results = []

    for i, url in enumerate(urls, 1):
        print(f"  [{i}/{len(urls)}]", end=" ")
        data = scrape_page(url)
        if data:
            results.append(data)
        time.sleep(REQUEST_DELAY)

    print(f"\n[SCRAPE] Successfully scraped {len(results)} pages\n")
    return results

# ─────────────────────────────────────────────────────────────
# CASE STUDY BUILDER
# ─────────────────────────────────────────────────────────────

SECTIONS = {
    "founding_story": {
        "title": "Founding Story",
        "keywords": ["founded", "started", "origin", "idea", "begin", "built",
                     "created", "launched", "first version", "side project",
                     "quit job", "left", "dropped out", "garage", "bedroom"],
    },
    "problem_solution": {
        "title": "Problem & Solution",
        "keywords": ["problem", "pain point", "frustrated", "solution", "solve",
                     "needed", "existing tools", "alternative", "competitor",
                     "why we built", "market gap"],
    },
    "early_traction": {
        "title": "Early Traction & First Customers",
        "keywords": ["first customer", "early user", "beta", "waitlist", "launch",
                     "product hunt", "hacker news", "reddit", "first revenue",
                     "first sale", "early adopter", "first 100", "first 1000"],
    },
    "growth": {
        "title": "Growth Story",
        "keywords": ["growth", "grew", "scale", "users", "customers", "signups",
                     "viral", "word of mouth", "referral", "marketing", "SEO",
                     "content", "community", "channel"],
    },
    "funding": {
        "title": "Funding & Investors",
        "keywords": ["funding", "raised", "seed", "series a", "series b", "investor",
                     "VC", "venture", "bootstrapped", "revenue", "ARR", "MRR",
                     "profitable", "valuation"],
    },
    "pivots_challenges": {
        "title": "Pivots & Challenges",
        "keywords": ["pivot", "challenge", "struggle", "mistake", "failed",
                     "almost", "nearly", "rebuilt", "changed direction", "hard",
                     "difficult", "problem we faced"],
    },
    "business_model": {
        "title": "Business Model",
        "keywords": ["pricing", "revenue model", "subscription", "freemium",
                     "enterprise", "plan", "free tier", "paid", "monetize",
                     "charge", "how we make money"],
    },
    "product_market_fit": {
        "title": "Product-Market Fit",
        "keywords": ["product market fit", "PMF", "retention", "churn", "NPS",
                     "love", "aha moment", "sticky", "engagement", "daily active"],
    },
    "key_lessons": {
        "title": "Key Lessons & Advice",
        "keywords": ["lesson", "advice", "learned", "tip", "mistake", "would tell",
                     "recommend", "founder advice", "what worked", "what didn't"],
    },
}

def score_paragraph(para: str, keywords: list[str]) -> int:
    """Score a paragraph by how many section keywords it contains."""
    para_lower = para.lower()
    return sum(1 for kw in keywords if kw in para_lower)

def extract_section_content(pages: list[dict], keywords: list[str],
                             max_snippets: int = 6) -> list[dict]:
    """Pull the most relevant paragraphs for a section across all pages."""
    scored = []

    for page in pages:
        paragraphs = [p.strip() for p in page["text"].split("\n") if len(p.strip()) > 80]

        for para in paragraphs:
            score = score_paragraph(para, keywords)
            if score > 0:
                scored.append({
                    "text": para,
                    "score": score,
                    "source": page["url"],
                    "domain": page["domain"],
                })

    # Sort by relevance score, deduplicate similar content
    scored.sort(key=lambda x: x["score"], reverse=True)

    seen_starts = set()
    unique = []
    for item in scored:
        start = item["text"][:60]
        if start not in seen_starts:
            seen_starts.add(start)
            unique.append(item)
        if len(unique) >= max_snippets:
            break

    return unique

# ─────────────────────────────────────────────────────────────
# MARKDOWN WRITER
# ─────────────────────────────────────────────────────────────

def build_case_study(saas_name: str, pages: list[dict]) -> str:
    """Compile all scraped data into a structured markdown case study."""

    now = datetime.now().strftime("%B %d, %Y")
    sources = list({p["url"] for p in pages})

    lines = []

    # Header
    lines.append(f"# {saas_name}: Case Study")
    lines.append(f"\n**Generated:** {now}  ")
    lines.append(f"**Sources scraped:** {len(pages)}  ")
    lines.append(f"**Total sources found:** {len(sources)}\n")
    lines.append("---\n")

    # Table of Contents
    lines.append("## Table of Contents\n")
    for key, section in SECTIONS.items():
        lines.append(f"- [{section['title']}](#{key})")
    lines.append("\n---\n")

    # Each section
    for key, section in SECTIONS.items():
        lines.append(f"## {section['title']}\n")

        snippets = extract_section_content(pages, section["keywords"])

        if not snippets:
            lines.append("_No relevant content found for this section._\n")
        else:
            for snippet in snippets:
                # Wrap long paragraphs
                wrapped = textwrap.fill(snippet["text"], width=100)
                lines.append(wrapped)
                lines.append(f"\n> — *[{snippet['domain']}]({snippet['source']})*\n")

        lines.append("---\n")

    # All sources
    lines.append("## Sources\n")
    for i, url in enumerate(sources, 1):
        domain = urlparse(url).netloc.replace("www.", "")
        lines.append(f"{i}. [{domain}]({url})")

    lines.append("\n---")
    lines.append(f"\n*Case study auto-generated by SaaS Crawler on {now}.*")
    lines.append("*Review and edit before publishing — always verify facts from original sources.*")

    return "\n".join(lines)

# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────

def main():
    if len(sys.argv) < 2:
        print("Usage: python crawler.py \"SaaS Name\"")
        print("Example: python crawler.py \"Notion\"")
        sys.exit(1)

    saas_name = " ".join(sys.argv[1:])
    safe_name = re.sub(r"[^\w\s-]", "", saas_name).strip().replace(" ", "_").lower()

    print(f"\n{'='*60}")
    print(f"  SaaS Case Study Crawler")
    print(f"  Target: {saas_name}")
    print(f"{'='*60}")

    # Step 1: Search
    queries = build_queries(saas_name)
    urls = collect_urls(queries)

    if not urls:
        print("[ERROR] No URLs found. Try a different SaaS name.")
        sys.exit(1)

    # Step 2: Scrape
    pages = scrape_all(urls)

    if not pages:
        print("[ERROR] No pages could be scraped.")
        sys.exit(1)

    # Step 3: Build case study
    print("[BUILD] Compiling case study...\n")
    markdown = build_case_study(saas_name, pages)

    # Step 4: Save
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{OUTPUT_DIR}/{safe_name}_case_study_{timestamp}.md"

    with open(filename, "w", encoding="utf-8") as f:
        f.write(markdown)

    print(f"\n{'='*60}")
    print(f"  DONE!")
    print(f"  Pages scraped : {len(pages)}")
    print(f"  Output file   : {filename}")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()