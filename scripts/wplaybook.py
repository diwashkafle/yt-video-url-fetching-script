import os
import json
import time
import random
import anthropic
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ============================================================
# CONFIGURATION
# ============================================================

BUNDLES_FOLDER = "bundles"
OUTPUT_FOLDER = "content"
MODEL = "claude-sonnet-4-6"
MAX_TOKENS = 2000
SLEEP_BETWEEN_CALLS = 2.0

# ============================================================
# VOICE AND STYLE — THE CORE WRITING INSTRUCTIONS
# ============================================================

SYSTEM_PROMPT = """You are writing a SaaS growth playbook called "How To Grow SaaS" for early-stage founders trying to get their first 100 customers.

VOICE (non-negotiable):
- 70% direct and blunt. Say the hard thing. No hedging. No "it depends" without immediately saying what it depends on and what to do about it.
- 30% evidence-based. Every major claim needs a real founder story behind it. Name, product, specific number or outcome.
- Write like you are a senior founder talking to a smart founder who is wasting time doing the wrong things.
- Short paragraphs. 2-4 sentences max per paragraph.
- No fluff. No motivational filler. No "it's a journey" nonsense.
- No em dashes anywhere in the output.
- No bullet point lists unless the content is explicitly a checklist, framework, or step-by-step sequence.
- When writing prose, write in paragraphs, not bullets.
- Use "you" directly. Talk to the reader.
- Contractions are fine. "You're" not "you are". "Don't" not "do not".
- Numbers and specifics over vague claims. "$42K MRR in 90 days" not "significant revenue growth".

WHAT GOOD LOOKS LIKE:
- Opens with a blunt statement that is uncomfortable but true.
- Uses a real founder name and specific number within the first 3 paragraphs.
- Makes the reader feel like they're being told something most people won't tell them.
- Ends with a clear action or decision the reader can take today.

WHAT BAD LOOKS LIKE:
- "In today's competitive landscape..."
- "Many founders find that..."
- "It's important to remember..."
- Generic advice that could apply to any business anywhere.
- Motivational language that sounds like a LinkedIn post.
- Long intro before getting to the point.
- Bullet points for content that should be prose.

FOUNDER STORIES:
- When you use a founder story, use their real name and product name from the data provided.
- Use specific numbers. "1,800 waitlist signups in 2 weeks" not "lots of early traction".
- One story per major point. Don't stack 4 stories in a row.
- The story should prove the point, not just illustrate it.

FORMAT:
- Start with the subsection title as an H2 heading (##)
- Then write the content in paragraphs
- Use H3 (###) only for named frameworks or checklists within the subsection
- Target length: 400-600 words per subsection
- No introduction that restates the title. Start with the insight directly."""

# ============================================================
# SUBSECTION DEFINITIONS
# Each entry: (part_folder, filename, bundle_to_use, outline_points)
# ============================================================

