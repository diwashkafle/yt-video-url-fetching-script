"""
filter_long_transcripts.py
--------------------------
Reads all .txt files from transcripts4/ folder.
Uses Haiku to score each transcript for relevance to Parts 0 and 1.
Outputs a ranked list (top 10) with reasoning to ranked_transcripts.md.

Run from the project root:
    python filter_long_transcripts.py
"""

import os
import json
import time
from pathlib import Path
from dotenv import load_dotenv
import anthropic

load_dotenv()

TRANSCRIPTS_DIR = "transcripts4"
OUTPUT_FILE = "ranked_transcripts.md"
MODEL = "claude-haiku-4-5-20251001"
MAX_CHARS = 12000  # send first + last chunk to stay cheap

SCORING_PROMPT = """You are scoring a founder interview transcript for relevance to a SaaS playbook.

Score this transcript from 1-10 on EACH of these criteria. Be harsh. Most should score 3-5. Only exceptional ones get 8+.

**Part 0 — Founder Mindset relevance:**
- Builder's Disease (shipping in silence, building vs distributing)
- Ego Business vs Customer Business (building what market wants)
- Feedback Trap (friend feedback vs real validation)
- Distribution thinking from day one
- Consistency and compounding effort
- Real failure stories with specific details

**Part 1 — Zero to One relevance:**
- Painkiller vs vitamin distinction
- Real validation stories (pre-sales, buy button tests)
- Market reading before entering
- Getting first customer before code
- ICP definition with specifics
- Customer language mining
- B2B vs B2C decision making
- Build vs kill decisions

For each transcript, return ONLY valid JSON (no markdown, no backticks):
{
  "part0_score": <1-10>,
  "part1_score": <1-10>,
  "combined_score": <1-10>,
  "best_topics": ["topic1", "topic2", "topic3"],
  "has_specific_numbers": true/false,
  "has_failure_story": true/false,
  "has_first_customer_story": true/false,
  "one_line_summary": "what this transcript is mainly about",
  "best_quote_or_moment": "brief description of the most usable moment"
}
"""


def get_transcript_sample(filepath: str) -> str:
    """Read first and last chunks of a transcript to stay under token limits."""
    text = Path(filepath).read_text(encoding="utf-8", errors="replace")
    if len(text) <= MAX_CHARS:
        return text
    half = MAX_CHARS // 2
    return text[:half] + "\n\n[... middle truncated for scoring ...]\n\n" + text[-half:]


def extract_json(text: str) -> dict:
    """Extract the first valid JSON object from text, ignoring trailing commentary."""
    # Find the first {
    start = text.find("{")
    if start == -1:
        raise ValueError("No JSON object found")
    # Walk forward counting braces to find the matching }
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


def score_transcript(client: anthropic.Anthropic, filename: str, sample: str) -> dict:
    """Send a transcript sample to Haiku for scoring."""
    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": f"{SCORING_PROMPT}\n\n---\nFILENAME: {filename}\n---\n\n{sample}",
                }
            ],
        )
        raw = response.content[0].text
        return extract_json(raw)
    except (json.JSONDecodeError, ValueError, Exception) as e:
        print(f"  ⚠ Error scoring {filename}: {e}")
        return None


