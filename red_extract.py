#!/usr/bin/env python3
"""
Reddit Mention Extractor for Founder Transcripts
=================================================
Scans through one or multiple transcript files (.txt, .pdf, .docx, .md)
and extracts every passage where "reddit" is mentioned.

Usage:
    # Single file
    python reddit_extractor.py transcript.txt

    # Entire folder of transcripts
    python reddit_extractor.py /path/to/transcripts/

    # With custom context window (default: 3 sentences around the mention)
    python reddit_extractor.py /path/to/transcripts/ --context 5

    # Save output to a specific file
    python reddit_extractor.py /path/to/transcripts/ --output reddit_playbook.md
"""

import os
import re
import sys
import argparse
from pathlib import Path
from collections import defaultdict


# ── optional dependency helpers ─────────────────────────────────────────────

def _read_txt(path: Path) -> str:
    for enc in ("utf-8", "latin-1", "cp1252"):
        try:
            return path.read_text(encoding=enc)
        except UnicodeDecodeError:
            continue
    return path.read_text(errors="replace")


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except ImportError:
        print(f"  [WARN] pypdf not installed – skipping {path.name}. "
              "Run: pip install pypdf")
        return ""


def _read_docx(path: Path) -> str:
    try:
        import docx
        doc = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs)
    except ImportError:
        print(f"  [WARN] python-docx not installed – skipping {path.name}. "
              "Run: pip install python-docx")
        return ""


def read_file(path: Path) -> str:
    """Read a transcript file regardless of format."""
    ext = path.suffix.lower()
    if ext in (".txt", ".md", ".csv", ".log", ""):
        return _read_txt(path)
    elif ext == ".pdf":
        return _read_pdf(path)
    elif ext == ".docx":
        return _read_docx(path)
    else:
        # Try as plain text anyway
        try:
            return _read_txt(path)
        except Exception:
            print(f"  [SKIP] Unsupported format: {path.name}")
            return ""


# ── core extraction logic ────────────────────────────────────────────────────

REDDIT_PATTERN = re.compile(r'\breddit\b', re.IGNORECASE)


def split_sentences(text: str) -> list[str]:
    """
    Simple sentence splitter that preserves line-break structure
    commonly found in interview transcripts.
    """
    # Preserve speaker labels (e.g. "Interviewer:", "Guest:") as sentence boundaries
    text = re.sub(r'\n{2,}', '\n\n', text)          # normalise blank lines
    # Split on . ! ? followed by whitespace or end-of-string
    sentences = re.split(r'(?<=[.!?])\s+', text)
    # Also split on double newlines (paragraph breaks in transcripts)
    result = []
    for s in sentences:
        parts = s.split('\n\n')
        result.extend(p.strip() for p in parts if p.strip())
    return result


def extract_reddit_passages(text: str, context_window: int = 3) -> list[dict]:
    """
    Find every sentence containing 'reddit' and return it with
    `context_window` sentences of surrounding context.
    """
    sentences = split_sentences(text)
    passages = []
    seen_indices = set()

    for i, sentence in enumerate(sentences):
        if REDDIT_PATTERN.search(sentence):
            # Gather context window
            start = max(0, i - context_window)
            end = min(len(sentences), i + context_window + 1)

            # Avoid re-adding overlapping passages
            if any(idx in seen_indices for idx in range(start, end)):
                # Extend the last passage instead
                if passages:
                    last = passages[-1]
                    new_end = min(len(sentences), i + context_window + 1)
                    last['sentences'] = sentences[last['start']:new_end]
                    last['end'] = new_end
                    seen_indices.update(range(last['start'], new_end))
                continue

            seen_indices.update(range(start, end))
            passages.append({
                'start': start,
                'end': end,
                'hit_index': i,
                'hit_sentence': sentence,
                'sentences': sentences[start:end],
                'count': len(REDDIT_PATTERN.findall(sentence)),
            })

    return passages


def count_mentions(text: str) -> int:
    return len(REDDIT_PATTERN.findall(text))


# ── report generation ────────────────────────────────────────────────────────

