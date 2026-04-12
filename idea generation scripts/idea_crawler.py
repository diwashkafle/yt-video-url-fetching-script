"""
Micro SaaS Idea Crawler
Crawls Reddit for pain points, wish posts, and underserved problems
that could become micro SaaS ideas.

Usage:
    pip install requests rich
    python saas_ideas.py

Outputs:
    raw_ideas.json      — everything collected
    filtered_ideas.json — only strong idea signals
"""

import time
import json
import requests
from datetime import datetime
from rich.console import Console
from rich.table import Table
from rich import print as rprint

console = Console()

RATE_LIMIT_DELAY = 1.5

# ──────────────────────────────────────────────
# CONFIG
# ──────────────────────────────────────────────

SUBREDDITS = [
    "SaaS",
    "microsaas",
    "indiehackers",
    "startups",
    "Entrepreneur",
    "SideProject",
    "IMadeThis",
    "nocode",
    "webdev",
    "smallbusiness",
    "freelance",
    "marketing",
    "productivity",
    "automation",
    "zapier",
    "notion",
    "excel",
    "accounting",
    "legal",
    "ecommerce",
    "shopify",
    "realestate",
    "recruiting",
    "sales",
    "CustomerService",
]

IDEA_QUERIES = [
    "I wish there was a tool",
    "why is there no app for",
    "I'd pay for something that",
    "nobody has built this yet",
    "I can't find a tool that",
    "I built this because I couldn't find",
    "pain point no solution",
    "I keep doing this manually",
    "there should be a way to automate",
    "I would pay for",
    "looking for a tool that",
    "does anyone know a tool",
    "is there software that",
    "we do this manually every week",
    "this is a huge problem",
    "no good solution exists",
    "annoying workflow",
    "tedious process automate",
]

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MicroSaaSIdeaCrawler/1.0; research)"
}

# ──────────────────────────────────────────────
# IDEA SIGNAL FILTERS
# ──────────────────────────────────────────────

STRONG_SIGNALS = [
    "i wish", "i'd pay", "i would pay", "nobody built",
    "no tool", "no app", "no software", "can't find",
    "does anyone know a tool", "is there a tool",
    "looking for a tool", "manually every", "automate this",
    "pain point", "frustrating", "annoying", "tedious",
    "waste hours", "takes forever", "no good solution",
    "i built this because", "scratching my own itch",
    "would love a tool", "someone should build",
]

WEAK_SIGNALS = [
    "idea", "problem", "workflow", "process", "solution",
    "tool", "app", "software", "automate", "saas",
    "build", "product", "startup", "market",
]

EXCLUDE = [
    "hiring", "job posting", "looking for work", "salary",
    "mental health", "depression", "relationship", "politics",
    "crypto", "nft", "invest", "stock",
]


def score_idea(post: dict) -> int:
    """Score how strong the idea signal is (0-10)."""
    text = (post.get("title", "") + " " + post.get("selftext", "")).lower()
    score = 0

    for kw in EXCLUDE:
        if kw in text:
            return -1  # hard exclude

    for kw in STRONG_SIGNALS:
        if kw in text:
            score += 2

    for kw in WEAK_SIGNALS:
        if kw in text:
            score += 1

    # Community validation boost
    upvotes = post.get("score", 0) or 0
    comments = post.get("num_comments", 0) or 0
    if upvotes > 100:
        score += 2
    if upvotes > 500:
        score += 2
    if comments > 20:
        score += 1

    return score


# ──────────────────────────────────────────────
# CRAWLER
# ──────────────────────────────────────────────

def fetch_reddit(subreddit: str, query: str, limit: int = 10) -> list[dict]:
    url = f"https://www.reddit.com/r/{subreddit}/search.json"
    params = {
        "q": query,
        "sort": "top",
        "limit": limit,
        "restrict_sr": "true",
        "t": "all",
    }
    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        return resp.json().get("data", {}).get("children", [])
    except Exception:
        return []


def fetch_comments(permalink: str, max_comments: int = 3) -> list[str]:
    url = f"https://www.reddit.com{permalink}.json?limit={max_comments}&sort=top"
    comments = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        data = resp.json()
        for c in data[1].get("data", {}).get("children", [])[:max_comments]:
            body = c.get("data", {}).get("body", "").strip()
            if body and body not in ("[deleted]", "[removed]") and len(body) > 20:
                comments.append(body[:400])
    except Exception:
        pass
    return comments


