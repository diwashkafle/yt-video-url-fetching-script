"""
filter_best_jsons.py
--------------------
Reads all 138 JSONs from extracted/ folder.
Uses Haiku to score each one for richness of founder data.
Outputs a ranked list (top 40) with scores to ranked_extracts.md.

Run from the project root:
    python filter_best_jsons.py
"""

import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic

load_dotenv()

EXTRACTED_DIR = "extracted"
OUTPUT_FILE = "ranked_extracts.md"
MODEL = "claude-haiku-4-5-20251001"

SCORING_PROMPT = """You are scoring an extracted founder interview for a SaaS playbook aimed at helping founders get their first 100 customers.

Score this extract from 1-10 on EACH criterion. Be harsh. Most should score 2-4. Only truly rich stories get 7+.

**Criteria:**

1. **Failure Data** — Does it contain a real, specific failure? With consequences? Not just "it was hard."
2. **Validation Story** — Did the founder validate before building? Pre-sales? Landing page test? Or did they skip it?
3. **First Customer Story** — Is there a concrete story of getting the literal first paying customer?
4. **Specific Numbers** — Revenue figures, user counts, conversion rates, timelines, dollars spent.
5. **Verbatim Quotes** — Are there memorable, quotable lines a reader would remember?
6. **Part 0 Relevance** — Mindset, builder's disease, ego business, feedback trap, distribution, consistency, failure patterns.
7. **Part 1 Relevance** — Validation, painkiller test, market reading, first customer, ICP, customer language, B2B vs B2C, build vs kill.

Return ONLY valid JSON (no markdown, no backticks):
{
  "failure_score": <1-10>,
  "validation_score": <1-10>,
  "first_customer_score": <1-10>,
  "numbers_score": <1-10>,
  "quotes_score": <1-10>,
  "part0_relevance": <1-10>,
  "part1_relevance": <1-10>,
  "combined_score": <1-10>,
  "best_for_sections": ["0.1", "1.2"],
  "one_line_summary": "what makes this extract valuable",
  "best_data_point": "the single most usable fact, number, or quote from this extract"
}

For best_for_sections, use these codes:
0.1=Builder's Disease, 0.2=Ego Business, 0.3=Feedback Trap, 0.4=Distribution, 0.5=Consistency, 0.6=Postmortem Files
1.1=Painkiller Test, 1.2=Validation, 1.3=Market Reading, 1.4=First Customer Before Code, 1.5=Defining First Customer, 1.6=5 Questions, 1.7=Customer Language, 1.8=B2B vs B2C, 1.9=Build or Don't
"""


def load_json_safe(filepath: str) -> dict | None:
    """Load a JSON file, handling encoding issues."""
    try:
        text = Path(filepath).read_text(encoding="utf-8", errors="replace")
        return json.loads(text)
    except (json.JSONDecodeError, Exception) as e:
        print(f"  ⚠ Could not parse {filepath}: {e}")
        return None


def truncate_for_scoring(data: dict) -> str:
    """Convert JSON to a string, truncated to stay cheap."""
    text = json.dumps(data, indent=2, ensure_ascii=False)
    if len(text) > 8000:
        text = text[:8000] + "\n... [truncated]"
    return text


def extract_json(text: str) -> dict:
    """Extract the first valid JSON object from text, ignoring trailing commentary."""
    start = text.find("{")
    if start == -1:
        raise ValueError("No JSON object found")
    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(text)):
        c = text[i]
        if escape:
            escape = False
            continue
        if c == "\\":
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("Unmatched braces in JSON")


def score_extract(client: anthropic.Anthropic, filename: str, content: str) -> dict:
    """Send an extract to Haiku for scoring."""
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": f"{SCORING_PROMPT}\n\n---\nFILENAME: {filename}\n---\n\n{content}",
                }
            ],
        )
        raw = response.content[0].text
        return extract_json(raw)
    except (json.JSONDecodeError, Exception) as e:
        print(f"  ⚠ Error scoring {filename}: {e}")
        return None