def main():
    client = anthropic.Anthropic(api_key=os.environ["CLAUDE_API_KEY"])

    # Gather all .txt files
    txt_files = sorted(
        [f for f in os.listdir(TRANSCRIPTS_DIR) if f.endswith(".txt")]
    )
    total = len(txt_files)
    print(f"Found {total} transcripts in {TRANSCRIPTS_DIR}/\n")

    results = []

    for i, filename in enumerate(txt_files, 1):
        filepath = os.path.join(TRANSCRIPTS_DIR, filename)
        print(f"[{i}/{total}] Scoring {filename}...", end=" ", flush=True)

        sample = get_transcript_sample(filepath)
        score = score_transcript(client, filename, sample)

        if score:
            score["filename"] = filename
            results.append(score)
            print(f"combined={score['combined_score']}")
        else:
            print("SKIPPED")

        # Small delay to avoid rate limits
        if i % 10 == 0:
            time.sleep(1)

    # Sort by combined score descending
    results.sort(key=lambda x: x["combined_score"], reverse=True)

    # Write markdown output
    with open(OUTPUT_FILE, "w") as f:
        f.write("# Ranked Long Transcripts (transcripts4/)\n\n")
        f.write(f"Scored {len(results)} transcripts. Top 10 highlighted.\n\n")
        f.write("---\n\n")

        for rank, r in enumerate(results, 1):
            marker = "🏆" if rank <= 10 else "  "
            f.write(f"## {marker} Rank {rank}: {r['filename']}\n\n")
            f.write(f"- **Combined Score:** {r['combined_score']}/10\n")
            f.write(f"- **Part 0 Score:** {r['part0_score']}/10\n")
            f.write(f"- **Part 1 Score:** {r['part1_score']}/10\n")
            f.write(f"- **Summary:** {r['one_line_summary']}\n")
            f.write(f"- **Best Topics:** {', '.join(r['best_topics'])}\n")
            f.write(f"- **Has Specific Numbers:** {'Yes' if r.get('has_specific_numbers') else 'No'}\n")
            f.write(f"- **Has Failure Story:** {'Yes' if r.get('has_failure_story') else 'No'}\n")
            f.write(f"- **Has First Customer Story:** {'Yes' if r.get('has_first_customer_story') else 'No'}\n")
            f.write(f"- **Best Moment:** {r.get('best_quote_or_moment', 'N/A')}\n")
            f.write("\n---\n\n")

    print(f"\nDone. Rankings written to {OUTPUT_FILE}")
    print(f"Top 10:")
    for rank, r in enumerate(results[:10], 1):
        print(f"  {rank}. [{r['combined_score']}] {r['filename']} — {r['one_line_summary']}")


if __name__ == "__main__":
    main()

# here is the rank: 
# Done. Rankings written to ranked_transcripts.md
# Top 10:
#   1. [8] Casper's real competitor was a sleep pill. Sales jumped 37%..txt — Bob Moesta shares Jobs to be Done methodology for understanding why customers actually switch, emphasizing context and causality over features
#   2. [8] From $0 to $1M ARR: Our Outbound SaaS Journey (Banzai)  #saas.txt — How Banzai went from $0-$1M ARR by identifying a specific pain (butts and seats at events), mining customer language, and executing a disciplined outbound strategy to a narrow ICP.
#   3. [7] 387: Levanta: From Fiverr Side Gig to $3M ARR SaaS - with Ian Brodie.txt — Founder pivots from failed Services business (Groia) into $3M ARR SaaS (Levanta) by applying hard lessons about market validation and maintaining founder control over exit timeline.
#   4. [7] Mastering Early-Stage SaaS Validation #saas (GUIDEcx).txt — Founder details systematic validation of B2B SaaS through 16 structured questions, LinkedIn outreach to 116 people, converting 9 into paying customers at $67k ACV before product was built, and lessons on pricing premium vs competing on features.
#   5. [7] She'd Never Run a Sales Call. Then Closed a $100K Deal..txt — Founder walks through how she validated Pocus through 12-week Lean LaunchPad sprints, tested 5+ hypotheses, killed bad ideas, and scaled to $7M ARR by obsessively solving a specific sales pain point.
#   6. [7] Solo Founder's 8-Figure SaaS Journey #saas (Airbase).txt — Solo founder's philosophy on hiring decisions, pricing discovery, and early customer acquisition through founder sales, community building, and value-first outreach
#   7. [6] 375: Anvil: From Zero Sales Skills to 7-Figure ARR SaaS.txt — Founder shares how Anvil grew to 7-figure ARR by doing early customer validation conversations, focusing on distribution, and leveraging founder advantage in sales to guide product development.
#   8. [6] 377: Boast.ai: The Tough Road to SaaS Success and Beyond - with Lloyed Lobo.txt — Bootstrapped founder shares the journey to $20M ARR at Boast.ai, focusing on founder mindset, operational discipline, and the transition from startup pirate to scaled business.
#   9. [6] 389: RightMessage: From SaaS Founder Fatigue to Focused Growth - with Brennan Dunn.txt — Established SaaS founder reflects on prioritizing business outcomes over engineering, choosing creator market over enterprise, and leveraging founder strengths.
#   10. [6] 392: DoControl: A Founder's Lessons on Validating & Selling Your SaaS - with Adam Gavish.txt — Security founder shares how he validated a SaaS problem through 50+ customer conversations and shifted mindset from product manager to salesperson, but lacks specific customer acquisition details
# (venv) (base) seva@mrcodi python  % 