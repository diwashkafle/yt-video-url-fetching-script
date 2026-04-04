#!/usr/bin/env python3
"""
Case Study Generator
Reads each .txt file from the transcripts2 folder, runs a qualification filter
via Gemini first, then generates a full case study only for qualifying transcripts.
Output is saved as a .md file per transcript in case_studies/.
"""

import os
import sys
from pathlib import Path
from google import genai
from dotenv import load_dotenv

# ── Config ────────────────────────────────────────────────────────────────────
load_dotenv()

GEMINI_API_KEY  = os.getenv("GEMINI_API_KEY")
TRANSCRIPTS_DIR = Path(__file__).parent / "transcripts2"   # ← updated folder
OUTPUT_DIR      = Path(__file__).parent / "case_studies"
MODEL_NAME      = "gemini-2.5-flash"

# ── Prompts ───────────────────────────────────────────────────────────────────

FILTER_PROMPT = """Read this founder transcript carefully and answer with YES or NO only — no explanation.

Does this founder talk SPECIFICALLY about how they got their first 10–100 customers?
Do they mention specific tactics, channels, or outreach methods from their early zero stage?

Disqualify (answer NO) if ANY of the following are true:
- They were VC-backed from day one
- They only talk about scaling, not early customer acquisition
- They are a famous brand that everyone already knows
- They say "we went viral" with zero explanation of HOW
- There are no real numbers or specifics from the early stage
- The method they used is not repeatable by a solo founder

Answer YES only if ALL of the following are true:
- They share specific 0–100 tactics with enough detail to replicate
- They mention real numbers from the early stage
- Their starting point is relatable (not famous, not VC-funded from day one)
- The method is repeatable

Answer with a single word: YES or NO

TRANSCRIPT:
{transcript}
"""

CASE_STUDY_PROMPT = """
You are an expert business analyst and writer. Analyze the following founder transcript and produce a detailed case study using EXACTLY this template. Fill in every section as thoroughly as the transcript allows. If information for a section is not present, write "Not mentioned in transcript."

---

## Basic Info
- **Founder name:**
- **Product name:**
- **Niche / category:**
- **Price point (monthly or one-time):**
- **Current MRR or ARR (if mentioned):**

## The Zero Stage
- What was their situation at zero customers?
- What problem were they solving and for who exactly?
- What did they try first that didn't work?

## The Breakthrough Tactic
- What was the ONE specific thing that got them their first customers?
- How exactly did they do it? (step by step if possible)
- What channel did they use?
- What did the actual message/post/outreach look like?

## The Numbers
- How long did it take to get first 10 customers?
- How long to get to 100?
- What was their conversion rate if mentioned?
- Any specific numbers — impressions, reply rates, close rates

## The Insight
- What did they learn that changed everything?
- What would they do differently?
- What advice did they give directly?

## Direct Quotes
- Any exact quotes from the founder (copy word for word)
- These are gold — don't paraphrase them

---

## One Extra Question

What is the single most surprising or counterintuitive thing this founder did that most people wouldn't expect?

---

TRANSCRIPT:
{transcript}
"""

# ── Helpers ───────────────────────────────────────────────────────────────────

def setup_gemini() -> genai.Client:
    if not GEMINI_API_KEY:
        sys.exit("❌  GEMINI_API_KEY not found. Add it to your .env file.")
    return genai.Client(api_key=GEMINI_API_KEY)


def get_transcript_files() -> list[Path]:
    if not TRANSCRIPTS_DIR.exists():
        print(f"⚠️  Transcripts folder not found, creating it: {TRANSCRIPTS_DIR}")
        TRANSCRIPTS_DIR.mkdir(parents=True)
    files = sorted(TRANSCRIPTS_DIR.glob("*.txt"))
    if not files:
        print(f"⚠️  No .txt files found in {TRANSCRIPTS_DIR}")
    return files


def qualifies(client: genai.Client, transcript: str) -> bool:
    """Ask Gemini whether the transcript passes the qualification filter."""
    prompt = FILTER_PROMPT.format(transcript=transcript)
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    answer = response.text.strip().upper()
    return answer.startswith("YES")


def generate_case_study(client: genai.Client, transcript: str) -> str:
    prompt = CASE_STUDY_PROMPT.format(transcript=transcript)
    response = client.models.generate_content(model=MODEL_NAME, contents=prompt)
    return response.text


def save_case_study(source_file: Path, content: str) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUTPUT_DIR / (source_file.stem + "_case_study.md")
    out_path.write_text(content, encoding="utf-8")
    return out_path


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("🚀  Case Study Generator — Gemini 2.5 Flash")
    print(f"📂  Reading from: {TRANSCRIPTS_DIR}\n")

    client = setup_gemini()
    transcript_files = get_transcript_files()

    if not transcript_files:
        print(f"Nothing to process. Add .txt transcripts to: {TRANSCRIPTS_DIR}")
        return

    passed, skipped, failed = 0, 0, 0

    for i, txt_file in enumerate(transcript_files, 1):
        print(f"[{i}/{len(transcript_files)}] {txt_file.name}")
        try:
            transcript = txt_file.read_text(encoding="utf-8")

            # Step 1 — qualification filter
            print(f"    🔍 Filtering ...", end=" ", flush=True)
            if not qualifies(client, transcript):
                print("⛔  Skipped (doesn't meet criteria)")
                skipped += 1
                continue
            print("✅ Qualifies")

            # Step 2 — generate full case study
            print(f"    📝 Generating case study ...", end=" ", flush=True)
            case_study = generate_case_study(client, transcript)
            out_path   = save_case_study(txt_file, case_study)
            print(f"✅  Saved → {out_path}")
            passed += 1

        except Exception as e:
            print(f"    ❌  Failed: {e}")
            failed += 1

    print(f"\n── Summary ──────────────────────────────")
    print(f"  ✅ Case studies generated : {passed}")
    print(f"  ⛔ Skipped (filtered out) : {skipped}")
    print(f"  ❌ Errors                 : {failed}")
    print(f"  📁 Output folder          : {OUTPUT_DIR}/")


if __name__ == "__main__":
    main()



if __name__ == "__main__":
    main()