def main():
    client = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"])

    # Gather all JSON files
    json_files = sorted(
        [f for f in os.listdir(EXTRACTED_DIR) if f.endswith(".json")]
    )
    total = len(json_files)
    print(f"Found {total} extracted JSONs in {EXTRACTED_DIR}/\n")

    results = []

    for i, filename in enumerate(json_files, 1):
        filepath = os.path.join(EXTRACTED_DIR, filename)
        print(f"[{i}/{total}] Scoring {filename}...", end=" ", flush=True)

        data = load_json_safe(filepath)
        if not data:
            print("SKIPPED (bad JSON)")
            continue

        content = truncate_for_scoring(data)
        score = score_extract(client, filename, content)

        if score:
            score["filename"] = filename
            results.append(score)
            print(f"combined={score['combined_score']}")
        else:
            print("SKIPPED")

        # Small delay every 15 to avoid rate limits
        if i % 15 == 0:
            time.sleep(1)

    # Sort by combined score descending
    results.sort(key=lambda x: x["combined_score"], reverse=True)

    # Write markdown output
    with open(OUTPUT_FILE, "w") as f:
        f.write("# Ranked Extracted Interviews (extracted/)\n\n")
        f.write(f"Scored {len(results)} extracts. Top 40 highlighted.\n\n")

        # Summary table of top 40
        f.write("## Quick Reference — Top 40\n\n")
        f.write("| Rank | File | Score | Best For | Key Data Point |\n")
        f.write("|------|------|-------|----------|----------------|\n")
        for rank, r in enumerate(results[:40], 1):
            sections = ", ".join(r.get("best_for_sections", []))
            data_point = r.get("best_data_point", "N/A")[:60]
            f.write(f"| {rank} | {r['filename']} | {r['combined_score']}/10 | {sections} | {data_point} |\n")

        f.write("\n---\n\n")

        # Detailed cards for top 40
        f.write("## Detailed Scores — Top 40\n\n")
        for rank, r in enumerate(results[:40], 1):
            f.write(f"### Rank {rank}: {r['filename']}\n\n")
            f.write(f"- **Combined:** {r['combined_score']}/10\n")
            f.write(f"- **Failure:** {r.get('failure_score', '?')}/10 | ")
            f.write(f"**Validation:** {r.get('validation_score', '?')}/10 | ")
            f.write(f"**First Customer:** {r.get('first_customer_score', '?')}/10\n")
            f.write(f"- **Numbers:** {r.get('numbers_score', '?')}/10 | ")
            f.write(f"**Quotes:** {r.get('quotes_score', '?')}/10\n")
            f.write(f"- **Part 0:** {r.get('part0_relevance', '?')}/10 | ")
            f.write(f"**Part 1:** {r.get('part1_relevance', '?')}/10\n")
            f.write(f"- **Best For Sections:** {', '.join(r.get('best_for_sections', []))}\n")
            f.write(f"- **Summary:** {r.get('one_line_summary', 'N/A')}\n")
            f.write(f"- **Best Data Point:** {r.get('best_data_point', 'N/A')}\n")
            f.write("\n---\n\n")

        # Also list the rest briefly
        if len(results) > 40:
            f.write("## Below the Cut (not selected)\n\n")
            for rank, r in enumerate(results[40:], 41):
                f.write(f"{rank}. [{r['combined_score']}] {r['filename']} — {r.get('one_line_summary', '')}\n")

    print(f"\nDone. Rankings written to {OUTPUT_FILE}")
    print(f"\nTop 10:")
    for rank, r in enumerate(results[:10], 1):
        sections = ", ".join(r.get("best_for_sections", []))
        print(f"  {rank}. [{r['combined_score']}] {r['filename']} — best for: {sections}")

    # Cost estimate
    print(f"\nApprox cost: ~{total * 0.003:.2f} USD (Haiku, ~3K tokens per call)")


if __name__ == "__main__":
    main()