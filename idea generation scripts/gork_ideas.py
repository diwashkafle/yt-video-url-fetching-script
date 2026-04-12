"""
Feed raw_pain_points.json to Grok (xAI)
and extract clean structured micro SaaS ideas.

Usage:
    pip install openai rich python-dotenv
    python grok_ideas.py

.env file:
    XAI_API_KEY=your_key_here

Get API key at: https://console.x.ai
"""

import json
import time
import os
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.table import Table

load_dotenv()
console = Console()

# ── CONFIG ──
INPUT_FILE = "raw_pain_points.json"
OUTPUT_FILE = "extracted_ideas.json"
MODEL = "grok-4-1-fast-reasoning"  # cheapest good Grok model
BATCH_SIZE = 20
DELAY = 2

SYSTEM_PROMPT = """You are a micro SaaS idea analyst.
You will receive a batch of raw pain points scraped from Reddit, HN, G2, Capterra, and other sources.
Your job is to extract concrete micro SaaS ideas from them.

For each valid idea return a JSON object with:
- idea: one sentence describing the tool (e.g. "A tool that auto-parses invoice emails into Google Sheets")
- pain: the original problem in the user's words
- market: who would pay for this (e.g. "freelance accountants", "e-commerce store owners")
- urgency: low / medium / high (how badly people seem to need this)
- competition: none / low / medium / high (your estimate)
- source: where the pain came from (Reddit/HN/G2 etc)
- upvotes: the upvote count from the source (0 if unknown)

Rules:
- Skip vague complaints that don't point to a specific tool
- Skip anything already solved by a well-known product
- Skip anything that needs a massive team to build
- Focus on things one developer could ship in 4-8 weeks
- Return ONLY a valid JSON array, no explanation, no markdown, no code fences
"""


def build_prompt(batch: list[dict]) -> str:
    lines = []
    for i, item in enumerate(batch, 1):
        lines.append(f"{i}. [{item.get('source','?')} | {item.get('upvotes',0)} upvotes] {item.get('pain', item.get('title',''))}")
    return "Extract micro SaaS ideas from these pain points:\n\n" + "\n".join(lines)


def call_grok(client: OpenAI, prompt: str) -> list[dict]:
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.3,
        )
        text = response.choices[0].message.content.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text.strip())
    except json.JSONDecodeError as e:
        console.print(f"  [yellow]⚠ JSON parse error: {e}[/yellow]")
        return []
    except Exception as e:
        console.print(f"  [red]✗ Grok error: {e}[/red]")
        return []


def main():
    console.print("\n[bold cyan]🤖 Grok (xAI) — Micro SaaS Idea Extractor[/bold cyan]")
    console.print(f"[dim]Model: {MODEL}[/dim]\n")

    with open(INPUT_FILE) as f:
        raw = json.load(f)

    pain_points = []
    for item in raw:
        if "pain_sentences" in item:
            for sentence in item["pain_sentences"]:
                pain_points.append({
                    "pain": sentence,
                    "source": item.get("source", "?"),
                    "upvotes": item.get("upvotes", 0),
                })
        elif "pain" in item:
            pain_points.append(item)

    pain_points.sort(key=lambda x: x.get("upvotes", 0), reverse=True)

    console.print(f"[bold]Pain points loaded:[/bold] {len(pain_points)}")
    console.print(f"[bold]Batches:[/bold] {len(pain_points) // BATCH_SIZE + 1} × {BATCH_SIZE} items\n")

    # xAI uses OpenAI-compatible client, just different base_url
    client = OpenAI(
        api_key=os.getenv("XAI_API_KEY"),
        base_url="https://api.x.ai/v1",
    )

    all_ideas = []
    batches = [pain_points[i:i+BATCH_SIZE] for i in range(0, len(pain_points), BATCH_SIZE)]

    for i, batch in enumerate(batches, 1):
        console.print(f"  Batch {i}/{len(batches)}...", end=" ")
        ideas = call_grok(client, build_prompt(batch))
        all_ideas.extend(ideas)
        console.print(f"[green]→ {len(ideas)} ideas[/green]")
        if i < len(batches):
            time.sleep(DELAY)

    # Deduplicate
    seen = set()
    unique = []
    for idea in all_ideas:
        key = idea.get("idea", "").lower()[:60]
        if key not in seen:
            seen.add(key)
            unique.append(idea)

    # Sort
    urgency_rank = {"high": 3, "medium": 2, "low": 1}
    unique.sort(
        key=lambda x: (urgency_rank.get(x.get("urgency", "low"), 0), x.get("upvotes", 0)),
        reverse=True,
    )

    with open(OUTPUT_FILE, "w") as f:
        json.dump(unique, f, indent=2, ensure_ascii=False)
    console.print(f"\n[bold green]✓ {len(unique)} ideas saved → {OUTPUT_FILE}[/bold green]\n")

    # Table
    table = Table(title="💡 Extracted Micro SaaS Ideas", show_lines=True, header_style="bold cyan")
    table.add_column("#", width=3, style="dim")
    table.add_column("Idea", width=48, style="bold white")
    table.add_column("Market", width=22, style="magenta")
    table.add_column("Urgency", width=8)
    table.add_column("Competition", width=11)
    table.add_column("Source", width=10)

    urgency_color = {"high": "red", "medium": "yellow", "low": "green"}
    for i, idea in enumerate(unique[:40], 1):
        urgency = idea.get("urgency", "?")
        table.add_row(
            str(i),
            idea.get("idea", "")[:80],
            idea.get("market", "")[:35],
            f"[{urgency_color.get(urgency,'white')}]{urgency}[/{urgency_color.get(urgency,'white')}]",
            idea.get("competition", "?"),
            idea.get("source", "?"),
        )
    console.print(table)

    console.print("\n[bold yellow]🔍 Top 5 ideas in full:[/bold yellow]\n")
    for idea in unique[:5]:
        console.print(f"[bold cyan]→ {idea.get('idea')}[/bold cyan]")
        console.print(f"  Pain        : [dim]{idea.get('pain','')}[/dim]")
        console.print(f"  Market      : {idea.get('market')}")
        console.print(f"  Urgency     : {idea.get('urgency')} | Competition: {idea.get('competition')}")
        console.print(f"  Source      : {idea.get('source')} | Upvotes: {idea.get('upvotes', 0)}\n")


if __name__ == "__main__":
    main()