def crawl(subreddits: list[str], queries: list[str]) -> list[dict]:
    raw = []
    seen = set()
    total_searches = len(subreddits) * len(queries[:4])  # cap queries per sub
    done = 0

    for sub in subreddits:
        for query in queries[:4]:
            done += 1
            console.print(f"  [{done}/{total_searches}] r/{sub} — '{query[:45]}'", end="\r")

            posts = fetch_reddit(sub, query, limit=8)
            for post in posts:
                p = post["data"]
                url = f"https://reddit.com{p.get('permalink', '')}"
                if url in seen:
                    continue
                seen.add(url)

                idea_score = score_idea(p)
                if idea_score < 2:
                    continue

                # Fetch comments only for strong signals
                comments = []
                if idea_score >= 4:
                    time.sleep(RATE_LIMIT_DELAY)
                    comments = fetch_comments(p.get("permalink", ""))

                raw.append({
                    "subreddit": p.get("subreddit", sub),
                    "title": p.get("title", ""),
                    "url": url,
                    "upvotes": p.get("score", 0),
                    "comments_count": p.get("num_comments", 0),
                    "date": datetime.fromtimestamp(p.get("created_utc", 0)).strftime("%Y-%m-%d"),
                    "post_body": (p.get("selftext", "") or "").strip()[:1000],
                    "top_comments": comments,
                    "idea_score": idea_score,
                    "matched_query": query,
                })

            time.sleep(RATE_LIMIT_DELAY)

    return raw


# ──────────────────────────────────────────────
# OUTPUT
# ──────────────────────────────────────────────

def display(ideas: list[dict], title: str):
    table = Table(title=title, show_lines=True, header_style="bold cyan")
    table.add_column("#", width=3, style="dim")
    table.add_column("Subreddit", width=16, style="magenta")
    table.add_column("Title", width=55, style="bold white")
    table.add_column("Signal", width=7, justify="right")
    table.add_column("Upvotes", width=8, justify="right")
    table.add_column("Date", width=10)

    for i, idea in enumerate(ideas[:50], 1):  # show top 50 in table
        table.add_row(
            str(i),
            f"r/{idea['subreddit']}",
            idea["title"][:80] + ("…" if len(idea["title"]) > 80 else ""),
            str(idea["idea_score"]),
            str(idea["upvotes"]),
            idea["date"],
        )
    console.print(table)


def save(data: list[dict], filepath: str):
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    console.print(f"[green]✓ Saved {len(data)} ideas → {filepath}[/green]")


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def main():
    console.print("\n[bold cyan]💡 Micro SaaS Idea Crawler[/bold cyan]")
    console.print(f"[dim]Crawling {len(SUBREDDITS)} subreddits × {min(4, len(IDEA_QUERIES))} queries...[/dim]\n")

    raw = crawl(SUBREDDITS, IDEA_QUERIES)
    raw.sort(key=lambda x: x["idea_score"], reverse=True)

    # Strong ideas = signal score >= 4
    filtered = [r for r in raw if r["idea_score"] >= 4]

    console.print(f"\n\n[bold]Raw collected  : {len(raw)}[/bold]")
    console.print(f"[bold green]Strong signals : {len(filtered)}[/bold green]\n")

    display(raw, "🗂  All Ideas (sorted by signal strength)")
    save(raw, "raw_ideas.json")

    display(filtered, "🏆 Strong Idea Signals Only")
    save(filtered, "filtered_ideas.json")

    # Preview top 5
    console.print("\n[bold yellow]🔍 Top 5 raw previews:[/bold yellow]\n")
    for idea in filtered[:5]:
        console.rule(f"[cyan]{idea['title'][:70]}[/cyan]")
        rprint(f"[dim]r/{idea['subreddit']} · score {idea['idea_score']} · {idea['upvotes']} upvotes · {idea['url']}[/dim]")
        if idea["post_body"]:
            rprint(f"[white]{idea['post_body'][:400]}[/white]")
        if idea["top_comments"]:
            rprint(f"\n[bold]Top comment:[/bold] [dim]{idea['top_comments'][0][:250]}[/dim]")
        print()


if __name__ == "__main__":
    main()