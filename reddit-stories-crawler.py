"""
Distribution Channel Playbook Resource Crawler
Crawls Reddit and niche communities for:
  1. Resources/guides about distribution channel strategy (to research your playbook)
  2. Real success story posts — founders sharing what actually worked on Reddit as a channel

Usage:
    pip install requests beautifulsoup4 rich
    python crawl_distribution_resources.py

Outputs:
    distribution_resources.json   — guides, frameworks, articles
    reddit_success_stories.json   — raw real posts from founders who used Reddit as a channel
"""

import os
import time
import json
import requests
from datetime import datetime
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

console = Console()

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

SEARCH_QUERIES = [
    "distribution channel playbook",
    "go-to-market distribution strategy",
    "distribution channel strategy template",
    "GTM playbook distribution",
    "channel partner playbook",
    "sales channel strategy guide",
    "distribution channel framework startup",
]

REDDIT_SUBREDDITS = [
    "startups",
    "Entrepreneur",
    "marketing",
    "sales",
    "SaaS",
    "growthmarketing",
    "venturecapital",
    "smallbusiness",
    "ProductManagement",
    "b2b",
    "GrowthHacking",
    "DigitalMarketing",
]

# Queries specifically to find real success stories — founders sharing what worked
SUCCESS_STORY_QUERIES = [
    "how I got my first users from Reddit",
    "Reddit drove all my early traction",
    "launched on Reddit and got",
    "posted on Reddit went viral",
    "Reddit community growth marketing",
    "how we used Reddit to grow",
    "Reddit as a marketing channel",
    "niche subreddit launch traction",
    "Reddit post blew up product",
    "community marketing Reddit worked",
    "how I found customers on Reddit",
    "Reddit AMA growth users",
]

# Subreddits where founders openly share what worked
SUCCESS_STORY_SUBREDDITS = [
    "startups",
    "Entrepreneur",
    "SaaS",
    "indiehackers",
    "growthmarketing",
    "GrowthHacking",
    "IMadeThis",
    "alphaandbeta",
    "learnprogramming",
    "webdev",
    "smallbusiness",
    "sidehustle",
]

NICHE_COMMUNITIES = {
    "Hacker News": "https://hn.algolia.com/api/v1/search?query={query}&tags=story",
    "Indie Hackers (search)": "https://www.indiehackers.com/search?query={query}",
    "Product Hunt": "https://www.producthunt.com/search?q={query}",
}

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (compatible; DistributionPlaybookCrawler/1.0; "
        "research purposes)"
    )
}

OUTPUT_FILE = "distribution_resources.json"
RATE_LIMIT_DELAY = 1.5  # seconds between requests


# ──────────────────────────────────────────────
# REDDIT CRAWLER (no auth — public JSON API)
# ──────────────────────────────────────────────

def search_reddit_public(query: str, subreddit: str = None, limit: int = 10) -> list[dict]:
    """Search Reddit using the public JSON API (no credentials needed)."""
    results = []
    if subreddit:
        url = f"https://www.reddit.com/r/{subreddit}/search.json"
    else:
        url = "https://www.reddit.com/search.json"

    params = {
        "q": query,
        "sort": "relevance",
        "limit": limit,
        "type": "link",
        "restrict_sr": "true" if subreddit else "false",
        "t": "all",
    }

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        posts = data.get("data", {}).get("children", [])

        for post in posts:
            p = post["data"]
            score = p.get("score", 0)
            if score < 5:
                continue  # skip low-signal posts
            results.append({
                "source": f"Reddit r/{p.get('subreddit', subreddit or 'unknown')}",
                "title": p.get("title", ""),
                "url": f"https://reddit.com{p.get('permalink', '')}",
                "score": score,
                "comments": p.get("num_comments", 0),
                "created": datetime.fromtimestamp(p.get("created_utc", 0)).strftime("%Y-%m-%d"),
                "snippet": (p.get("selftext", "") or "")[:200].strip() or "[link post]",
                "type": "reddit_post",
            })
    except Exception as e:
        console.print(f"  [yellow]⚠ Reddit ({subreddit or 'global'}) error: {e}[/yellow]")

    return results


