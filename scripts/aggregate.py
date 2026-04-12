import os
import json
from pathlib import Path

# ============================================================
# CONFIGURATION
# ============================================================

EXTRACTED_FOLDER = "extracted"      # your 138 JSON files
BUNDLES_FOLDER = "bundles"          # where topic bundles go

# ============================================================
# HELPER FUNCTIONS
# ============================================================

def load_all_json_files(folder):
    """Load all JSON files from extracted folder."""
    files = []
    for filepath in sorted(Path(folder).glob("*.json")):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                files.append(data)
        except Exception as e:
            print(f"  ⚠️  Could not load {filepath.name}: {e}")
    return files

def save_bundle(bundle_name, data, description):
    """Save a bundle to the bundles folder."""
    os.makedirs(BUNDLES_FOLDER, exist_ok=True)
    filepath = os.path.join(BUNDLES_FOLDER, f"{bundle_name}.json")
    output = {
        "bundle_name": bundle_name,
        "description": description,
        "total_entries": len(data),
        "data": data
    }
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"  ✅ {bundle_name}.json — {len(data)} entries")

def get_meta(founder):
    """Extract basic founder identity for context."""
    return {
        "founder_name": founder.get("founder_name"),
        "product_name": founder.get("product_name"),
        "product_category": founder.get("product_category"),
        "revenue_stage": founder.get("revenue_stage"),
        "source_file": founder.get("_meta", {}).get("source_file")
    }

# ============================================================
# BUNDLE BUILDERS
# ============================================================

def build_bundle_01_mindset_failures(founders):
    """Part 0 — Founder Mindset and Failures"""
    entries = []
    for f in founders:
        mindset = f.get("mindset_and_emotional", {})
        failures = f.get("failure_data", [])

        # Only include if there's actual mindset or failure content
        has_mindset = any(v for v in mindset.values() if v)
        has_failures = len(failures) > 0

        if has_mindset or has_failures:
            entries.append({
                **get_meta(f),
                "mindset_and_emotional": mindset,
                "failure_data": failures
            })

    save_bundle(
        "bundle_01_mindset_failures",
        entries,
        "Feeds Part 0. Founder mindset stories, moments of doubt, what almost made them quit, failure patterns."
    )

def build_bundle_02_validation_first_customer(founders):
    """Part 1.1-1.4 — Validation and First Customer"""
    entries = []
    for f in founders:
        numbers = f.get("numbers", {})
        tactics = f.get("distribution_tactics", [])
        customer = f.get("customer_insight", {})

        # Filter tactics relevant to early validation
        early_tactics = [
            t for t in tactics
            if any(kw in str(t).lower() for kw in [
                "waitlist", "landing page", "pre-sale", "presale",
                "first customer", "demo", "validation", "signup",
                "sign up", "pre-launch", "prelaunch", "tweet", "post"
            ])
        ]

        time_to_first = numbers.get("time_to_first_customer")
        time_to_10 = numbers.get("time_to_10_customers")

        if early_tactics or time_to_first or time_to_10:
            entries.append({
                **get_meta(f),
                "validation_tactics": early_tactics,
                "time_to_first_customer": time_to_first,
                "time_to_10_customers": time_to_10,
                "customer_insight": customer
            })

    save_bundle(
        "bundle_02_validation_first_customer",
        entries,
        "Feeds Part 1.1-1.4. How founders validated before building, pre-sales, waitlists, first customer stories."
    )

def build_bundle_03_icp_customer_language(founders):
    """Part 1.5-1.7 — ICP and Customer Language"""
    entries = []
    for f in founders:
        customer = f.get("customer_insight", {})
        quotes = f.get("verbatim_quotes", [])

        # Filter quotes about customer pain or language
        customer_quotes = [
            q for q in quotes
            if any(kw in str(q).lower() for kw in [
                "pain", "problem", "struggle", "frustrat", "customer",
                "user", "need", "want", "hate", "annoying", "workflow"
            ])
        ]

        has_customer_data = any(v for v in customer.values() if v)

        if has_customer_data or customer_quotes:
            entries.append({
                **get_meta(f),
                "customer_insight": customer,
                "customer_language_quotes": customer_quotes
            })

    save_bundle(
        "bundle_03_icp_customer_language",
        entries,
        "Feeds Part 1.5-1.7. Who exactly was their customer, exact pain language, trigger events, what they replaced."
    )

