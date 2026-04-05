"""
organize_sources.py
-------------------
Copies source files from extracted/ and transcripts4/ into
organized folders per subsection, ready to upload to Claude.

Run from project root:
    python organize_sources.py
"""

import os
import shutil

OUTPUT_DIR = "subsection_sources"

# Exact filenames mapped to each subsection
# Each entry: (source_folder, exact_filename)

SOURCE_MAP = {
    "0.1_builders_disease": [
        ("extracted", "How We Built a $10K-mo SaaS.json"),
        ("extracted", "My mobile app made $800K in 365 days.json"),
        ("extracted", "I Spent 24 Hours With Roblox Millionaires.json"),
        ("extracted", "How I Finally Built a $10K-Month SaaS (30 Failures).json"),
        ("transcripts4", "389: RightMessage: From SaaS Founder Fatigue to Focused Growth - with Brennan Dunn.txt"),
        ("transcripts4", "375: Anvil: From Zero Sales Skills to 7-Figure ARR SaaS.txt"),
    ],
    "0.2_ego_business": [
        ("extracted", "How I Built a $4M Business (Simple Strategy).json"),
        ("extracted", "How We Built It: $30K-month Mobile App.json"),
        ("extracted", "I Quit My Job & Accidentally Built A $10M Business.json"),
        ("transcripts4", "Casper's real competitor was a sleep pill. Sales jumped 37%..txt"),
        ("transcripts4", "Founder Clarity: Why Successful SaaS Startups Learn to Say No (Parabola) #saas.txt"),
    ],
    "0.3_feedback_trap": [
        ("extracted", "The Underdog: He Turned His Last $4,000 Into $48M.json"),
        ("extracted", "How I Built It: $12K-Month Micro SaaS.json"),
        ("extracted", "The Underdog: He Turned His Last $1,000 Into $150M.json"),
        ("transcripts4", "Mastering Early-Stage SaaS Validation #saas (GUIDEcx).txt"),
        ("transcripts4", "392: DoControl: A Founder's Lessons on Validating & Selling Your SaaS - with Adam Gavish.txt"),
    ],
    "0.4_distribution": [
        ("extracted", "I make $40K-month with this one website.json"),
        ("extracted", "How I Used Reddit To Build a $25K-Month Business.json"),
        ("extracted", "How I Built a $12K-Month Micro-SaaS.json"),
        ("extracted", "I Make $250K-Month From 20 Apps.json"),
        ("transcripts4", "From $0 to $1M ARR: Our Outbound SaaS Journey (Banzai)  #saas.txt"),
        ("transcripts4", "Cold Email Tactics for SaaS Growth #saas (CommandBar).txt"),
    ],
    "0.5_consistency": [
        ("extracted", "He Quit His Job And Makes $10M-Year Writing Online.json"),
        ("extracted", "How I Used Twitter to Hit $10K-Month.json"),
        ("extracted", "I Make $1M-Year As An Introvert.json"),
        ("extracted", "I Spent 24 Hours With Roblox Millionaires.json"),
        ("transcripts4", "Bootstrapped SaaS: From $0 to $1M ARR - 3 Times! (Adam Robinson).txt"),
        ("transcripts4", "377: Boast.ai: The Tough Road to SaaS Success and Beyond - with Lloyed Lobo.txt"),
    ],
    "0.6_postmortem_files": [
        ("extracted", "The Underdog: From $10-hr to $1.5M-Year.json"),
        ("extracted", "How I Finally Built a $10K-Month SaaS (30 Failures).json"),
        ("extracted", "I Got Rejected From YC, Then Built a $200M Startup.json"),
        ("extracted", "Faceless: From Immigrant to $1M-Year.json"),
        ("extracted", "I Spent 24 Hours With Roblox Millionaires.json"),
        ("transcripts4", "387: Levanta: From Fiverr Side Gig to $3M ARR SaaS - with Ian Brodie.txt"),
        ("transcripts4", "A Customer Called Just to Say \"I Feel Lonely.\" It Changed Everything..txt"),
    ],
    "1.1_painkiller_test": [
        ("extracted", "The Underdog: From $10-hr to $1.5M-Year.json"),
        ("extracted", "How We Built It: $30K-month Mobile App.json"),
        ("extracted", "How I Built It: $30K-month Micro-SaaS (Subscribr Breakdown).json"),
        ("transcripts4", "She'd Never Run a Sales Call. Then Closed a $100K Deal..txt"),
        ("transcripts4", "Casper's real competitor was a sleep pill. Sales jumped 37%..txt"),
    ],
    "1.2_validation": [
        ("extracted", "How We Built a $10K-mo SaaS.json"),
        ("extracted", "How I Built It: $30K-month Micro-SaaS (Subscribr Breakdown).json"),
        ("extracted", "From Zero to $42K-Month in 90 Days with AI.json"),
        ("extracted", "I Make $1M-Month From Bed.json"),
        ("transcripts4", "Mastering Early-Stage SaaS Validation #saas (GUIDEcx).txt"),
        ("transcripts4", "He Borrowed His Dad's Retirement Money. Built a $10M SaaS..txt"),
    ],
    "1.3_reading_market": [
        ("extracted", "I rebuilt a $1B app and now make $14K-month.json"),
        ("extracted", "How I Used Reddit To Build a $25K-Month Business.json"),
        ("extracted", "I Make $250K-Month From 20 Apps.json"),
        ("extracted", "How I Built a $4M Business (Simple Strategy).json"),
        ("transcripts4", "Casper's real competitor was a sleep pill. Sales jumped 37%..txt"),
        ("transcripts4", "Avoid Founder Mistakes: SaaS Secrets #saas (pganalyze).txt"),
    ],
    "1.4_first_customer": [
        ("extracted", "How I Built It: $30K-month Micro-SaaS (Subscribr Breakdown).json"),
        ("extracted", "How I Built a $12K-Month Micro-SaaS.json"),
        ("extracted", "From Zero to $42K-Month in 90 Days with AI.json"),
        ("extracted", "How We Grew Our App to $30K-Month - (done posted in X howtogrowsaas).json"),
        ("transcripts4", "Mastering Early-Stage SaaS Validation #saas (GUIDEcx).txt"),
        ("transcripts4", "387: Levanta: From Fiverr Side Gig to $3M ARR SaaS - with Ian Brodie.txt"),
    ],
    "1.5_defining_customer": [
        ("extracted", "I built a $14K-month SaaS using Discord.json"),
        ("extracted", "The Underdog: He Turned His Last $1,000 Into $150M.json"),
        ("transcripts4", "From $0 to $1M ARR: Our Outbound SaaS Journey (Banzai)  #saas.txt"),
        ("transcripts4", "Focus Wins: The Power of One ICP #saas (Duda).txt"),
        ("transcripts4", "Community Driven SaaS Revolution #saas (Boast.ai).txt"),
    ],
    "1.6_five_questions": [
        ("extracted", "The Underdog: He Turned His Last $4,000 Into $48M.json"),
        ("transcripts4", "Casper's real competitor was a sleep pill. Sales jumped 37%..txt"),
        ("transcripts4", "Mastering Early-Stage SaaS Validation #saas (GUIDEcx).txt"),
        ("transcripts4", "392: DoControl: A Founder's Lessons on Validating & Selling Your SaaS - with Adam Gavish.txt"),
    ],
    "1.7_customer_language": [
        ("extracted", "How I Built a $12K-Month Micro-SaaS.json"),
        ("extracted", "How I Used Reddit To Build a $25K-Month Business.json"),
        ("extracted", "I rebuilt a $1B app and now make $14K-month.json"),
        ("extracted", "I built a $14K-month SaaS using Discord.json"),
        ("transcripts4", "From $0 to $1M ARR: Our Outbound SaaS Journey (Banzai)  #saas.txt"),
    ],
    "1.8_b2b_vs_b2c": [
        ("extracted", "Faceless: From Immigrant to $1M-Year.json"),
        ("extracted", "How I Finally Built a $10K-Month SaaS (30 Failures).json"),
        ("extracted", "How I Built It: $9K-Month Micro-SaaS.json"),
        ("transcripts4", "Solo Founder's 8-Figure SaaS Journey #saas (Airbase).txt"),
        ("transcripts4", "A SaaS Founder's Bootstrap Lessons #saas (Pointerpro).txt"),
    ],
    "1.9_build_or_dont": [
        ("extracted", "I Spent 24 Hours With Roblox Millionaires.json"),
        ("extracted", "How We Built a $10K-mo SaaS.json"),
        ("extracted", "I Built A $1M SaaS In 87 Days.json"),
        ("transcripts4", "375: Anvil: From Zero Sales Skills to 7-Figure ARR SaaS.txt"),
        ("transcripts4", "412: Tilled: How Firing Customers Helped Build a 7-Figure SaaS - with Caleb Avery.txt"),
    ],
}