def crawl_reddit(queries: list[str], subreddits: list[str]) -> list[dict]:
    """Crawl Reddit across multiple subreddits and queries."""
    all_results = []
    seen_urls = set()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Crawling Reddit...", total=None)

        # Global search first
        for query in queries[:3]:  # limit global searches
            progress.update(task, description=f"Reddit global: '{query}'")
            results = search_reddit_public(query, subreddit=None, limit=5)
            for r in results:
                if r["url"] not in seen_urls:
                    seen_urls.add(r["url"])
                    all_results.append(r)
            time.sleep(RATE_LIMIT_DELAY)

        # Subreddit-specific search
        for sub in subreddits:
            for query in queries[:2]:  # 2 queries per subreddit
                progress.update(task, description=f"r/{sub}: '{query}'")
                results = search_reddit_public(query, subreddit=sub, limit=5)
                for r in results:
                    if r["url"] not in seen_urls:
                        seen_urls.add(r["url"])
                        all_results.append(r)
                time.sleep(RATE_LIMIT_DELAY)

    return all_results


# ──────────────────────────────────────────────
# HACKER NEWS CRAWLER
# ──────────────────────────────────────────────

def crawl_hacker_news(queries: list[str]) -> list[dict]:
    """Search Hacker News via Algolia API."""
    results = []
    seen = set()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Crawling Hacker News...", total=None)

        for query in queries:
            progress.update(task, description=f"HN: '{query}'")
            url = f"https://hn.algolia.com/api/v1/search?query={quote_plus(query)}&tags=story&hitsPerPage=8"
            try:
                resp = requests.get(url, headers=HEADERS, timeout=10)
                resp.raise_for_status()
                hits = resp.json().get("hits", [])
                for hit in hits:
                    points = hit.get("points", 0) or 0
                    if points < 10:
                        continue
                    hn_url = f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                    if hn_url in seen:
                        continue
                    seen.add(hn_url)
                    results.append({
                        "source": "Hacker News",
                        "title": hit.get("title", ""),
                        "url": hn_url,
                        "score": points,
                        "comments": hit.get("num_comments", 0),
                        "created": hit.get("created_at", "")[:10],
                        "snippet": (hit.get("story_text") or "")[:200].strip() or "[link story]",
                        "type": "hn_post",
                    })
            except Exception as e:
                console.print(f"  [yellow]⚠ HN error for '{query}': {e}[/yellow]")
            time.sleep(RATE_LIMIT_DELAY)

    return results


# ──────────────────────────────────────────────
# SUCCESS STORY CRAWLER
# Finds real posts where founders share what worked
# on Reddit as a distribution channel
# ──────────────────────────────────────────────

def fetch_post_comments(permalink: str, max_comments: int = 5) -> list[str]:
    """Fetch top-level comments from a Reddit post (raw text, no auth)."""
    url = f"https://www.reddit.com{permalink}.json?limit={max_comments}&sort=top"
    comments = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        # data[1] is the comments listing
        comment_listing = data[1].get("data", {}).get("children", [])
        for c in comment_listing[:max_comments]:
            body = c.get("data", {}).get("body", "").strip()
            if body and body != "[deleted]" and body != "[removed]" and len(body) > 30:
                comments.append(body[:500])  # raw, truncated at 500 chars
    except Exception:
        pass
    return comments


def is_success_story(post: dict) -> bool:
    """
    Heuristic filter — keep posts that are likely genuine founder stories,
    not just questions or meta discussion.
    """
    title = post.get("title", "").lower()
    text = post.get("selftext", "").lower()
    combined = title + " " + text

    # Must-have signals: first-person action + outcome
    action_signals = [
        "i posted", "we posted", "i launched", "we launched",
        "i shared", "i wrote", "i built", "we built",
        "i got", "we got", "i used reddit", "we used reddit",
        "reddit gave us", "reddit drove", "reddit sent",
        "from reddit", "via reddit", "through reddit",
        "i did an ama", "we did an ama",
    ]
    outcome_signals = [
        "users", "signups", "customers", "downloads", "sales",
        "traffic", "leads", "revenue", "traction", "growth",
        "subscribers", "waitlist", "installs", "upvotes",
    ]

    has_action = any(sig in combined for sig in action_signals)
    has_outcome = any(sig in combined for sig in outcome_signals)

    # OR: very high engagement (community validated it as useful)
    high_engagement = post.get("score", 0) > 200 and post.get("num_comments", 0) > 20

    return (has_action and has_outcome) or high_engagement


