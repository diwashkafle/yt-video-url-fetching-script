#!/usr/bin/env python3
"""
Extract SaaS founder insights from transcripts for "Get Your First 100 Customers" playbook.
Uses Google Gemini 1.5 Flash (new google.genai SDK) to process each transcript.

Run normally:    python extract_insights.py
Debug mode:      python extract_insights.py --debug
"""

import os
import sys
import glob
import time
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

# ── Config ──────────────────────────────────────────────────────────────
TRANSCRIPT_DIRS = [
    "transcripts",
    "transcripts2",
    "transcripts3",
    "transcripts4",
]
OUTPUT_FILE = "extracted_insights.md"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

CATEGORIES = [
    "Validation before building",
    "First 10 customers (manual outreach)",
    "Reddit and communities",
    "Cold outreach and DMs",
    "Content and build in public",
    "SEO and engineering as marketing",
    "Product Hunt and launches",
    "Pricing and lifetime deals",
    "From 10 to 100",
]

EXTRACTION_PROMPT = """You are extracting insights for a playbook called "Get Your First 100 Customers" aimed at early SaaS founders.

Read this transcript and extract insights about how the founder(s) got customers. Cast a wide net — include anything related to:
- Validating an idea before or while building
- Getting early users or customers (any method)
- Community tactics (Reddit, Twitter, Facebook groups, forums, Discord, Slack)
- Cold outreach, DMs, email, LinkedIn
- Content marketing, tweeting, blogging, building in public
- SEO, free tools, directories, programmatic pages
- Product Hunt or any public launch
- Pricing strategy, free trials, lifetime deals, AppSumo
- Growth from early traction to scale

Be generous in what you extract — if it's about getting users, customers, or traction at any stage, include it. Do NOT skip something just because it lacks a precise number.

For EACH insight, output in this EXACT format with no extra text or markdown around the blocks:

CATEGORY: [pick the closest of the 9 categories: Validation before building / First 10 customers (manual outreach) / Reddit and communities / Cold outreach and DMs / Content and build in public / SEO and engineering as marketing / Product Hunt and launches / Pricing and lifetime deals / From 10 to 100]
FOUNDER: [founder name, or "Unknown"]
PRODUCT: [product or company name]
STAGE: [0-10 / 10-100 / 100+]
TACTIC: [what they did — be concrete]
RESULT: [outcome with numbers if available, or brief description]
QUOTE: [a direct quote from the transcript illustrating this, or "N/A"]
---

If the transcript contains zero information about getting customers or users, output only: NO_INSIGHTS

Transcript title: {title}

Transcript:
{content}"""


def get_all_transcripts():
    files = []
    for d in TRANSCRIPT_DIRS:
        folder = os.path.join(SCRIPT_DIR, d)
        if os.path.isdir(folder):
            for f in sorted(glob.glob(os.path.join(folder, "*.txt"))):
                files.append(f)
    return files


def extract_from_transcript(client, filepath):
    title = os.path.splitext(os.path.basename(filepath))[0]
    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            content = f.read()
    except Exception as e:
        return f"ERROR: {e}", title

    # Gemini 1.5 Flash supports 1M tokens; truncate at 300k chars to be safe
    if len(content) > 300000:
        content = content[:300000] + "\n[...transcript truncated for length...]"

    prompt = EXTRACTION_PROMPT.format(title=title, content=content)

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=4096,
            ),
        )
        return response.text, title
    except Exception as e:
        return f"ERROR: {e}", title


def parse_insights(raw_text, source_file):
    """Parse the raw extraction output into categorized markdown blocks."""
    if not raw_text or raw_text.strip() == "NO_INSIGHTS" or raw_text.startswith("ERROR"):
        return {}

    # Strip any NO_INSIGHTS line that may appear alongside real blocks
    raw_text = raw_text.replace("NO_INSIGHTS", "")

    insights_by_category = {cat: [] for cat in CATEGORIES}
    filename = os.path.basename(source_file)

    blocks = raw_text.strip().split("---")
    for block in blocks:
        block = block.strip()
        if not block:
            continue

        lines = {}
        for line in block.split("\n"):
            if ":" in line:
                key, _, val = line.partition(":")
                lines[key.strip()] = val.strip()

        category = lines.get("CATEGORY", "")
        matched_cat = None
        for cat in CATEGORIES:
            if cat.lower() in category.lower() or category.lower() in cat.lower():
                matched_cat = cat
                break
        if not matched_cat:
            matched_cat = "From 10 to 100"  # fallback

        founder = lines.get("FOUNDER", "Unknown")
        product = lines.get("PRODUCT", "Unknown")
        stage = lines.get("STAGE", "Unknown")
        tactic = lines.get("TACTIC", "")
        result = lines.get("RESULT", "Not specified")
        quote = lines.get("QUOTE", "N/A")

        if tactic:
            entry = (
                f"**Founder:** {founder} | **Product:** {product} | **Stage:** {stage}\n"
                f"**Tactic:** {tactic}\n"
                f"**Result:** {result}\n"
                f"**Quote:** {quote}\n"
                f"**Source file:** {filename}\n"
            )
            insights_by_category[matched_cat].append(entry)

    return insights_by_category


def main():
    debug = "--debug" in sys.argv
    list_models = "--list-models" in sys.argv

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable not set.")
        print("Set it with: export GEMINI_API_KEY=your_key_here")
        sys.exit(1)

    client = genai.Client(api_key=api_key)

    if list_models:
        print("Available models for your API key:\n")
        for m in client.models.list():
            print(f"  {m.name}")
        sys.exit(0)

    files = get_all_transcripts()
    print(f"Found {len(files)} transcript files.")
    if debug:
        print("[DEBUG MODE] Will print raw API response for the first file, then exit.\n")

    all_insights = {cat: [] for cat in CATEGORIES}
    output_path = os.path.join(SCRIPT_DIR, OUTPUT_FILE)

    for i, filepath in enumerate(files, 1):
        filename = os.path.basename(filepath)
        print(f"[{i}/{len(files)}] Processing: {filename[:70]}...", end="", flush=True)

        raw, title = extract_from_transcript(client, filepath)

        if debug and i == 1:
            print("\n\n" + "=" * 60)
            print("DEBUG — Raw Gemini response for first file:")
            print("=" * 60)
            print(raw)
            print("=" * 60 + "\n")
            sys.exit(0)

        insights = parse_insights(raw, filepath)

        for cat, entries in insights.items():
            all_insights[cat].extend(entries)

        count = sum(len(v) for v in insights.values())
        print(f" → {count} insights extracted")

        # Save progress every 20 files
        if i % 20 == 0:
            write_output(all_insights, output_path, i, len(files))
            print(f"  ✓ Progress saved ({i}/{len(files)} files done)")

        # Gemini free tier: 15 RPM; paid tier handles faster
        time.sleep(1)

    write_output(all_insights, output_path, len(files), len(files))
    total = sum(len(v) for v in all_insights.values())
    print(f"\nDone! {total} total insights written to {OUTPUT_FILE}")


def write_output(all_insights, output_path, done, total):
    with open(output_path, "w", encoding="utf-8") as f:
        f.write("# Get Your First 100 Customers — Extracted Insights\n\n")
        f.write(f"*Extracted from {done}/{total} SaaS founder interview transcripts*\n\n")
        f.write("---\n\n")
        for cat in CATEGORIES:
            entries = all_insights[cat]
            f.write(f"## {cat}\n\n")
            if entries:
                for entry in entries:
                    f.write(entry + "\n")
            else:
                f.write("*No insights extracted yet for this category.*\n\n")
            f.write("\n")


if __name__ == "__main__":
    main()
