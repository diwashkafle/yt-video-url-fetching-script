"""
Filter reddit_success_stories.json to keep only
distribution and marketing relevant stories.

Usage:
    python filter_stories.py
"""

import json

INPUT_FILE = "reddit_success_stories.json"
OUTPUT_FILE = "filtered_stories.json"

DISTRIBUTION_KEYWORDS = [
    # Distribution
    "distribution", "channel", "playbook", "gtm", "go-to-market",
    "launch", "launched", "traction", "early users", "first users",
    "first customers", "first 100", "first 1000",
    # Marketing
    "marketing", "content marketing", "organic", "word of mouth",
    "community", "niche", "subreddit", "reddit marketing",
    "viral", "growth", "acquisition", "funnel",
    # Outcomes (signal it's a real story)
    "signups", "sign ups", "waitlist", "customers", "revenue",
    "downloads", "traffic", "leads", "conversions", "users",
]

EXCLUDE_KEYWORDS = [
    "job", "hiring", "fired", "salary", "resume", "interview",
    "mental health", "depression", "anxiety", "relationship",
    "legal advice", "lawsuit",
]


def is_relevant(story: dict) -> bool:
    text = (
        story.get("title", "") + " " +
        story.get("post_body", "") + " " +
        " ".join(story.get("top_comments", []))
    ).lower()

    has_distribution = any(kw in text for kw in DISTRIBUTION_KEYWORDS)
    has_exclude = any(kw in text for kw in EXCLUDE_KEYWORDS)

    return has_distribution and not has_exclude


with open(INPUT_FILE) as f:
    stories = json.load(f)

filtered = [s for s in stories if is_relevant(s)]
filtered.sort(key=lambda x: x["score"], reverse=True)

with open(OUTPUT_FILE, "w") as f:
    json.dump(filtered, f, indent=2)

print(f"Total stories   : {len(stories)}")
print(f"After filtering : {len(filtered)}")
print(f"Saved to        : {OUTPUT_FILE}")

# Quick preview
for s in filtered[:5]:
    print(f"\n[{s['score']}] r/{s['subreddit']} — {s['title'][:80]}")
    print(f"  {s['url']}")