def crawl_success_stories(queries: list[str], subreddits: list[str]) -> list[dict]:
    """
    Crawl Reddit for real founder posts about using Reddit as a distribution channel.
    Fetches top comments too so you get the full raw discussion.
    """
    stories = []
    seen_urls = set()

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Hunting success stories...", total=None)

        for sub in subreddits:
            for query in queries[:3]:  # 3 queries per subreddit
                progress.update(task, description=f"r/{sub} stories: '{query[:40]}'")

                url = f"https://www.reddit.com/r/{sub}/search.json"
                params = {
                    "q": query,
                    "sort": "top",       # top posts = most validated by community
                    "limit": 10,
                    "type": "link",
                    "restrict_sr": "true",
                    "t": "all",
                }

                try:
                    resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
                    resp.raise_for_status()
                    posts = resp.json().get("data", {}).get("children", [])

                    for post in posts:
                        p = post["data"]
                        score = p.get("score", 0) or 0
                        if score < 20:
                            continue  # need community validation
                        if not is_success_story(p):
                            continue

                        permalink = p.get("permalink", "")
                        post_url = f"https://reddit.com{permalink}"
                        if post_url in seen_urls:
                            continue
                        seen_urls.add(post_url)

                        # Fetch raw comments for this post
                        time.sleep(RATE_LIMIT_DELAY)
                        top_comments = fetch_post_comments(permalink, max_comments=5)

                        stories.append({
                            "type": "success_story",
                            "subreddit": p.get("subreddit", sub),
                            "title": p.get("title", ""),
                            "url": post_url,
                            "score": score,
                            "comments_count": p.get("num_comments", 0),
                            "created": datetime.fromtimestamp(p.get("created_utc", 0)).strftime("%Y-%m-%d"),
                            # Full raw post body — this is what you read
                            "post_body": (p.get("selftext", "") or "").strip(),
                            # Raw top comments — real community responses
                            "top_comments": top_comments,
                            "matched_query": query,
                        })

                except Exception as e:
                    console.print(f"  [yellow]⚠ Stories error r/{sub}: {e}[/yellow]")

                time.sleep(RATE_LIMIT_DELAY)

        # Also search globally (not restricted to one subreddit)
        progress.update(task, description="Reddit global story search...")
        for query in queries[:4]:
            url = "https://www.reddit.com/search.json"
            params = {"q": query, "sort": "top", "limit": 8, "t": "year"}
            try:
                resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
                resp.raise_for_status()
                posts = resp.json().get("data", {}).get("children", [])
                for post in posts:
                    p = post["data"]
                    score = p.get("score", 0) or 0
                    if score < 50:
                        continue
                    if not is_success_story(p):
                        continue
                    permalink = p.get("permalink", "")
                    post_url = f"https://reddit.com{permalink}"
                    if post_url in seen_urls:
                        continue
                    seen_urls.add(post_url)
                    time.sleep(RATE_LIMIT_DELAY)
                    top_comments = fetch_post_comments(permalink, max_comments=5)
                    stories.append({
                        "type": "success_story",
                        "subreddit": p.get("subreddit", "unknown"),
                        "title": p.get("title", ""),
                        "url": post_url,
                        "score": score,
                        "comments_count": p.get("num_comments", 0),
                        "created": datetime.fromtimestamp(p.get("created_utc", 0)).strftime("%Y-%m-%d"),
                        "post_body": (p.get("selftext", "") or "").strip(),
                        "top_comments": top_comments,
                        "matched_query": query,
                    })
            except Exception as e:
                console.print(f"  [yellow]⚠ Global story error: {e}[/yellow]")
            time.sleep(RATE_LIMIT_DELAY)

    # Sort by score — most upvoted = most validated
    stories.sort(key=lambda x: x["score"], reverse=True)
    return stories


def display_stories(stories: list[dict]):
    """Print a summary table of success stories."""
    table = Table(
        title="🏆 Real Reddit Success Stories (founder-reported, community-validated)",
        show_lines=True,
        header_style="bold green",
    )
    table.add_column("#", style="dim", width=3)
    table.add_column("Subreddit", style="magenta", width=16)
    table.add_column("Title", style="bold white", width=50)
    table.add_column("Score", justify="right", width=7)
    table.add_column("Comments", justify="right", width=9)
    table.add_column("Date", width=10)

    for i, s in enumerate(stories, 1):
        table.add_row(
            str(i),
            f"r/{s['subreddit']}",
            s["title"][:80] + ("…" if len(s["title"]) > 80 else ""),
            str(s["score"]),
            str(s["comments_count"]),
            s["created"],
        )
    console.print(table)