def main():
    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)

    total_copied = 0
    total_missing = 0

    for subsection, sources in SOURCE_MAP.items():
        section_dir = os.path.join(OUTPUT_DIR, subsection)
        os.makedirs(section_dir, exist_ok=True)

        print(f"\n{'='*60}")
        print(f"  {subsection}")
        print(f"{'='*60}")

        for folder, filename in sources:
            filepath = os.path.join(folder, filename)
            if os.path.exists(filepath):
                dest = os.path.join(section_dir, filename)
                shutil.copy2(filepath, dest)
                size_kb = os.path.getsize(filepath) / 1024
                print(f"  ✓ {filename} ({size_kb:.0f} KB)")
                total_copied += 1
            else:
                print(f"  ✗ NOT FOUND: {filepath}")
                total_missing += 1

    print(f"\n{'='*60}")
    print(f"DONE")
    print(f"  Copied: {total_copied} files")
    print(f"  Missing: {total_missing} files")
    print(f"  Output: {OUTPUT_DIR}/")
    print(f"{'='*60}")

    if total_missing > 0:
        print(f"\n⚠ {total_missing} files not found.")
        print(f"  Check exact filenames in extracted/ and transcripts4/")

    print(f"\n\nUPLOAD CHEAT SHEET")
    print(f"{'='*60}")
    for subsection in SOURCE_MAP:
        section_dir = os.path.join(OUTPUT_DIR, subsection)
        files = sorted(os.listdir(section_dir)) if os.path.exists(section_dir) else []
        label = subsection.split("_", 1)[1].replace("_", " ").title()
        num = subsection.split("_")[0]
        print(f"\n  Write {num} {label}:")
        for f in files:
            size_kb = os.path.getsize(os.path.join(section_dir, f)) / 1024
            print(f"    📎 {f} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    main()