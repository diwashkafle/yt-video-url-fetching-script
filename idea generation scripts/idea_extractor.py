"""
Multi-Source Micro SaaS Idea Extractor
Scrapes pain points from Reddit, HN, G2, Capterra, App Store, IndieHackers, DEV.to, Quora
Extracts clean "pain sentences" — no AI, pure keyword extraction.

Usage:
    pip install requests beautifulsoup4 rich
    python idea_extractor.py

Outputs:
    raw_pain_points.json     — everything collected
    clean_ideas.json         — deduplicated, sorted by signal strength
    ideas.txt                — plain text list, one idea per line (easy to read)
"""

import time
import json
import re
import requests
from datetime import datetime
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich import print as rprint

console = Console()
DELAY = 1.5

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# ──────────────────────────────────────────────
# PAIN POINT SENTENCE EXTRACTOR
# ──────────────────────────────────────────────

PAIN_TRIGGERS = [
    "i wish", "i'd pay", "i would pay", "someone should build",
    "why is there no", "why isn't there", "why doesn't",
    "can't find a tool", "no tool that", "no app that", "no software that",
    "looking for a tool", "is there a tool", "does anyone know a tool",
    "does anything exist", "i keep doing this manually",
    "we do this manually", "manually every week", "manually every day",
    "there should be", "nobody has built", "wish someone would build",
    "i built this because i couldn't find", "scratching my own itch",
    "pain point", "so frustrating", "so annoying", "drives me crazy",
    "waste hours", "wastes hours", "takes forever", "biggest problem is",
    "main problem is", "the problem is", "hate that i have to",
    "tired of doing", "sick of doing", "would love a way to",
    "would love a tool", "need a better way", "there has to be a better way",
    "1 star", "one star", "worst part", "biggest flaw", "missing feature",
    "lacks the ability", "can't do", "doesn't support", "no way to",
    "i miss", "we need", "please add", "feature request",
]

def extract_pain_sentences(text: str) -> list[str]:
    """Pull out sentences that contain pain trigger phrases."""
    if not text:
        return []
    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)
    pain = []
    for sentence in sentences:
        s = sentence.strip()
        if len(s) < 20 or len(s) > 500:
            continue
        if any(trigger in s.lower() for trigger in PAIN_TRIGGERS):
            pain.append(s)
    return pain


# ──────────────────────────────────────────────
# 1. REDDIT
# ──────────────────────────────────────────────

REDDIT_SUBREDDITS = [
    "SaaS", "microsaas", "indiehackers", "startups", "Entrepreneur",
    "SideProject", "nocode", "webdev", "smallbusiness", "freelance",
    "marketing", "productivity", "automation", "ecommerce", "shopify",
    "accounting", "legal", "recruiting", "sales", "CustomerService",
    "projectmanagement", "devops", "datascience", "SEO", "copywriting",
]

REDDIT_QUERIES = [
    "I wish there was a tool",
    "why is there no app for",
    "I'd pay for something that",
    "no good solution exists",
    "I keep doing this manually",
    "there should be a better way",
    "does anyone know a tool that",
    "biggest pain point",
]

def crawl_reddit() -> list[dict]:
    results = []
    seen = set()
    console.print("[bold]Reddit[/bold] crawling...")

    for sub in REDDIT_SUBREDDITS:
        for query in REDDIT_QUERIES[:3]:
            url = f"https://www.reddit.com/r/{sub}/search.json"
            params = {"q": query, "sort": "top", "limit": 8, "restrict_sr": "true", "t": "all"}
            try:
                resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
                posts = resp.json().get("data", {}).get("children", [])
                for post in posts:
                    p = post["data"]
                    post_url = f"https://reddit.com{p.get('permalink','')}"
                    if post_url in seen:
                        continue
                    seen.add(post_url)
                    full_text = p.get("title","") + " " + (p.get("selftext","") or "")
                    pain = extract_pain_sentences(full_text)
                    if pain:
                        results.append({
                            "source": "Reddit",
                            "subreddit": f"r/{p.get('subreddit', sub)}",
                            "title": p.get("title",""),
                            "url": post_url,
                            "upvotes": p.get("score", 0),
                            "pain_sentences": pain,
                            "date": datetime.fromtimestamp(p.get("created_utc",0)).strftime("%Y-%m-%d"),
                        })
            except Exception:
                pass
            time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} Reddit pain posts[/green]")
    return results


