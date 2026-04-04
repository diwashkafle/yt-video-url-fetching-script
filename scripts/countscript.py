import os

folders = ["transcripts", "transcripts2", "transcripts3", "transcripts4"]

total_files = 0
for folder in folders:
    if os.path.exists(folder):
        files = [f for f in os.listdir(folder) if f.endswith('.txt') or f.endswith('.md')]
        print(f"📁 {folder}: {len(files)} files")
        for f in files[:3]:  # Show first 3 file names as sample
            print(f"   — {f}")
        print()
        total_files += len(files)

print(f"📊 Total founder transcripts: {total_files}")