def generate_markdown_report(results: dict, context_window: int) -> str:
    lines = []
    lines.append("# Reddit Mentions — Founder Transcript Playbook\n")

    total_files = len(results)
    total_mentions = sum(r['total_mentions'] for r in results.values())
    total_passages = sum(len(r['passages']) for r in results.values())

    lines.append("## Summary\n")
    lines.append(f"- **Transcripts scanned:** {total_files}")
    lines.append(f"- **Total "reddit" mentions:** {total_mentions}")
    lines.append(f"- **Distinct passages extracted:** {total_passages}")
    lines.append(f"- **Context window:** ±{context_window} sentences\n")

    # Sorted by mention count (most talkative about Reddit first)
    sorted_files = sorted(results.items(),
                          key=lambda x: x[1]['total_mentions'],
                          reverse=True)

    lines.append("## Transcripts by Reddit Mention Count\n")
    for fname, data in sorted_files:
        marker = "🔥" if data['total_mentions'] >= 10 else ("📌" if data['total_mentions'] >= 3 else "•")
        lines.append(f"{marker} **{fname}** — {data['total_mentions']} mention(s), "
                     f"{len(data['passages'])} passage(s)")

    lines.append("\n---\n")
    lines.append("## Extracted Passages\n")

    for fname, data in sorted_files:
        if not data['passages']:
            continue
        lines.append(f"### 📄 {fname}  _{data['total_mentions']} mention(s)_\n")

        for idx, passage in enumerate(data['passages'], 1):
            lines.append(f"#### Passage {idx}\n")
            block = "\n".join(passage['sentences'])
            # Highlight the word reddit in the markdown output
            block = REDDIT_PATTERN.sub(lambda m: f"**{m.group()}**", block)
            lines.append(f"> {block.replace(chr(10), chr(10) + '> ')}\n")

        lines.append("---\n")

    return "\n".join(lines)


def generate_text_report(results: dict, context_window: int) -> str:
    lines = []
    lines.append("=" * 70)
    lines.append("REDDIT MENTIONS — FOUNDER TRANSCRIPT PLAYBOOK")
    lines.append("=" * 70)

    total_mentions = sum(r['total_mentions'] for r in results.values())
    lines.append(f"\nTranscripts scanned : {len(results)}")
    lines.append(f"Total mentions      : {total_mentions}")
    lines.append(f"Context window      : ±{context_window} sentences\n")

    sorted_files = sorted(results.items(),
                          key=lambda x: x[1]['total_mentions'],
                          reverse=True)

    for fname, data in sorted_files:
        if not data['passages']:
            continue
        lines.append("=" * 70)
        lines.append(f"FILE: {fname}  [{data['total_mentions']} mention(s)]")
        lines.append("=" * 70)

        for idx, passage in enumerate(data['passages'], 1):
            lines.append(f"\n--- Passage {idx} ---")
            lines.append("\n".join(passage['sentences']))

        lines.append("")

    return "\n".join(lines)


# ── main ─────────────────────────────────────────────────────────────────────

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".log", ".csv"}


def collect_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path]
    elif input_path.is_dir():
        files = []
        for ext in SUPPORTED_EXTENSIONS:
            files.extend(input_path.rglob(f"*{ext}"))
        return sorted(files)
    else:
        print(f"[ERROR] Path not found: {input_path}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Extract Reddit mentions from founder transcripts.")
    parser.add_argument("input",
                        help="Path to a single transcript file OR a folder of transcripts")
    parser.add_argument("--context", type=int, default=3,
                        help="Number of sentences of context around each mention (default: 3)")
    parser.add_argument("--output", default="reddit_playbook.md",
                        help="Output file path (default: reddit_playbook.md). "
                             "Use .txt extension for plain text output.")
    parser.add_argument("--min-mentions", type=int, default=1,
                        help="Only include files with at least N mentions (default: 1)")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = Path(args.output)
    files = collect_files(input_path)

    if not files:
        print("[ERROR] No supported transcript files found.")
        sys.exit(1)

    print(f"\n🔍 Scanning {len(files)} file(s) for Reddit mentions...\n")

    results = {}

    for file_path in files:
        print(f"  Processing: {file_path.name}", end="")
        text = read_file(file_path)

        if not text.strip():
            print(" → (empty, skipped)")
            continue

        total = count_mentions(text)
        print(f" → {total} mention(s)")

        if total < args.min_mentions:
            continue

        passages = extract_reddit_passages(text, context_window=args.context)
        results[file_path.name] = {
            'total_mentions': total,
            'passages': passages,
            'path': str(file_path),
        }

    if not results:
        print("\n⚠️  No Reddit mentions found in any transcript.")
        sys.exit(0)

    # Generate report
    use_markdown = output_path.suffix.lower() != ".txt"
    if use_markdown:
        report = generate_markdown_report(results, args.context)
    else:
        report = generate_text_report(results, args.context)

    output_path.write_text(report, encoding="utf-8")

    total_mentions = sum(r['total_mentions'] for r in results.values())
    print(f"\n✅ Done!")
    print(f"   Files with Reddit mentions : {len(results)}")
    print(f"   Total mentions found       : {total_mentions}")
    print(f"   Report saved to            : {output_path.resolve()}\n")


if __name__ == "__main__":
    main()