# ──────────────────────────────────────────────
# 2. HACKER NEWS
# ──────────────────────────────────────────────

HN_QUERIES = [
    "Ask HN: Is there a tool that",
    "Ask HN: Why is there no",
    "Ask HN: I wish there was",
    "pain point SaaS",
    "I built this because nothing existed",
    "Ask HN: looking for a tool",
    "missing tool developer",
    "workflow problem automation",
]

def crawl_hn() -> list[dict]:
    results = []
    seen = set()
    console.print("[bold]Hacker News[/bold] crawling...")

    for query in HN_QUERIES:
        url = f"https://hn.algolia.com/api/v1/search?query={quote_plus(query)}&tags=story&hitsPerPage=10"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            hits = resp.json().get("hits", [])
            for hit in hits:
                hn_url = f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                if hn_url in seen:
                    continue
                seen.add(hn_url)
                full_text = (hit.get("title","") or "") + " " + (hit.get("story_text","") or "")
                pain = extract_pain_sentences(full_text)
                if pain:
                    results.append({
                        "source": "Hacker News",
                        "subreddit": "HN",
                        "title": hit.get("title",""),
                        "url": hn_url,
                        "upvotes": hit.get("points", 0),
                        "pain_sentences": pain,
                        "date": (hit.get("created_at","") or "")[:10],
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} HN pain posts[/green]")
    return results


# ──────────────────────────────────────────────
# 3. G2 LOW RATINGS
# ──────────────────────────────────────────────

G2_CATEGORIES = [
    "project-management", "crm", "accounting", "email-marketing",
    "help-desk", "time-tracking", "invoicing", "hr-software",
    "social-media-management", "seo-tools", "sales-automation",
    "customer-success", "survey", "e-commerce-platforms",
]

def crawl_g2() -> list[dict]:
    results = []
    console.print("[bold]G2[/bold] crawling low ratings...")

    for category in G2_CATEGORIES:
        url = f"https://www.g2.com/categories/{category}?order=lowest_rated"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")

            # Extract review snippets
            reviews = soup.select("[itemprop='reviewBody'], .review-text, .l2")
            for review in reviews[:10]:
                text = review.get_text(strip=True)
                pain = extract_pain_sentences(text)
                if pain:
                    results.append({
                        "source": "G2",
                        "subreddit": f"G2/{category}",
                        "title": f"Low rating review — {category}",
                        "url": url,
                        "upvotes": 0,
                        "pain_sentences": pain,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} G2 pain reviews[/green]")
    return results


# ──────────────────────────────────────────────
# 4. CAPTERRA LOW RATINGS
# ──────────────────────────────────────────────

CAPTERRA_CATEGORIES = [
    "project-management", "crm-software", "accounting-software",
    "email-marketing-software", "help-desk-software", "time-tracking",
    "invoicing-software", "hr-software", "social-media-management",
]

def crawl_capterra() -> list[dict]:
    results = []
    console.print("[bold]Capterra[/bold] crawling low ratings...")

    for category in CAPTERRA_CATEGORIES:
        url = f"https://www.capterra.com/sem-compare/{category}/"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            reviews = soup.select(".review-content, .pros-cons, p")
            for review in reviews[:15]:
                text = review.get_text(strip=True)
                if len(text) < 30:
                    continue
                pain = extract_pain_sentences(text)
                if pain:
                    results.append({
                        "source": "Capterra",
                        "subreddit": f"Capterra/{category}",
                        "title": f"Review — {category}",
                        "url": url,
                        "upvotes": 0,
                        "pain_sentences": pain,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} Capterra pain reviews[/green]")
    return results


# ──────────────────────────────────────────────
# 5. INDIE HACKERS
# ──────────────────────────────────────────────

IH_QUERIES = [
    "pain point no solution",
    "I built this because",
    "wish there was a tool",
    "manual process automate",
    "underserved market",
    "scratching my own itch",
]

def crawl_indiehackers() -> list[dict]:
    results = []
    seen = set()
    console.print("[bold]Indie Hackers[/bold] crawling...")

    for query in IH_QUERIES:
        url = f"https://www.indiehackers.com/search?query={quote_plus(query)}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=15)
            soup = BeautifulSoup(resp.text, "html.parser")
            posts = soup.select(".feed-item, .post-preview, article")
            for post in posts[:8]:
                title_el = post.select_one("h2, h3, .title, a")
                text_el = post.select_one("p, .body, .content")
                title = title_el.get_text(strip=True) if title_el else ""
                text = text_el.get_text(strip=True) if text_el else ""
                link = title_el.get("href","") if title_el else ""
                if not link:
                    continue
                full_url = f"https://www.indiehackers.com{link}" if link.startswith("/") else link
                if full_url in seen:
                    continue
                seen.add(full_url)
                pain = extract_pain_sentences(title + " " + text)
                if pain:
                    results.append({
                        "source": "Indie Hackers",
                        "subreddit": "IndieHackers",
                        "title": title,
                        "url": full_url,
                        "upvotes": 0,
                        "pain_sentences": pain,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} IndieHackers pain posts[/green]")
    return results


# ──────────────────────────────────────────────
# 6. DEV.TO
# ──────────────────────────────────────────────

DEVTO_TAGS = [
    "tooling", "productivity", "devops", "automation",
    "webdev", "beginners", "discuss", "showdev",
]

def crawl_devto() -> list[dict]:
    results = []
    seen = set()
    console.print("[bold]DEV.to[/bold] crawling...")

    for tag in DEVTO_TAGS:
        url = f"https://dev.to/api/articles?tag={tag}&per_page=20&top=365"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            articles = resp.json()
            for article in articles:
                article_url = article.get("url","")
                if article_url in seen:
                    continue
                seen.add(article_url)
                full_text = (article.get("title","") or "") + " " + (article.get("description","") or "")
                pain = extract_pain_sentences(full_text)
                if pain:
                    results.append({
                        "source": "DEV.to",
                        "subreddit": f"DEV/{tag}",
                        "title": article.get("title",""),
                        "url": article_url,
                        "upvotes": article.get("positive_reactions_count", 0),
                        "pain_sentences": pain,
                        "date": (article.get("published_at","") or "")[:10],
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} DEV.to pain posts[/green]")
    return results


# ──────────────────────────────────────────────
# 7. QUORA (via Google search scrape)
# ──────────────────────────────────────────────

QUORA_QUERIES = [
    "site:quora.com why is there no tool for",
    "site:quora.com I wish there was software that",
    "site:quora.com best alternative to nothing exists",
    "site:quora.com what tool should exist for",
    "site:quora.com no good software for",
]

def crawl_quora_via_ddg() -> list[dict]:
    results = []
    seen = set()
    console.print("[bold]Quora[/bold] crawling via DuckDuckGo...")

    for query in QUORA_QUERIES:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=10)
            soup = BeautifulSoup(resp.text, "html.parser")
            for result in soup.select(".result")[:6]:
                title_el = result.select_one(".result__title a")
                snippet_el = result.select_one(".result__snippet")
                if not title_el:
                    continue
                href = title_el.get("href","")
                if "uddg=" in href:
                    from urllib.parse import urlparse, parse_qs
                    href = parse_qs(urlparse(href).query).get("uddg",[href])[0]
                if href in seen or "quora.com" not in href:
                    continue
                seen.add(href)
                text = title_el.get_text(strip=True) + " " + (snippet_el.get_text(strip=True) if snippet_el else "")
                pain = extract_pain_sentences(text)
                if pain:
                    results.append({
                        "source": "Quora",
                        "subreddit": "Quora",
                        "title": title_el.get_text(strip=True),
                        "url": href,
                        "upvotes": 0,
                        "pain_sentences": pain,
                        "date": datetime.now().strftime("%Y-%m-%d"),
                    })
        except Exception:
            pass
        time.sleep(DELAY)

    console.print(f"  [green]✓ {len(results)} Quora pain posts[/green]")
    return results


# ──────────────────────────────────────────────
# OUTPUT
# ──────────────────────────────────────────────

def deduplicate(results: list[dict]) -> list[dict]:
    seen = set()
    unique = []
    for r in results:
        key = r["url"].rstrip("/").lower()
        if key not in seen:
            seen.add(key)
            unique.append(r)
    return unique


def flatten_to_ideas(results: list[dict]) -> list[dict]:
    """Flatten pain sentences into individual idea entries."""
    ideas = []
    seen_sentences = set()
    for r in results:
        for sentence in r["pain_sentences"]:
            s = sentence.strip()
            key = s.lower()[:80]
            if key in seen_sentences:
                continue
            seen_sentences.add(key)
            ideas.append({
                "pain": s,
                "source": r["source"],
                "context": r["subreddit"],
                "title": r["title"],
                "url": r["url"],
                "upvotes": r["upvotes"],
                "date": r["date"],
            })
    # Sort by upvotes — community-validated pain > random post
    ideas.sort(key=lambda x: x["upvotes"], reverse=True)
    return ideas


def save_txt(ideas: list[dict], filepath: str):
    """Save plain text — one pain point per line, easy to read."""
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("MICRO SAAS PAIN POINTS & IDEAS\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}\n")
        f.write(f"Total: {len(ideas)}\n")
        f.write("=" * 80 + "\n\n")
        for i, idea in enumerate(ideas, 1):
            f.write(f"{i}. {idea['pain']}\n")
            f.write(f"   Source: {idea['source']} | {idea['context']} | {idea['upvotes']} upvotes\n")
            f.write(f"   URL: {idea['url']}\n\n")
    console.print(f"[green]✓ Plain text saved → {filepath}[/green]")


def display_top(ideas: list[dict], n: int = 20):
    table = Table(title=f"💡 Top {n} Pain Points (sorted by community upvotes)", show_lines=True, header_style="bold cyan")
    table.add_column("#", width=3, style="dim")
    table.add_column("Source", width=14, style="magenta")
    table.add_column("Pain Point", width=65, style="white")
    table.add_column("👍", width=7, justify="right")

    for i, idea in enumerate(ideas[:n], 1):
        table.add_row(
            str(i),
            f"{idea['source']}\n[dim]{idea['context']}[/dim]",
            idea["pain"][:120] + ("…" if len(idea["pain"]) > 120 else ""),
            str(idea["upvotes"]) if idea["upvotes"] else "—",
        )
    console.print(table)


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def main():
    console.print("\n[bold cyan]💡 Multi-Source Micro SaaS Pain Point Extractor[/bold cyan]")
    console.print("[dim]Reddit · Hacker News · G2 · Capterra · IndieHackers · DEV.to · Quora[/dim]\n")

    all_raw = []

    all_raw += crawl_reddit()
    all_raw += crawl_hn()
    all_raw += crawl_g2()
    all_raw += crawl_capterra()
    all_raw += crawl_indiehackers()
    all_raw += crawl_devto()
    all_raw += crawl_quora_via_ddg()

    all_raw = deduplicate(all_raw)

    # Save raw
    with open("raw_pain_points.json", "w") as f:
        json.dump(all_raw, f, indent=2, ensure_ascii=False)
    console.print(f"\n[green]✓ Raw data saved → raw_pain_points.json ({len(all_raw)} posts)[/green]")

    # Flatten to individual pain sentences
    ideas = flatten_to_ideas(all_raw)
    console.print(f"[bold green]Total unique pain sentences extracted: {len(ideas)}[/bold green]\n")

    # Save JSON
    with open("clean_ideas.json", "w") as f:
        json.dump(ideas, f, indent=2, ensure_ascii=False)
    console.print("[green]✓ Clean ideas saved → clean_ideas.json[/green]")

    # Save plain text
    save_txt(ideas, "ideas.txt")

    # Display top 20
    display_top(ideas, n=20)

    console.print("\n[bold]Output files:[/bold]")
    console.print("  raw_pain_points.json  — full post data from all sources")
    console.print("  clean_ideas.json      — individual pain sentences with source")
    console.print("  ideas.txt             — plain text list, easy to read through")


if __name__ == "__main__":
    main()