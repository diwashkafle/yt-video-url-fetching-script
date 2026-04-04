#!/usr/bin/env python3
"""
Splits extracted_insights.md into one file per category
and saves them in /insights_by_category/.
"""

import os
import re

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_FILE = os.path.join(SCRIPT_DIR, "extracted_insights.md")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "insights_by_category")

CATEGORY_FILES = [
    ("Validation before building",         "01_validation_before_building.md"),
    ("First 10 customers (manual outreach)","02_first_10_customers.md"),
    ("Reddit and communities",              "03_reddit_and_communities.md"),
    ("Cold outreach and DMs",               "04_cold_outreach_and_dms.md"),
    ("Content and build in public",         "05_content_and_build_in_public.md"),
    ("SEO and engineering as marketing",    "06_seo_and_engineering_as_marketing.md"),
    ("Product Hunt and launches",           "07_product_hunt_and_launches.md"),
    ("Pricing and lifetime deals",          "08_pricing_and_lifetime_deals.md"),
    ("From 10 to 100",                      "09_from_10_to_100.md"),
]

def main():
    if not os.path.exists(INPUT_FILE):
        print(f"ERROR: {INPUT_FILE} not found. Run extract_insights.py first.")
        raise SystemExit(1)

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        content = f.read()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Split on ## headers, keeping the header with its section
    sections = re.split(r"(?=^## )", content, flags=re.MULTILINE)

    # Build a lookup: header text -> section content
    section_map = {}
    for section in sections:
        match = re.match(r"^## (.+)", section)
        if match:
            section_map[match.group(1).strip()] = section.strip()

    print(f"Found {len(section_map)} category sections in {INPUT_FILE}\n")

    for category, filename in CATEGORY_FILES:
        body = section_map.get(category)
        if body is None:
            print(f"  WARNING: '{category}' not found in source file — skipping.")
            continue

        out_path = os.path.join(OUTPUT_DIR, filename)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(body + "\n")

        line_count = body.count("\n") + 1
        print(f"  {filename:45s} {line_count:>5} lines")

    print(f"\nDone. Files saved to: {OUTPUT_DIR}/")

if __name__ == "__main__":
    main()