def save_stories(stories: list[dict], filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(stories, f, indent=2, ensure_ascii=False)
    console.print(f"[green]✓ Saved {len(stories)} success stories to {filepath}[/green]")
    console.print("[dim]  Each entry has: title, url, full post_body, top_comments, score[/dim]")


# ──────────────────────────────────────────────
# GENERAL WEB SEARCH (DuckDuckGo HTML scrape)
# ──────────────────────────────────────────────

def search_duckduckgo(query: str, max_results: int = 8) -> list[dict]:
    """Scrape DuckDuckGo HTML results (no API key needed)."""
    results = []
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        for result in soup.select(".result")[:max_results]:
            title_el = result.select_one(".result__title a")
            snippet_el = result.select_one(".result__snippet")
            if not title_el:
                continue
            href = title_el.get("href", "")
            # DDG wraps URLs — extract real URL
            if "uddg=" in href:
                from urllib.parse import urlparse, parse_qs
                parsed = parse_qs(urlparse(href).query)
                href = parsed.get("uddg", [href])[0]
            results.append({
                "source": "Web (DuckDuckGo)",
                "title": title_el.get_text(strip=True),
                "url": href,
                "score": None,
                "comments": None,
                "created": None,
                "snippet": snippet_el.get_text(strip=True) if snippet_el else "",
                "type": "web_result",
            })
    except Exception as e:
        console.print(f"  [yellow]⚠ DDG error for '{query}': {e}[/yellow]")
    return results


def crawl_web(queries: list[str]) -> list[dict]:
    """Search the open web for distribution playbook resources."""
    all_results = []
    seen = set()
    web_queries = [
        "distribution channel playbook template site:notion.so OR site:github.com OR site:medium.com",
        "go-to-market distribution playbook PDF guide",
        "channel strategy framework marketing playbook",
        "community-led distribution playbook growth",
        "reddit community distribution channel marketing strategy",
    ]

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        task = progress.add_task("Crawling web...", total=None)
        for q in web_queries:
            progress.update(task, description=f"Web: '{q[:50]}...'")
            results = search_duckduckgo(q, max_results=6)
            for r in results:
                if r["url"] not in seen:
                    seen.add(r["url"])
                    all_results.append(r)
            time.sleep(RATE_LIMIT_DELAY)

    return all_results


# ──────────────────────────────────────────────
# CURATED KNOWN RESOURCES
# ──────────────────────────────────────────────

CURATED_RESOURCES = [
    {
        "source": "Curated",
        "title": "The Startup Distribution Playbook – Lenny Rachitsky",
        "url": "https://www.lennysnewsletter.com/p/how-the-biggest-consumer-apps-got",
        "score": None,
        "comments": None,
        "created": "2020-01-01",
        "snippet": "How the biggest consumer apps got their first 1000 users — distribution breakdowns.",
        "type": "curated",
    },
    {
        "source": "Curated",
        "title": "Distribution Hacks – Every.to",
        "url": "https://every.to/p/distribution-is-king",
        "score": None,
        "comments": None,
        "created": "2022-01-01",
        "snippet": "Deep dive into why distribution beats product and how to build a channel playbook.",
        "type": "curated",
    },
    {
        "source": "Curated",
        "title": "a16z Go-To-Market Playbook",
        "url": "https://a16z.com/go-to-market-fit/",
        "score": None,
        "comments": None,
        "created": "2023-01-01",
        "snippet": "Framework for thinking about distribution channels in a GTM strategy.",
        "type": "curated",
    },
    {
        "source": "Curated",
        "title": "Reddit as a Distribution Channel – Indie Hackers",
        "url": "https://www.indiehackers.com/post/how-to-use-reddit-as-a-distribution-channel-without-getting-banned",
        "score": None,
        "comments": None,
        "created": "2022-06-01",
        "snippet": "Tactical guide to using Reddit and niche communities as distribution channels for your product.",
        "type": "curated",
    },
    {
        "source": "Curated",
        "title": "Channel Partner Playbook Template – HubSpot",
        "url": "https://blog.hubspot.com/sales/channel-sales",
        "score": None,
        "comments": None,
        "created": "2023-01-01",
        "snippet": "HubSpot's guide to building a channel sales and distribution strategy.",
        "type": "curated",
    },
    {
        "source": "Curated",
        "title": "Community-Led Growth Playbook – Orbit",
        "url": "https://orbit.love/blog/community-led-growth",
        "score": None,
        "comments": None,
        "created": "2022-01-01",
        "snippet": "How to use niche communities as a distribution channel for growth.",
        "type": "curated",
    },
]


# ──────────────────────────────────────────────
# OUTPUT & DISPLAY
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


def sort_results(results: list[dict]) -> list[dict]:
    """Sort: curated first, then by score descending."""
    curated = [r for r in results if r["type"] == "curated"]
    scored = [r for r in results if r["type"] != "curated" and r.get("score") is not None]
    unscored = [r for r in results if r["type"] != "curated" and r.get("score") is None]
    scored.sort(key=lambda x: x["score"] or 0, reverse=True)
    return curated + scored + unscored


def display_results(results: list[dict]):
    table = Table(title="📦 Distribution Channel Playbook Resources", show_lines=True, header_style="bold cyan")
    table.add_column("#", style="dim", width=3)
    table.add_column("Source", style="magenta", width=18)
    table.add_column("Title", style="bold white", width=45)
    table.add_column("Score", justify="right", width=7)
    table.add_column("Date", width=10)
    table.add_column("URL", style="blue", width=50)

    for i, r in enumerate(results, 1):
        score_str = str(r["score"]) if r.get("score") is not None else "—"
        date_str = r.get("created") or "—"
        title = r["title"][:80] + ("…" if len(r["title"]) > 80 else "")
        table.add_row(str(i), r["source"], title, score_str, date_str, r["url"])

    console.print(table)


def save_results(results: list[dict], filepath: str):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    console.print(f"\n[green]✓ Saved {len(results)} results to {filepath}[/green]")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

STORIES_FILE = "reddit_success_stories.json"


def main():
    console.print("\n[bold cyan]🚀 Distribution Channel Playbook Resource Crawler[/bold cyan]")
    console.print("[dim]Two outputs: research resources + real Reddit success stories[/dim]\n")

    all_results = list(CURATED_RESOURCES)

    # ── 1. Resources (guides, frameworks, articles) ──
    console.print("[bold]1/4[/bold] Crawling Reddit for resources...")
    reddit_results = crawl_reddit(SEARCH_QUERIES, REDDIT_SUBREDDITS)
    console.print(f"   [green]✓[/green] Found {len(reddit_results)} Reddit posts")
    all_results.extend(reddit_results)

    console.print("[bold]2/4[/bold] Crawling Hacker News...")
    hn_results = crawl_hacker_news(SEARCH_QUERIES[:4])
    console.print(f"   [green]✓[/green] Found {len(hn_results)} HN posts")
    all_results.extend(hn_results)

    console.print("[bold]3/4[/bold] Crawling open web...")
    web_results = crawl_web(SEARCH_QUERIES)
    console.print(f"   [green]✓[/green] Found {len(web_results)} web results")
    all_results.extend(web_results)

    all_results = deduplicate(all_results)
    all_results = sort_results(all_results)

    console.print(f"\n[bold green]Resources found: {len(all_results)}[/bold green]")
    display_results(all_results)
    save_results(all_results, OUTPUT_FILE)

    # ── 2. Success stories (real founder posts + comments) ──
    console.print("\n" + "─" * 60)
    console.print("[bold]4/4[/bold] Hunting real Reddit success stories...")
    console.print("[dim]  Fetching full post bodies + top comments — raw, unfiltered[/dim]")
    stories = crawl_success_stories(SUCCESS_STORY_QUERIES, SUCCESS_STORY_SUBREDDITS)
    console.print(f"   [green]✓[/green] Found {len(stories)} validated success stories\n")

    if stories:
        display_stories(stories)
        save_stories(stories, STORIES_FILE)

        # Print raw preview of top 3 stories
        console.print("\n[bold yellow]📖 Raw preview — top 3 stories:[/bold yellow]\n")
        for s in stories[:3]:
            console.rule(f"[cyan]{s['title'][:70]}[/cyan]")
            rprint(f"[dim]r/{s['subreddit']} · score {s['score']} · {s['created']} · {s['url']}[/dim]")
            body = s["post_body"]
            if body:
                rprint(f"\n[white]{body[:600]}{'...' if len(body) > 600 else ''}[/white]")
            if s["top_comments"]:
                rprint(f"\n[bold]Top comment:[/bold]")
                rprint(f"[dim]{s['top_comments'][0][:300]}[/dim]")
            print()
    else:
        console.print("[yellow]No success stories matched the filters. Try lowering score thresholds.[/yellow]")

    console.print("\n[bold green]Done![/bold green]")
    console.print(f"  → Research resources : [blue]{OUTPUT_FILE}[/blue]")
    console.print(f"  → Success stories    : [blue]{STORIES_FILE}[/blue] (full post body + comments)")


if __name__ == "__main__":
    main()