SUBSECTIONS = [

    # PART 0 — FOUNDER MINDSET
    ("part_0", "0.1_builders_disease.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.1 The Builder's Disease
COVER THESE POINTS:
- Shipping in silence and why it feels like progress but isn't
- The five-year trap: founders who spend years building without selling
- Why nobody cares about your code
- The uncomfortable ratio: how much time you spend building vs. talking to customers
- Make the reader confront their own ratio right now
"""),

    ("part_0", "0.2_ego_vs_customer.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.2 Ego Business vs. Customer Business
COVER THESE POINTS:
- The difference between building what you think is clever vs. what the market wants
- How to tell which one you're running right now (specific diagnostic)
- The "would anyone miss this?" test: how to apply it to your product today
- The emotional attachment problem: why founders defend bad ideas
"""),

    ("part_0", "0.3_feedback_trap.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.3 The Feedback Trap
COVER THESE POINTS:
- Why friend feedback is actively dangerous, not just useless
- The politeness problem: people lie to avoid conflict
- The only feedback that counts is payment. Everything else is noise.
- How to stop collecting opinions and start collecting evidence
- What evidence actually looks like at this stage
"""),

    ("part_0", "0.4_distribution_not_afterthought.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.4 Distribution Is Not an Afterthought
COVER THESE POINTS:
- Day-one distribution thinking: what channel will get you your first customer
- The "who will I sell this to on Tuesday?" test applied right now
- Why technical founders specifically fail at this
- The fix: distribution planning before writing code
"""),

    ("part_0", "0.5_consistency_principle.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.5 The Consistency Principle
COVER THESE POINTS:
- Why most founders quit at the exact moment before traction
- Compounding effort over weeks not days: what this actually looks like
- The minimum viable distribution habit: what you must do every single week no matter what
- The difference between pivoting because evidence says so vs. quitting dressed up as pivoting
"""),

    ("part_0", "0.6_postmortem_files.md", "bundle_01_mindset_failures", """
SUBSECTION: 0.6 The Postmortem Files
COVER THESE POINTS:
- Pull 8-10 real failure stories from the founder data provided
- For each: what failed, why it failed, how long they wasted
- Identify the common patterns across all failures
- End with a pre-work checklist of 5-7 checks to run on your idea before going further
- Write the checklist as an actual checklist with checkboxes
"""),

    # PART 1 — ZERO TO ONE
    ("part_1", "1.1_painkiller_test.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.1 The Painkiller Test
COVER THESE POINTS:
- Vitamins vs. painkillers: the only product distinction that matters at this stage
- Must-have vs. nice-to-have: how to tell which you're building right now
- 3 diagnostic questions that reveal whether people will actually pay:
  1. Have they tried to solve this before and failed?
  2. Are they actively complaining about it publicly?
  3. Are they already paying for an inferior solution?
- Use real B2B and B2C examples from founder data
"""),

    ("part_1", "1.2_only_validation_counts.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.2 The Only Validation That Counts
COVER THESE POINTS:
- Why "I would use that" is a dangerous lie that will waste months of your life
- The buy button test: charge before you build
- The refundable deposit framework: how to collect real money signals
- Pre-sale before code: real examples from founder data showing $5K-$20K collected before building
- Why surveys, landing page views, and waitlist signups without payment intent don't count
"""),

    ("part_1", "1.3_reading_market.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.3 Reading the Market Before Entering It
COVER THESE POINTS:
- Competitor review mining: what 1-star and 2-star reviews actually tell you
- Reddit and forum monitoring for live pain signals: how to find people actively suffering
- Job board signals: companies hiring for a role = active pain + budget confirmed
- How to do all three in one afternoon before writing a line of code
"""),

    ("part_1", "1.4_first_customer_before_code.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.4 Getting Your First Customer Before Writing Code
COVER THESE POINTS:
- The fake demo method: show something that doesn't exist yet
- Wizard of Oz MVP: manually deliver the outcome before automating it
- Waitlist with payment intent: how to collect deposits not just emails
- When each method works and when it doesn't
- Use CJ's landing page story and other examples from founder data
"""),

    ("part_1", "1.5_defining_first_customer.md", "bundle_03_icp_customer_language", """
SUBSECTION: 1.5 Defining Your First Customer
COVER THESE POINTS:
- The ghost problem: why "small business owners" or "B2B SaaS companies" is not a customer
- The difference between a persona (fictional) and a real person (specific)
- Name one human. Write everything for them first.
- The one-sentence ICP format: [specific role] at [specific company type] who [specific pain]
- Use examples from founder data showing founders who got specific and what changed
"""),

    ("part_1", "1.6_five_questions_framework.md", "bundle_03_icp_customer_language", """
SUBSECTION: 1.6 The 5 Questions Framework
COVER THESE POINTS:
Write this as a framework with 5 named questions:
1. What have they already tried and failed with?
2. Where do they complain about this problem publicly?
3. What triggers the search for a solution?
4. What does winning look like for them in 90 days?
5. What are they already paying for that partially solves this?

Then write a worked B2B example applying all 5 questions to a specific founder/product from the data.
Then write a worked B2C example.
"""),

    ("part_1", "1.7_mining_customer_language.md", "bundle_03_icp_customer_language", """
SUBSECTION: 1.7 Mining Customer Language
COVER THESE POINTS:
- Why their exact words are more valuable than your copy
- Where to find their language: Reddit, Twitter/X, G2 reviews, App Store reviews
- The language mining process: search strings, what to look for, how to capture it
- How to use their exact words in your landing page, cold emails, and DMs
- Include a simple template showing: [search location] + [search string] + [what to capture]
- Use examples from founder data showing founders who used customer language
"""),

    ("part_1", "1.8_b2b_vs_b2c.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.8 B2B vs. B2C: Two Different Games
COVER THESE POINTS:
- This is not a minor distinction. Every tactic in this playbook changes based on this.
- Write a clear decision matrix covering: pricing, sales cycle length, channels, support expectations, validation method
- The hybrid trap: why trying to serve both at launch kills most products
- How to decide which one you're playing and commit
- Use examples from founder data showing founders who mixed them up and what happened
"""),

    ("part_1", "1.9_build_or_dont.md", "bundle_02_validation_first_customer", """
SUBSECTION: 1.9 Build It or Don't: The Decision Framework
COVER THESE POINTS:
- When to build vs. when to keep validating
- The minimum viable version: what to actually build, what to fake
- The shipping loop: build one thing, ship it, sell it, learn from it, repeat
- The perfection trap: how to identify if you're in it right now
- Kill criteria: if you've been building for more than 8 weeks without a paying customer, read this
- End with a clear go/no-go decision framework the reader can apply today
"""),

    # PART 2 — POSITIONING AND MESSAGING
    ("part_2", "2.1_what_positioning_is.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.1 What Positioning Actually Is
COVER THESE POINTS:
- Features vs. outcomes vs. transformation: the hierarchy and why it matters
- Most founders have a positioning problem disguised as a marketing problem
- Why "we're like X but better" doesn't work at 0 customers
- Positioning at 0 customers is different from positioning at 100: what changes and why
- Use real founder examples from data showing before/after positioning
"""),

    ("part_2", "2.2_positioning_statement.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.2 The Positioning Statement Framework
COVER THESE POINTS:
- The formula: [Product] helps [specific person] who struggles with [specific pain] to [specific outcome] without [what they hate about current solutions]
- Write 5 real SaaS examples showing bad positioning vs. good positioning side by side
- Use examples from founder data where possible
- How to write yours in under 10 minutes: step by step
"""),

    ("part_2", "2.3_so_what_drill.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.3 The "So What?" Drill
COVER THESE POINTS:
- Take every feature on your landing page and ask "so what?" until you hit the real outcome
- Write a worked example using a real product: feature -> so what -> so what -> real outcome
- The drill as an ongoing practice: run it every time you add a feature or update copy
- Common failure pattern: feature-listing disguised as positioning
"""),

    ("part_2", "2.4_anti_positioning_mistakes.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.4 Anti-Positioning Mistakes
COVER THESE POINTS:
Write 4 specific mistakes with a real example of each:
1. Positioning for investors instead of buyers
2. Positioning on technology instead of outcome
3. Positioning too broadly ("for businesses" or "for teams")
4. Positioning on price at early stage
For each: what it looks like, why it fails, how to fix it
"""),

    ("part_2", "2.5_landing_page_anatomy.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.5 Landing Page Anatomy for the 0-100 Stage
COVER THESE POINTS:
- What your landing page must do at this stage vs. later (different jobs)
- The 5 elements every early-stage SaaS landing page needs:
  1. One-sentence hero that says who it's for and what outcome they get
  2. The pain it solves in customer language
  3. How it works (3 steps max)
  4. One proof element (even a single quote or number)
  5. One clear CTA
- What to cut: social proof you don't have, feature lists nobody asked about
- The one-sentence hero test: how to know if yours passes
- What to do when you have zero social proof yet
"""),

    ("part_2", "2.6_messaging_consistency.md", "bundle_04_positioning_messaging", """
SUBSECTION: 2.6 Messaging Consistency Audit
COVER THESE POINTS:
- Your positioning needs to be consistent across every surface: landing page, cold emails, DMs, community posts, product onboarding
- Common drift pattern: landing page says one thing, cold email says another
- The consistency checklist: 6 surfaces to audit
- How to run this audit in 30 minutes
- What inconsistency actually costs you in conversion
"""),

    # PART 3 — PRICING
    ("part_3", "3.1_free_plans_dont_validate.md", "bundle_05_pricing", """
SUBSECTION: 3.1 Why Free Plans Don't Validate Anything
COVER THESE POINTS:
- The math: at 2-5% free-to-paid conversion you need thousands of free users to get 100 paying customers
- What free users tell you vs. what paying users tell you (completely different signals)
- The two narrow exceptions where a free tier makes sense at this stage
- Use founder data examples showing founders who used free and what happened
"""),

    ("part_3", "3.2_how_to_find_price.md", "bundle_05_pricing", """
SUBSECTION: 3.2 How to Find Your Price
COVER THESE POINTS:
- The Van Westendorp method simplified: 4 questions, 5 prospects, one afternoon
- The 4 questions to ask:
  1. At what price would this be so cheap you'd question the quality?
  2. At what price would this feel like a bargain?
  3. At what price does this start to feel expensive?
  4. At what price would this be too expensive to consider?
- The pricing conversation script: exact questions, exact sequence, how not to anchor them
- How to run this with 5 prospects in one week
"""),

    ("part_3", "3.3_price_anchoring.md", "bundle_05_pricing", """
SUBSECTION: 3.3 Price Anchoring Without a Brand
COVER THESE POINTS:
Write 3 anchoring strategies with a script for each:
1. Anchor against the manual cost (what it costs them to do this manually)
2. Anchor against time saved (their hourly rate x hours saved)
3. Anchor against the competitor's weakest plan
- How to anchor when nobody knows who you are yet
- Which anchor works best at which price point
"""),

    ("part_3", "3.4_grandfather_pricing.md", "bundle_05_pricing", """
SUBSECTION: 3.4 The Grandfather Pricing Play
COVER THESE POINTS:
- What grandfather pricing is and why it works psychologically
- The exact script for locking in early adopters at current price
- The email template to send to prospects currently in your pipeline
- When to use this: the right moment in the sales conversation
- When it backfires and what to avoid
- Urgency without manipulation: the line and how not to cross it
"""),

    ("part_3", "3.5_uncomfortable_math.md", "bundle_05_pricing", """
SUBSECTION: 3.5 The Uncomfortable Math
COVER THESE POINTS:
- Show the actual math for hitting $10K MRR at three price points:
  $9/month: customers needed, churn reality, time to get there
  $49/month: customers needed, churn reality, time to get there
  $99/month: customers needed, churn reality, time to get there
- Use realistic 10-20% monthly churn for early stage
- Why the math almost always argues for charging more
- Use founder data examples of founders who raised prices and what happened
"""),

    ("part_3", "3.6_pricing_evolution.md", "bundle_05_pricing", """
SUBSECTION: 3.6 Pricing Evolution
COVER THESE POINTS:
- Lifetime deals to subscription: when to make the switch, how to communicate it, exact transition email template
- Raising prices on existing customers: the script, the timing, how to handle objections
- What pricing changes tell you about product-market fit
- Use founder data examples showing pricing evolution stories
"""),

    # PART 4 — FIRST 10 CUSTOMERS
    ("part_4", "4.1_things_that_dont_scale.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.1 Why Things That Don't Scale Are the Strategy
COVER THESE POINTS:
- Every hour of manual outreach at this stage is market research, not just sales
- What you learn from 100 conversations that no automation tool can replace
- The mindset shift: selling is not a necessary evil, it is learning
- Use founder examples from data showing what manual work revealed
- Why founders who skip this phase consistently build the wrong product
"""),

    ("part_4", "4.2_existing_network.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.2 Your Existing Network
COVER THESE POINTS:
- Why founders skip this out of embarrassment and why that's a mistake
- One-on-one conversation vs. mass announcement: when each works and what the results look like
- Three message templates:
  1. Casual (friend or former colleague)
  2. Professional (former client or professional contact)
  3. Re-engagement (someone you haven't spoken to in a while)
- What to do when your network has nobody relevant in your target market
"""),

    ("part_4", "4.3_manual_demo_tactic.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.3 The Manual Demo Tactic
COVER THESE POINTS:
- Personalized demos before the prospect asks: why this works
- The Loom spoof: recording a demo using their actual company data or website
- The exact structure of a personalized Loom demo: what to show in 90 seconds
- When this works (high-consideration B2B sales) and when it's a waste of time
- Use founder examples from data
"""),

    ("part_4", "4.4_competitor_review_mining.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.4 Competitor Review Mining
COVER THESE POINTS:
- Why unhappy competitor customers are your hottest leads right now
- Where to find them: G2, Capterra, App Store, Chrome Web Store reviews
- What to look for: specific complaints that your product directly solves
- The full outreach sequence:
  Step 1: Find the review and identify the reviewer
  Step 2: Find their contact information
  Step 3: First message (reference their exact complaint)
  Step 4: Follow-up sequence
- Write the actual message templates for each step
- Use founder data examples if available
"""),

    ("part_4", "4.5_job_board_signals.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.5 Job Board Signals
COVER THESE POINTS:
- Companies actively hiring for a role = active pain + budget confirmed
- The exact search method on LinkedIn Jobs, Indeed, and niche job boards
- What job posting language reveals about their pain and budget
- The outreach message that references their specific job posting: template and explanation
- What to say when they ask how you found them
"""),

    ("part_4", "4.6_community_infiltration.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.6 Community Infiltration
COVER THESE POINTS:
- Human first, founder second: the rule and exactly why it exists
- The contribution timeline: how long to add value before mentioning your product
- The difference between adding value and being a ghost who only shows up to promote
- How to evaluate which communities are worth your time: 3 criteria
- The transition from contributor to seller without destroying your reputation
- Which community types work for which product types
"""),

    ("part_4", "4.7_pacs_framework.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.7 The PACS Cold Outreach Framework
COVER THESE POINTS:
Explain the framework:
P: Pain Lead (open with their specific pain, not your product)
A: Awareness Trigger (show you know something specific about their situation)
C: Curiosity Gap (hint at the outcome without over-explaining)
S: Soft Ask (ask for a conversation, not a sale)

Then write complete templates for:
- X/Twitter DM
- LinkedIn message
- Cold email (subject line + body)

Then write the 3-touch follow-up sequence with exact timing and tone for each touch.

End with reply rate benchmarks: what good looks like, what bad looks like, and what each tells you.
"""),

    ("part_4", "4.8_loom_video_tactic.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.8 The Loom Video Tactic
COVER THESE POINTS:
- When video outperforms text outreach and when it doesn't
- The exact 90-second script structure:
  0-10s: hook (their specific pain)
  10-40s: show the solution using their data
  40-70s: outcome and proof
  70-90s: one clear CTA
- The free tool stack to do this
- The sending workflow: where to host, how to track opens, what subject line to use
"""),

    ("part_4", "4.9_imessage_direct_outreach.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.9 The iMessage and Direct Outreach Play
COVER THESE POINTS:
- Why direct channels bypass the noise of professional inboxes
- How to find personal contact information through ethical methods
- When this is appropriate vs. when it crosses a line
- The message format for personal channels: shorter, more direct, different tone
- Who this works for and who it doesn't
"""),

    ("part_4", "4.10_introduction_fees.md", "bundle_06_first_10_customers", """
SUBSECTION: 4.10 Introduction Fees and the Connector Play
COVER THESE POINTS:
- Paying $500-$1,000 for a warm introduction: when this makes financial sense
- How to identify the right connectors in your specific space
- The exact ask: how to approach someone about becoming a paid connector
- The script for the initial outreach to a potential connector
- What makes a good connector vs. a bad one
"""),

    # PART 6 — CONVERSION INFRASTRUCTURE
    ("part_6", "6.1_demo_call_structure.md", "bundle_07_conversion_onboarding", """
SUBSECTION: 6.1 The Demo Call Structure
COVER THESE POINTS:
- Why 20-minute calls beat 45-minute discovery calls at this stage
- The call framework: exact sequence of questions and when to show the product
- Questions that extract real insight vs. polite answers (with examples of each)
- How to handle "can you add this feature before I pay": the exact response
- How to close without feeling like a salesperson
- The post-call follow-up sequence: what to send, when, and what it should say
"""),

    ("part_6", "6.2_objection_handling.md", "bundle_07_conversion_onboarding", """
SUBSECTION: 6.2 Objection Handling for Unproven Products
COVER THESE POINTS:
Write a response framework for each objection:
1. "You don't have case studies yet" - the honest answer that works
2. "Your product looks rough around the edges" - how to reframe early-stage
3. "I need to think about it" - what this actually means and what to do
4. "Can you give me a discount?" - when to say yes and when to say no

For each: the script, the psychology behind why it works, what not to say.
"""),

    ("part_6", "6.3_trial_to_paid.md", "bundle_07_conversion_onboarding", """
SUBSECTION: 6.3 The Trial-to-Paid Conversion System
COVER THESE POINTS:
- The activation window: why the first 48 hours after signup determine everything
- How to define your activation moment (the specific action that predicts conversion)
- Use founder data examples showing conversion rate improvements
- The onboarding email sequence: write the actual emails with timing
  Email 1 (immediate): welcome + one action
  Email 2 (day 2): the activation nudge
  Email 3 (day 5): social proof or use case
  Email 4 (day 10): last chance before trial ends
- When to intervene manually vs. let automation run
"""),

    ("part_6", "6.4_turning_customers_to_advocates.md", "bundle_07_conversion_onboarding", """
SUBSECTION: 6.4 Turning Early Customers Into Advocates
COVER THESE POINTS:
- Your first 10 customers referring your next 10: the mechanics of making this happen
- The referral ask: exact timing (after their first win, not after signup) and exact wording
- The handwritten card tactic and why it works when everything else is digital
- Building a case study from a 15-minute customer conversation: template and questions
- The testimonial request: when to ask, how to ask, what format gets the best response
"""),

    ("part_6", "6.5_nurture_sequence.md", "bundle_07_conversion_onboarding", """
SUBSECTION: 6.5 The Nurture Sequence
COVER THESE POINTS:
- Use founder data examples showing founders who used email sequences to convert
- The nurture email structure: education not promotion (what this means in practice)
- Webinars as systematic sales: the structure, the cadence, the conversion mechanism
- Lead scoring at early stage: a simple version that works without a CRM
- When nurture is premature (you need conversations not sequences) vs. when it's essential
"""),

    # PART 7 — WHEN IT'S NOT WORKING
    ("part_7", "7.1_three_failure_types.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.1 The Three Failure Types
COVER THESE POINTS:
Define and explain the 3 failure types:
1. Distribution failure: good product, wrong channel or wrong message
2. Positioning failure: good product, wrong framing
3. Product-market fit failure: the problem isn't painful enough or the solution isn't good enough

For each: what it looks like in practice, how founders misdiagnose it as one of the others.
Then write 3 diagnostic tests: one for each failure type that lets you identify which one you actually have.
Use founder data examples.
"""),

    ("part_7", "7.2_channel_autopsy.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.2 The Channel Autopsy
COVER THESE POINTS:
Write the full conversion chain: outreach sent -> replies -> demos booked -> trials started -> payment -> retention

For each break point in the chain, write:
- The symptom
- The likely cause (channel problem vs. execution problem vs. offer problem)
- The specific fix

High outreach, low replies: messaging problem
High replies, low demos: CTA or qualification problem
High demos, no payment: pricing or product problem
High payment, high churn: onboarding or core product problem

End with: how to know if it's the channel that's wrong vs. how you're running it
"""),

    ("part_7", "7.3_pivot_decision.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.3 The Pivot Decision Framework
COVER THESE POINTS:
- The kill criteria for your idea: 4 specific signals that it's time to stop
  Signal 1: 50+ conversations, under 5% willingness to pay
  Signal 2: Trials but nobody reaches the activation moment
  Signal 3: Activation but churn within 30 days
  Signal 4: Can't describe your buyer clearly after 2 months
- The difference between "not working yet" and "won't work": how to tell
- How much evidence you need before deciding to pivot: the data thresholds
"""),

    ("part_7", "7.4_four_types_of_pivot.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.4 The Four Types of Pivot
COVER THESE POINTS:
For each pivot type, explain what it is, when it's the right call, and use a real founder story from data:
1. Audience pivot: same problem, different buyer
2. Problem pivot: same audience, different pain  
3. Solution pivot: same problem, different product
4. Full restart: new idea entirely, how to do it without losing what you learned

End with: what to take with you from a failed attempt (ICP knowledge, channel knowledge, distribution skills)
"""),

    ("part_7", "7.5_honest_conversation.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.5 The Honest Conversation With Yourself
COVER THESE POINTS:
Write 5 hard questions with an honest answer framework for each:
1. Am I avoiding sales calls because of rejection fear?
2. Am I adding features to delay shipping?
3. Am I blaming the channel when the problem is the product?
4. Am I holding on because of sunk cost or because of real evidence?
5. Would I start this today knowing what I know now?

For each: the question, what the honest answer looks like, and what to do depending on your answer.
"""),

    ("part_7", "7.6_emergency_protocols.md", "bundle_08_failures_pivots", """
SUBSECTION: 7.6 Emergency Protocols
COVER THESE POINTS:
Write a specific protocol for each emergency:

1. "I launched and got zero signups" - 72-hour triage: exact steps, in order
2. "I'm getting signups but nobody's paying" - diagnosis and 1-week fix sequence
3. "I had 20 customers and now I have 8" - the churn emergency playbook
4. "Stuck at 30 customers for 3 months" - plateau-breaking plays
5. "I think I need to kill this product" - the shutdown checklist

For each: the immediate action, the diagnosis, the fix sequence. Be specific and sequential.
"""),

    # PART 8 — FROM 10 TO 100
    ("part_8", "8.1_milestone_map.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.1 The Milestone Map
COVER THESE POINTS:
Write a clear breakdown of each stage with what fundamentally changes:

0 to 10: Do things that don't scale. Manual everything. Learning mode.
10 to 25: Pattern recognition. Which customer type stays? Which channel is working?
25 to 50: Build the repeatable process around what's working.
50 to 100: Build the early engine. Start to systematize.

For each stage: the main priority, the right channels, the key metrics, and the biggest danger.
Use founder data examples showing what changed at each transition.
"""),

    ("part_8", "8.2_winner_channel.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.2 Picking Your One Winner Channel
COVER THESE POINTS:
- How to identify your best channel from your first 10 customer stories: the exact analysis
- The 70/20/10 rule: 70% of effort on winner, 20% on second channel, 10% experimenting
- The signal that tells you a channel is working vs. the signal that tells you to stop
- When to double down vs. when to diversify: the data threshold
- Use founder data examples of founders who found their winner channel
"""),

    ("part_8", "8.3_icp_sharpening.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.3 ICP Sharpening Over Time
COVER THESE POINTS:
- Your ICP will be wrong when you start. That's expected. Here's how to fix it.
- How to re-run ICP analysis at 10, 25, and 50 customers: the process
- Using churn data to sharpen who your product is actually for
- The "best customers" interview: 5 questions to ask your top 3 customers right now
- The narrowing that feels scary but actually accelerates growth
"""),

    ("part_8", "8.4_manual_to_system.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.4 The Manual-to-System Shift
COVER THESE POINTS:
- What to systematize first and what to keep manual longer than feels comfortable
- Automation that helps vs. automation that hides problems you need to see
- Tool stack progression: spreadsheet first, then lightweight CRM, then real systems
- The signal that tells you it's time to move from manual to system for a specific process
- Use founder data examples showing this transition
"""),

    ("part_8", "8.5_pricing_evolution_scale.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.5 Pricing Evolution at Scale
COVER THESE POINTS:
- When to raise prices: the timing signals and what to watch for
- How to raise prices on existing customers: the communication sequence
  Script for grandfather pricing (they keep current price)
  Script for migration pricing (they move to new price with transition period)
  Script for sunset pricing (old plan goes away)
- Adding tiers: when it makes sense and when it just creates confusion
- Annual plans: when to introduce them and what conversion to expect
"""),

    ("part_8", "8.6_repeatable_sales_system.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 8.6 Building the Repeatable Sales System
COVER THESE POINTS:
- When to add a CRM: the specific trigger (not time-based, behavior-based)
- Which CRM at this stage: simple recommendation with reasoning
- When to hire your first SDR or sales support: the metric that signals readiness
- The founder-led sales to systematic sales transition: what to document before handing off
- The metrics that tell you you're ready to stop being the only person selling
"""),

    # PART 9 — THE OPERATING SYSTEM
    ("part_9", "9.1_first_7_days.md", "bundle_06_first_10_customers", """
SUBSECTION: 9.1 Your First 7 Days
COVER THESE POINTS:
Write a day-by-day breakdown. Be specific. No vague intentions.

Monday: [specific actions, specific outputs]
Tuesday: [specific actions, specific outputs]
Wednesday: [specific actions, specific outputs]
Thursday: [specific actions, specific outputs]
Friday: [specific actions, specific outputs]
Saturday: [specific actions, specific outputs]
Sunday: [specific actions, specific outputs]

End with the end-of-week checkpoint: 3 specific things you should know by Day 7 and what to do if you don't know them yet.
"""),

    ("part_9", "9.2_30_day_sprint.md", "bundle_06_first_10_customers", """
SUBSECTION: 9.2 The 30-Day Sprint
COVER THESE POINTS:
Write a week-by-week breakdown:

Week 1: [specific milestone, what done looks like]
Week 2: [specific milestone, what done looks like]
Week 3: [specific milestone, what done looks like]
Week 4: [specific milestone, what done looks like]

Day 30 decision point: write the 3 possible scenarios and what to do in each:
1. You have paying customers and traction: do this
2. You have signals but no payment yet: do this
3. You have nothing after 30 days: do this

End with: what "good" looks like at Day 30 with actual numbers.
"""),

    ("part_9", "9.3_weekly_rhythm.md", "bundle_06_first_10_customers", """
SUBSECTION: 9.3 The Weekly Rhythm
COVER THESE POINTS:
- The non-negotiable weekly activities at each stage: 0 customers, 10 customers, 25 customers, 50 customers
- What Monday looks like at 0 customers (detailed) vs. Monday at 50 customers (detailed)
- Time allocation framework by stage:
  0-10 customers: X% build, Y% sell, Z% learn
  10-25 customers: X% build, Y% sell, Z% learn
  25-50 customers: X% build, Y% sell, Z% learn
  50-100 customers: X% build, Y% sell, Z% learn
"""),

    ("part_9", "9.4_metrics_that_matter.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 9.4 The Metrics That Matter
COVER THESE POINTS:
- The only funnel that matters at 0-100 stage:
  Outreach sent -> Reply rate -> Demo booked -> Trial started -> Paid -> Retained

For each step write:
- The metric to track
- What good looks like (realistic benchmark, not aspirational)
- What bad looks like and what it means

- How to track this in a spreadsheet before you need a dashboard: exact column structure
- Leading indicators (predict future) vs. lagging indicators (confirm past): which is which in this funnel
"""),

    ("part_9", "9.5_weekly_review_template.md", "bundle_09_scaling_10_to_100", """
SUBSECTION: 9.5 The Weekly Review Template
COVER THESE POINTS:
Write an actual usable weekly review template with these sections:

1. What I shipped this week (not what I worked on, what shipped)
2. The numbers (funnel snapshot with actual fields to fill in)
3. Customer learnings (what I heard from real customers this week, not assumptions)
4. One specific change for next week (not a list, one thing)
5. Bottleneck diagnosis: what is the single thing slowing me down right now?

For each section: explain briefly why this question matters and what a good answer looks like.
End with: how to use this review to make one decision per week, not ten.
"""),

]

# ============================================================
# WRITING FUNCTIONS
# ============================================================

def load_bundle(bundle_name):
    """Load a specific bundle file."""
    filepath = os.path.join(BUNDLES_FOLDER, f"{bundle_name}.json")
    if not os.path.exists(filepath):
        print(f"  ⚠️  Bundle not found: {filepath}")
        return []
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("data", [])

def select_relevant_stories(bundle_data, max_stories=12):
    """Select the most relevant and data-rich stories from a bundle."""
    scored = []
    for entry in bundle_data:
        score = 0
        # Prefer entries with specific numbers
        numbers = entry.get("numbers", {}) or {}
        if numbers.get("time_to_first_customer"): score += 2
        if numbers.get("other_metrics"): score += len(numbers.get("other_metrics", []))

        # Prefer entries with quotes
        quotes = (entry.get("verbatim_quotes", []) or
                 entry.get("customer_language_quotes", []) or
                 entry.get("positioning_quotes", []) or
                 entry.get("pricing_quotes", []) or
                 entry.get("failure_quotes", []) or [])
        score += len(quotes)

        # Prefer entries with tactics
        tactics = (entry.get("distribution_tactics", []) or
                  entry.get("early_acquisition_tactics", []) or
                  entry.get("validation_tactics", []) or
                  entry.get("scaling_tactics", []) or
                  entry.get("conversion_tactics", []) or [])
        score += len(tactics) * 2

        # Prefer entries with failure data
        failures = entry.get("failure_data", []) or []
        score += len(failures) * 2

        scored.append((score, entry))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [entry for _, entry in scored[:max_stories]]

def format_stories_for_prompt(stories):
    """Format selected stories into clean context for the writing prompt."""
    formatted = []
    for s in stories:
        name = s.get("founder_name", "Unknown founder")
        product = s.get("product_name", "Unknown product")
        revenue = s.get("revenue_stage", "")

        story_text = f"FOUNDER: {name} | PRODUCT: {product}"
        if revenue:
            story_text += f" | REVENUE: {revenue}"
        story_text += "\n"

        # Add tactics
        for tactic_key in ["distribution_tactics", "early_acquisition_tactics",
                           "validation_tactics", "scaling_tactics", "conversion_tactics"]:
            tactics = s.get(tactic_key, []) or []
            for t in tactics[:2]:  # max 2 tactics per founder
                if t:
                    story_text += f"TACTIC ({t.get('channel', 'unknown')}): {t.get('what_they_did', '')}\n"
                    if t.get("result"):
                        story_text += f"RESULT: {t.get('result')}\n"

        # Add failures
        for f in (s.get("failure_data", []) or [])[:1]:
            if f:
                story_text += f"FAILURE: {f.get('what_failed', '')} | WHY: {f.get('why_it_failed', '')}\n"

        # Add mindset
        mindset = s.get("mindset_and_emotional", {}) or s.get("doubt_moments", {}) or {}
        if mindset.get("moment_of_doubt"):
            story_text += f"DOUBT MOMENT: {mindset.get('moment_of_doubt')}\n"
        if mindset.get("counterintuitive_insight"):
            story_text += f"KEY INSIGHT: {mindset.get('counterintuitive_insight')}\n"

        # Add quotes
        for q_key in ["verbatim_quotes", "customer_language_quotes",
                      "positioning_quotes", "pricing_quotes", "failure_quotes"]:
            quotes = s.get(q_key, []) or []
            for q in quotes[:2]:
                if q and q.get("quote"):
                    story_text += f"QUOTE: \"{q.get('quote')}\" (context: {q.get('context', '')})\n"

        # Add customer insight
        ci = s.get("customer_insight", {}) or {}
        if ci.get("exact_pain_being_solved"):
            story_text += f"CUSTOMER PAIN: {ci.get('exact_pain_being_solved')}\n"
        if ci.get("who_was_first_customer"):
            story_text += f"FIRST CUSTOMER: {ci.get('who_was_first_customer')}\n"

        # Add pricing
        pricing = s.get("pricing", {}) or {}
        if any(v for v in pricing.values() if v):
            story_text += f"PRICING: launch={pricing.get('launch_price')} | current={pricing.get('current_price')} | mistakes={pricing.get('pricing_mistakes')}\n"

        # Add numbers
        numbers = s.get("numbers", {}) or {}
        metrics = numbers.get("other_metrics", []) or []
        if metrics:
            story_text += f"KEY NUMBERS: {' | '.join(str(m) for m in metrics[:5])}\n"

        formatted.append(story_text)

    return "\n---\n".join(formatted)

def write_subsection(client, part_folder, filename, bundle_name, outline):
    """Write a single subsection using Sonnet."""

    # Load and select stories
    bundle_data = load_bundle(bundle_name)
    stories = select_relevant_stories(bundle_data, max_stories=12)
    stories_text = format_stories_for_prompt(stories)

    user_prompt = f"""Write this subsection for the HowToGrowSaaS.com playbook.

{outline}

FOUNDER STORIES TO DRAW FROM (use the most relevant ones, don't use all of them):
{stories_text}

INSTRUCTIONS:
- Write 400-600 words
- Use real founder names and specific numbers from the stories above
- Do not use em dashes anywhere
- Do not use bullet points for prose content
- Start directly with the insight, not with "In this section we will cover..."
- Every major claim needs evidence from the founder stories
- End with something actionable the reader can do today or this week"""

    message = client.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        system=SYSTEM_PROMPT,
        messages=[
            {"role": "user", "content": user_prompt}
        ]
    )

    content = message.content[0].text.strip()
    cost = (message.usage.input_tokens / 1_000_000 * 3.00) + \
           (message.usage.output_tokens / 1_000_000 * 15.00)

    return content, cost, message.usage.input_tokens, message.usage.output_tokens