def build_bundle_04_positioning_messaging(founders):
    """Part 2 — Positioning and Messaging"""
    entries = []
    for f in founders:
        quotes = f.get("verbatim_quotes", [])
        customer = f.get("customer_insight", {})

        # Filter quotes about positioning, messaging, copy
        positioning_quotes = [
            q for q in quotes
            if any(kw in str(q).lower() for kw in [
                "position", "message", "copy", "landing", "headline",
                "describe", "explain", "pitch", "value", "outcome",
                "transform", "result", "better than", "different"
            ])
        ]

        entries.append({
            **get_meta(f),
            "product_category": f.get("product_category"),
            "customer_insight": customer,
            "positioning_quotes": positioning_quotes,
            "all_quotes": quotes
        })

    save_bundle(
        "bundle_04_positioning_messaging",
        entries,
        "Feeds Part 2. How founders positioned their product, customer language for copy, what made them different."
    )

def build_bundle_05_pricing(founders):
    """Part 3 — Pricing"""
    entries = []
    for f in founders:
        pricing = f.get("pricing", {})
        quotes = f.get("verbatim_quotes", [])

        # Filter pricing-related quotes
        pricing_quotes = [
            q for q in quotes
            if any(kw in str(q).lower() for kw in [
                "price", "pricing", "charge", "paid", "free",
                "subscription", "lifetime", "mrr", "revenue", "money",
                "cheap", "expensive", "discount", "trial"
            ])
        ]

        has_pricing = any(v for v in pricing.values() if v)

        if has_pricing or pricing_quotes:
            entries.append({
                **get_meta(f),
                "pricing": pricing,
                "pricing_quotes": pricing_quotes,
                "numbers": {
                    "revenue_stage": f.get("revenue_stage"),
                    "other_metrics": f.get("numbers", {}).get("other_metrics", [])
                }
            })

    save_bundle(
        "bundle_05_pricing",
        entries,
        "Feeds Part 3. Launch prices, pricing mistakes, free tier decisions, pricing evolution, what they charged."
    )

def build_bundle_06_first_10_customers(founders):
    """Part 4 — Finding First 10 Customers"""
    entries = []
    for f in founders:
        tactics = f.get("distribution_tactics", [])
        numbers = f.get("numbers", {})

        # All distribution tactics relevant to early customer acquisition
        early_acquisition = [
            t for t in tactics
            if any(kw in str(t).lower() for kw in [
                "reddit", "twitter", "linkedin", "cold", "outreach",
                "dm", "email", "community", "forum", "network",
                "referral", "word of mouth", "friend", "manual",
                "demo", "loom", "video", "review", "competitor",
                "job board", "partnership", "affiliate", "connector"
            ])
        ]

        if early_acquisition:
            entries.append({
                **get_meta(f),
                "early_acquisition_tactics": early_acquisition,
                "time_to_first_customer": numbers.get("time_to_first_customer"),
                "time_to_10_customers": numbers.get("time_to_10_customers"),
                "time_to_100_customers": numbers.get("time_to_100_customers"),
                "reply_rates": numbers.get("reply_rates"),
                "conversion_rates": numbers.get("conversion_rates")
            })

    save_bundle(
        "bundle_06_first_10_customers",
        entries,
        "Feeds Part 4. Every manual tactic used to get first customers — Reddit, DMs, cold email, community, demos."
    )

def build_bundle_07_conversion_onboarding(founders):
    """Part 6 — Conversion Infrastructure"""
    entries = []
    for f in founders:
        tactics = f.get("distribution_tactics", [])
        numbers = f.get("numbers", {})
        quotes = f.get("verbatim_quotes", [])

        # Filter conversion-related tactics
        conversion_tactics = [
            t for t in tactics
            if any(kw in str(t).lower() for kw in [
                "onboard", "trial", "conversion", "demo call", "sales call",
                "email sequence", "nurture", "follow up", "follow-up",
                "paid", "convert", "churn", "retain", "activation",
                "webinar", "objection"
            ])
        ]

        conversion_quotes = [
            q for q in quotes
            if any(kw in str(q).lower() for kw in [
                "onboard", "trial", "convert", "churn", "retain",
                "demo", "sales", "objection", "paid", "subscribe"
            ])
        ]

        conversion_rate = numbers.get("conversion_rates")

        if conversion_tactics or conversion_quotes or conversion_rate:
            entries.append({
                **get_meta(f),
                "conversion_tactics": conversion_tactics,
                "conversion_quotes": conversion_quotes,
                "conversion_rate": conversion_rate,
                "other_metrics": numbers.get("other_metrics", [])
            })

    save_bundle(
        "bundle_07_conversion_onboarding",
        entries,
        "Feeds Part 6. Demo calls, trial-to-paid conversion, onboarding sequences, objection handling, churn."
    )

