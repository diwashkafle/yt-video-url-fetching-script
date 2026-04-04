import os
import json
import time
import anthropic
from dotenv import load_dotenv

load_dotenv()  # loads your .env file automatically

# ============================================================
# CONFIGURATION — edit these if needed
# ============================================================

TRANSCRIPTS_FOLDER = "transcripts2"       # folder with your .txt files
OUTPUT_FOLDER = "extracted"              # where JSON outputs go
MODEL = "claude-haiku-4-5-20251001"
MAX_TOKENS = 4000                        # enough for rich extraction
TEST_MODE = False     # set to False when ready to run all files
TEST_LIMIT = 3       # number of files to process in test mode

# ============================================================
# EXTRACTION PROMPT
# ============================================================

SYSTEM_PROMPT = """You are an expert at extracting structured information from founder interview transcripts.
Your job is to extract specific, actionable information that will be used to write a SaaS growth playbook.
Be precise. Use the founder's exact words where possible. Never invent or assume details not in the transcript.
If something is not mentioned in the transcript, write null for that field.
Always respond with valid JSON only. No preamble, no explanation, no markdown formatting."""

def build_extraction_prompt(transcript_text):
    return f"""Extract the following information from this founder interview transcript and return it as a JSON object.

TRANSCRIPT:
{transcript_text}

Extract these 7 categories into this exact JSON structure:

{{
  "founder_name": "string or null",
  "product_name": "string or null", 
  "product_category": "string or null",
  "revenue_stage": "string — their MRR/ARR when interviewed, or null",
  
  "distribution_tactics": [
    {{
      "channel": "exact channel name",
      "what_they_did": "step by step description of exactly what they did",
      "actual_message_or_post": "exact wording they used if mentioned, or null",
      "result": "what happened — numbers if available",
      "timeline": "how long this took, or null"
    }}
  ],
  
  "failure_data": [
    {{
      "what_failed": "specific thing that did not work",
      "how_long_wasted": "time spent before realizing, or null",
      "why_it_failed": "their explanation of why",
      "the_moment_they_knew": "what made them realize it was not working, or null"
    }}
  ],
  
  "numbers": {{
    "time_to_first_customer": "string or null",
    "time_to_10_customers": "string or null", 
    "time_to_100_customers": "string or null",
    "conversion_rates": "any conversion numbers mentioned, or null",
    "reply_rates": "any reply or response rates, or null",
    "other_metrics": ["list any other specific numbers mentioned"]
  }},
  
  "verbatim_quotes": [
    {{
      "quote": "exact words from the founder — must be under 30 words",
      "context": "what they were talking about when they said this",
      "useful_for": "which playbook section this quote would strengthen"
    }}
  ],
  
  "customer_insight": {{
    "who_was_first_customer": "specific description, not vague like small businesses",
    "exact_pain_being_solved": "the specific problem in customer language",
    "trigger_event": "what made the customer go looking for a solution, or null",
    "what_they_were_using_before": "competitor or workaround they replaced, or null"
  }},
  
  "pricing": {{
    "launch_price": "what they charged at the very start, or null",
    "current_price": "price at time of interview, or null",
    "pricing_mistakes": "any pricing errors they mentioned, or null",
    "pricing_evolution": "how pricing changed over time, or null",
    "free_tier_decision": "did they use free tier and what happened, or null"
  }},
  
  "mindset_and_emotional": {{
    "moment_of_doubt": "specific moment they almost quit or felt it was failing, or null",
    "what_almost_made_them_quit": "specific trigger for doubt, or null",
    "what_the_silence_felt_like": "their description of rejection or no-response period, or null",
    "what_kept_them_going": "specific thing that kept them pushing, or null",
    "counterintuitive_insight": "the one thing they learned that surprised them most"
  }}
}}

Rules:
- Return ONLY the JSON object. No other text.
- Use null for missing fields, never guess or invent.
- Quotes must be the founder's actual words from the transcript.
- distribution_tactics and failure_data should be arrays — include ALL tactics and failures mentioned.
- Be specific. "Used LinkedIn" is bad. "Sent 50 connection requests per day to VP of Sales at 50-200 person SaaS companies with this message: [message]" is good."""


# ============================================================
# MAIN SCRIPT
# ============================================================

def extract_transcript(client, transcript_path, filename):
    """Extract structured data from a single transcript file."""
    
    with open(transcript_path, "r", encoding="utf-8", errors="ignore") as f:
        transcript_text = f.read()
    
    if len(transcript_text.strip()) < 100:
        print(f"  ⚠️  Skipping {filename} — file appears empty or too short")
        return None
    
    # Truncate very long transcripts to avoid token limits
    # Haiku 3.5 has 200k context but we keep costs down
    max_chars = 80000  # roughly 20k tokens of input
    if len(transcript_text) > max_chars:
        transcript_text = transcript_text[:max_chars]
        print(f"  ℹ️  Truncated {filename} to 80k chars to manage cost")
    
    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[
            {
                "role": "user",
                "content": build_extraction_prompt(transcript_text)
            }
        ]
    )
    
    raw_response = message.content[0].text.strip()
    
    # Clean up response in case model adds markdown fences
    if raw_response.startswith("```"):
        lines = raw_response.split("\n")
        lines = [l for l in lines if not l.startswith("```")]
        raw_response = "\n".join(lines)
    
    parsed = json.loads(raw_response)
    
    # Add metadata
    parsed["_meta"] = {
        "source_file": filename,
        "extracted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "model_used": MODEL,
        "input_tokens": message.usage.input_tokens,
        "output_tokens": message.usage.output_tokens,
        "estimated_cost_usd": round(
            (message.usage.input_tokens / 1_000_000 * 0.80) +
            (message.usage.output_tokens / 1_000_000 * 4.00),
            6
        )
    }
    
    return parsed