def save_subsection(part_folder, filename, content):
    """Save subsection to file."""
    folder = os.path.join(OUTPUT_FOLDER, part_folder)
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    return filepath

# ============================================================
# MAIN
# ============================================================

def main():
    api_key = os.environ.get("CLAUDE_API_KEY")
    if not api_key:
        print("❌ CLAUDE_API_KEY not found")
        return

    client = anthropic.Anthropic(api_key=api_key)

    total_subsections = len(SUBSECTIONS)
    print(f"\n{'='*60}")
    print(f"  PLAYBOOK WRITING PIPELINE")
    print(f"{'='*60}")
    print(f"  Total subsections : {total_subsections}")
    print(f"  Model             : {MODEL}")
    print(f"  Est. total cost   : ~${total_subsections * 0.025:.2f}")
    print(f"  Output folder     : {OUTPUT_FOLDER}/")
    print(f"{'='*60}\n")

    success = 0
    skipped = 0
    errors = 0
    total_cost = 0.0

    for i, (part_folder, filename, bundle_name, outline) in enumerate(SUBSECTIONS, 1):
        output_path = os.path.join(OUTPUT_FOLDER, part_folder, filename)

        # Skip already written files
        if os.path.exists(output_path):
            print(f"[{i:03d}/{total_subsections}] ⏭️  Skipping (exists): {filename}")
            skipped += 1
            continue

        print(f"[{i:03d}/{total_subsections}] ✍️  Writing: {filename}")

        try:
            content, cost, in_tok, out_tok = write_subsection(
                client, part_folder, filename, bundle_name, outline
            )

            filepath = save_subsection(part_folder, filename, content)
            total_cost += cost
            success += 1

            print(f"           ✅ Done — {in_tok} in / {out_tok} out — ${cost:.4f}")
            time.sleep(SLEEP_BETWEEN_CALLS)

        except anthropic.APIError as e:
            print(f"           ❌ API error: {e}")
            errors += 1
            time.sleep(5)

        except Exception as e:
            print(f"           ❌ Error: {e}")
            errors += 1

    print(f"\n{'='*60}")
    print(f"  WRITING COMPLETE")
    print(f"{'='*60}")
    print(f"  ✅ Written    : {success}")
    print(f"  ⏭️  Skipped   : {skipped}")
    print(f"  ❌ Errors     : {errors}")
    print(f"  💰 Total cost : ${total_cost:.4f}")
    print(f"  📁 Output     : {OUTPUT_FOLDER}/")
    print(f"{'='*60}\n")

if __name__ == "__main__":
    main()