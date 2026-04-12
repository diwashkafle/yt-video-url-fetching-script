"""
Feed raw_pain_points.json to Gemini 2.5 Flash
and extract clean structured micro SaaS ideas.

Usage:
    pip install google-generativeai rich
    python gemini_ideas.py

Get free API key at: https://aistudio.google.com
"""

import json
import time
import os
import google.generativeai as genai
from rich.console import Console
from rich.table import Table
from dotenv import load_dotenv
load_dotenv()
console = Console()

# ── CONFIG ──
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
INPUT_FILE = "raw_pain_points.json"
OUTPUT_FILE = "extracted_ideas.json"
BATCH_SIZE = 20  # pain points per API call (stays within token limits)
DELAY = 2        # seconds between batches (free tier rate limit)

# ──────────────────────────────────────────────
# PROMPT
# ──────────────────────────────────────────────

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
- Return ONLY a JSON array, no explanation, no markdown
"""

def build_prompt(batch: list[dict]) -> str:
    lines = []
    for i, item in enumerate(batch, 1):
        lines.append(f"{i}. [{item.get('source','?')} | {item.get('upvotes',0)} upvotes] {item.get('pain', item.get('title',''))}")
    return "Extract micro SaaS ideas from these pain points:\n\n" + "\n".join(lines)


# ──────────────────────────────────────────────
# GEMINI CALL
# ──────────────────────────────────────────────

def call_gemini(model, prompt: str) -> list[dict]:
    try:
        response = model.generate_content(
            SYSTEM_PROMPT + "\n\n" + prompt,
            generation_config=genai.GenerationConfig(
                temperature=0.3,
                max_output_tokens=4096,
            )
        )
        text = response.text.strip()
        # Strip markdown code fences if present
        if text.startswith("```"):
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        return json.loads(text)
    except json.JSONDecodeError as e:
        console.print(f"  [yellow]⚠ JSON parse error: {e}[/yellow]")
        return []
    except Exception as e:
        console.print(f"  [red]✗ Gemini error: {e}[/red]")
        return []


# ──────────────────────────────────────────────
# MAIN
# ──────────────────────────────────────────────

def main():
    console.print("\n[bold cyan]🤖 Gemini 2.5 Flash — Micro SaaS Idea Extractor[/bold cyan]\n")

    # Load pain points
    with open(INPUT_FILE) as f:
        raw = json.load(f)

    # Flatten: if raw is list of posts with pain_sentences, flatten them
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

    # Sort by upvotes — feed highest signal first
    pain_points.sort(key=lambda x: x.get("upvotes", 0), reverse=True)

    console.print(f"[bold]Loaded:[/bold] {len(pain_points)} pain points")
    console.print(f"[bold]Batches:[/bold] {len(pain_points) // BATCH_SIZE + 1} × {BATCH_SIZE} items each")
    console.print(f"[dim]Model: gemini-2.5-flash-preview-04-17[/dim]\n")

    # Setup Gemini
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel("gemini-2.5-flash-preview-04-17")

    # Process in batches
    all_ideas = []
    batches = [pain_points[i:i+BATCH_SIZE] for i in range(0, len(pain_points), BATCH_SIZE)]

    for i, batch in enumerate(batches, 1):
        console.print(f"  Batch {i}/{len(batches)} ({len(batch)} pain points)...", end=" ")
        prompt = build_prompt(batch)
        ideas = call_gemini(model, prompt)
        all_ideas.extend(ideas)
        console.print(f"[green]→ {len(ideas)} ideas extracted[/green]")
        if i < len(batches):
            time.sleep(DELAY)

    # Deduplicate by idea text
    seen = set()
    unique_ideas = []
    for idea in all_ideas:
        key = idea.get("idea","").lower()[:60]
        if key not in seen:
            seen.add(key)
            unique_ideas.append(idea)

    # Sort by urgency then upvotes
    urgency_rank = {"high": 3, "medium": 2, "low": 1}
    unique_ideas.sort(
        key=lambda x: (urgency_rank.get(x.get("urgency","low"), 0), x.get("upvotes", 0)),
        reverse=True
    )

    # Save
    with open(OUTPUT_FILE, "w") as f:
        json.dump(unique_ideas, f, indent=2, ensure_ascii=False)

    console.print(f"\n[bold green]✓ {len(unique_ideas)} unique ideas saved → {OUTPUT_FILE}[/bold green]\n")

    # Display table
    table = Table(title="💡 Extracted Micro SaaS Ideas", show_lines=True, header_style="bold cyan")
    table.add_column("#", width=3, style="dim")
    table.add_column("Idea", width=45, style="bold white")
    table.add_column("Market", width=22, style="magenta")
    table.add_column("Urgency", width=8)
    table.add_column("Competition", width=11)
    table.add_column("Source", width=10)

    urgency_color = {"high": "red", "medium": "yellow", "low": "green"}
    for i, idea in enumerate(unique_ideas[:40], 1):
        urgency = idea.get("urgency", "?")
        color = urgency_color.get(urgency, "white")
        table.add_row(
            str(i),
            (idea.get("idea",""))[:80],
            (idea.get("market",""))[:35],
            f"[{color}]{urgency}[/{color}]",
            idea.get("competition","?"),
            idea.get("source","?"),
        )

    console.print(table)

    # Print top 5 full details
    console.print("\n[bold yellow]🔍 Top 5 ideas in full:[/bold yellow]\n")
    for idea in unique_ideas[:5]:
        console.print(f"[bold cyan]→ {idea.get('idea')}[/bold cyan]")
        console.print(f"  Pain     : [dim]{idea.get('pain','')}[/dim]")
        console.print(f"  Market   : {idea.get('market')}")
        console.print(f"  Urgency  : {idea.get('urgency')} | Competition: {idea.get('competition')}")
        console.print(f"  Source   : {idea.get('source')} | Upvotes: {idea.get('upvotes',0)}\n")


if __name__ == "__main__":
    main()