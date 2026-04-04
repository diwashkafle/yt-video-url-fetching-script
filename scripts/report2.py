"""
SaaS Case Study Generator (UPDATED)
- Loads API key from .env
- Uses new Google GenAI SDK
"""

import os
import sys
import json
import time
import glob
from pathlib import Path
from dotenv import load_dotenv
from collections import Counter
from google import genai

# ── LOAD ENV ─────────────────────────────────────
load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("❌ GEMINI_API_KEY not found in .env file")
    sys.exit(1)

# ── CLIENT (NEW SDK) ─────────────────────────────
client = genai.Client(api_key=api_key)

MODEL = "gemini-2.5-flash"

# ── CONFIG ───────────────────────────────────────
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INPUT_DIR = os.path.join(BASE_DIR, "case_studies")

EXTRACT_PROMPT = """
You are analyzing a SaaS founder case study.

Extract ONLY what is explicitly stated in the text.

Return ONLY valid JSON:

{
  "founder_name": null,
  "product_name": null,
  "industry_niche": null,
  "business_model": null,
  "price_point": null,
  "mrr_arr": null,
  "mrr_arr_number": null,
  "time_to_first_10_customers": null,
  "time_to_100_customers": null,
  "zero_stage_situation": null,
  "problem_solved": null,
  "first_failed_approach": null,
  "breakthrough_tactic": null,
  "channels": [],
  "growth_tactics": [],
  "early_traction_signals": [],
  "key_insight": null,
  "counterintuitive_move": null,
  "top_advice": [],
  "best_quote": null
}

CASE STUDY:
"""

# ── CLEAN JSON SAFELY ───────────────────────────
def extract_json(text):
    try:
        start = text.find("{")
        end = text.rfind("}")
        return json.loads(text[start:end+1])
    except:
        return None

# ── EXTRACT ──────────────────────────────────────
def extract_case_study(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    print(f"  → {Path(filepath).name}", end="")

    try:
        response = client.models.generate_content(
            model=MODEL,
            contents=EXTRACT_PROMPT + content
        )

        data = extract_json(response.text)

        if not data:
            print(" ❌ JSON parse failed")
            return {"_error": "json_parse_failed", "_source": filepath}

        data["_source_file"] = Path(filepath).name
        print(" ✅")
        return data

    except Exception as e:
        print(f" ❌ {e}")
        return {"_error": str(e), "_source": filepath}

# ── AGGREGATE ────────────────────────────────────
def aggregate(data_list):
    valid = [d for d in data_list if "_error" not in d]

    return {
        "total_files": len(data_list),
        "total_valid": len(valid),
        "channels": Counter(
            ch for d in valid for ch in (d.get("channels") or [])
        ).most_common(20),
        "industries": Counter(
            d.get("industry_niche") for d in valid if d.get("industry_niche")
        ).most_common(20),
        "growth_tactics": Counter(
            t for d in valid for t in (d.get("growth_tactics") or [])
        ).most_common(30),
        "all_cases": valid
    }

# ── MAIN ─────────────────────────────────────────
def main():

    files = sorted(glob.glob(os.path.join(INPUT_DIR, "*.md")))
    if not files:
        files = sorted(glob.glob(os.path.join(INPUT_DIR, "*.txt")))

    if not files:
        print("❌ No case study files found")
        sys.exit(1)

    print(f"📂 Found {len(files)} files\n")

    all_data = []

    for i, fpath in enumerate(files, 1):
        print(f"[{i}/{len(files)}]", end=" ")
        data = extract_case_study(fpath)
        all_data.append(data)
        time.sleep(1)  # rate limit safety

    print("\n📊 Aggregating...")
    agg = aggregate(all_data)

    output = "/Users/seva/Desktop/projects/python/aggregated_data.json"

    with open(output, "w", encoding="utf-8") as f:
        json.dump(agg, f, indent=2)

    print(f"💾 Saved: {output}")
    print("🚀 Done")

# ── RUN ──────────────────────────────────────────
if __name__ == "__main__":
    main()