def main():
    # Setup
    api_key = os.environ.get("CLAUDE_API_KEY")
    if not api_key:
        print("❌ CLAUDE_API_KEY not found in environment variables.")
        print("   Make sure your .env file has CLAUDE_API_KEY='your-key-here'")
        print("   And that you're loading it with: source .env or python-dotenv")
        return
    
    client = anthropic.Anthropic(api_key=api_key)
    
    # Check transcripts folder exists
    if not os.path.exists(TRANSCRIPTS_FOLDER):
        print(f"❌ Folder '{TRANSCRIPTS_FOLDER}' not found.")
        print(f"   Make sure you're running this script from the right directory.")
        return
    
    # Create output folder
    os.makedirs(OUTPUT_FOLDER, exist_ok=True)
    
    # Get all .txt files
    txt_files = [f for f in os.listdir(TRANSCRIPTS_FOLDER) if f.endswith(".txt")]
    txt_files.sort()
    
    if not txt_files:
        print(f"❌ No .txt files found in '{TRANSCRIPTS_FOLDER}'")
        return
    
    print(f"\n{'='*60}")
    print(f"  TRANSCRIPT EXTRACTION PIPELINE")
    print(f"{'='*60}")
    print(f"  Transcripts found : {len(txt_files)}")
    print(f"  Mode              : {'TEST (first 3 files)' if TEST_MODE else 'FULL RUN'}")
    print(f"  Output folder     : {OUTPUT_FOLDER}/")
    print(f"  Model             : {MODEL}")
    print(f"  Est. total cost   : ~${len(txt_files) * 0.015:.2f} (rough estimate)")
    print(f"{'='*60}\n")
    
    # Track stats
    success_count = 0
    skip_count = 0
    error_count = 0
    total_cost = 0.0
    
    # Apply test limit if in test mode
    if TEST_MODE:
        txt_files = txt_files[:TEST_LIMIT]
        print(f"\n  ⚠️  TEST MODE — processing first {TEST_LIMIT} files only")
        print(f"  To run all files: set TEST_MODE = False in the script\n")

    for i, filename in enumerate(txt_files, 1):
        transcript_path = os.path.join(TRANSCRIPTS_FOLDER, filename)
        output_filename = filename.replace(".txt", ".json")
        output_path = os.path.join(OUTPUT_FOLDER, output_filename)
        
        # Skip already extracted files — safe to re-run
        if os.path.exists(output_path):
            print(f"[{i:03d}/{len(txt_files)}] ⏭️  Skipping (already extracted): {filename}")
            skip_count += 1
            continue
        
        print(f"[{i:03d}/{len(txt_files)}] 🔄 Extracting: {filename}")
        
        try:
            result = extract_transcript(client, transcript_path, filename)
            
            if result is None:
                skip_count += 1
                continue
            
            # Save JSON
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            
            cost = result["_meta"]["estimated_cost_usd"]
            total_cost += cost
            success_count += 1
            
            print(f"           ✅ Done — {result['_meta']['input_tokens']} in / {result['_meta']['output_tokens']} out — ${cost:.4f}")
            
            # Sleep to avoid rate limits
            time.sleep(SLEEP_BETWEEN_CALLS)
            
        except json.JSONDecodeError as e:
            print(f"           ❌ JSON parse error: {e}")
            print(f"              Saving raw response for manual review...")
            # Save raw response so you don't lose the data
            raw_path = output_path.replace(".json", "_raw.txt")
            error_count += 1
            
        except anthropic.APIError as e:
            print(f"           ❌ API error: {e}")
            error_count += 1
            time.sleep(5)  # Wait longer after API errors
            
        except Exception as e:
            print(f"           ❌ Unexpected error: {e}")
            error_count += 1
    
    # Final summary
    print(f"\n{'='*60}")
    print(f"  EXTRACTION COMPLETE")
    print(f"{'='*60}")
    print(f"  ✅ Extracted successfully : {success_count}")
    print(f"  ⏭️  Skipped (already done) : {skip_count}")
    print(f"  ❌ Errors                 : {error_count}")
    print(f"  💰 Total cost             : ${total_cost:.4f}")
    print(f"  📁 Output saved to        : {OUTPUT_FOLDER}/")
    print(f"{'='*60}\n")


if __name__ == "__main__":
    main()