def build_bundle_08_failures_pivots(founders):
    """Part 7 — When It's Not Working"""
    entries = []
    for f in founders:
        failures = f.get("failure_data", [])
        mindset = f.get("mindset_and_emotional", {})
        quotes = f.get("verbatim_quotes", [])

        # Filter pivot/failure quotes
        failure_quotes = [
            q for q in quotes
            if any(kw in str(q).lower() for kw in [
                "fail", "didn't work", "wrong", "mistake", "pivot",
                "quit", "stop", "kill", "shut", "change", "restart",
                "lesson", "learn", "wrong direction"
            ])
        ]

        has_failures = len(failures) > 0
        has_doubt = mindset.get("moment_of_doubt") or mindset.get("what_almost_made_them_quit")

        if has_failures or has_doubt or failure_quotes:
            entries.append({
                **get_meta(f),
                "failure_data": failures,
                "doubt_moments": {
                    "moment_of_doubt": mindset.get("moment_of_doubt"),
                    "what_almost_made_them_quit": mindset.get("what_almost_made_them_quit"),
                    "what_kept_them_going": mindset.get("what_kept_them_going")
                },
                "failure_quotes": failure_quotes
            })

    save_bundle(
        "bundle_08_failures_pivots",
        entries,
        "Feeds Part 7. Failure types, pivot stories, what almost made them quit, how they diagnosed problems."
    )

def build_bundle_09_scaling_10_to_100(founders):
    """Part 8 — From 10 to 100"""
    entries = []
    for f in founders:
        tactics = f.get("distribution_tactics", [])
        numbers = f.get("numbers", {})
        pricing = f.get("pricing", {})

        # Filter scaling-related tactics
        scaling_tactics = [
            t for t in tactics
            if any(kw in str(t).lower() for kw in [
                "scale", "system", "automat", "hire", "team", "crm",
                "seo", "content", "youtube", "channel", "double down",
                "focus", "double", "100", "growth", "expand"
            ])
        ]

        # Include founders who have meaningful revenue to talk about scaling
        revenue = f.get("revenue_stage", "") or ""
        is_at_scale = any(kw in revenue.lower() for kw in [
            "k mrr", "k arr", "m arr", "million", "100k", "50k", "42k"
        ])

        if scaling_tactics or is_at_scale:
            entries.append({
                **get_meta(f),
                "scaling_tactics": scaling_tactics,
                "all_tactics": tactics,
                "pricing_evolution": pricing.get("pricing_evolution"),
                "numbers": numbers,
                "counterintuitive_insight": f.get("mindset_and_emotional", {}).get("counterintuitive_insight")
            })

    save_bundle(
        "bundle_09_scaling_10_to_100",
        entries,
        "Feeds Part 8. Scaling tactics, channel doubling down, pricing evolution, ICP sharpening, hiring signals."
    )

def build_bundle_10_quotes_index(founders):
    """Appendix F — Master Quotes and Case Study Index"""
    entries = []
    for f in founders:
        quotes = f.get("verbatim_quotes", [])
        if quotes:
            entries.append({
                **get_meta(f),
                "verbatim_quotes": quotes,
                "counterintuitive_insight": f.get("mindset_and_emotional", {}).get("counterintuitive_insight"),
                "breakthrough_tactic": f.get("distribution_tactics", [{}])[0] if f.get("distribution_tactics") else None
            })

    save_bundle(
        "bundle_10_quotes_index",
        entries,
        "Feeds Appendix F. Every founder quote indexed with context and which section it belongs to."
    )

# ============================================================
# MAIN
# ============================================================

def main():
    print(f"\n{'='*60}")
    print(f"  AGGREGATOR — BUILDING TOPIC BUNDLES")
    print(f"{'='*60}")

    # Load all extracted JSON files
    print(f"\n  Loading files from {EXTRACTED_FOLDER}/...")
    founders = load_all_json_files(EXTRACTED_FOLDER)
    print(f"  Loaded {len(founders)} founder files\n")

    if not founders:
        print("❌ No JSON files found in extracted/ folder")
        return

    print(f"  Building bundles...\n")

    # Build all bundles
    build_bundle_01_mindset_failures(founders)
    build_bundle_02_validation_first_customer(founders)
    build_bundle_03_icp_customer_language(founders)
    build_bundle_04_positioning_messaging(founders)
    build_bundle_05_pricing(founders)
    build_bundle_06_first_10_customers(founders)
    build_bundle_07_conversion_onboarding(founders)
    build_bundle_08_failures_pivots(founders)
    build_bundle_09_scaling_10_to_100(founders)
    build_bundle_10_quotes_index(founders)

    # Summary
    bundle_files = list(Path(BUNDLES_FOLDER).glob("*.json"))
    total_size = sum(f.stat().st_size for f in bundle_files) / 1024

    print(f"\n{'='*60}")
    print(f"  AGGREGATION COMPLETE")
    print(f"{'='*60}")
    print(f"  Bundles created  : {len(bundle_files)}")
    print(f"  Total size       : {total_size:.1f} KB")
    print(f"  Output folder    : {BUNDLES_FOLDER}/")
    print(f"{'='*60}\n")
    print(f"  Next step: feed each bundle to Sonnet to write")
    print(f"  the corresponding playbook section.\n")

if __name__ == "__main__":
    main()