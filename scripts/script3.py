import shutil
import os

# ─────────────────────────────────────────
# CONFIG — update these two paths
# ─────────────────────────────────────────

SOURCE_FOLDER      = os.path.expanduser("~/Desktop/projects/python /transcripts3")
DESTINATION_FOLDER = os.path.expanduser("~/Desktop/projects/python /transcripts4")

# ─────────────────────────────────────────
# SCRIPT — moves everything that does NOT start with "Episode"
# ─────────────────────────────────────────

def move_files():
    os.makedirs(DESTINATION_FOLDER, exist_ok=True)

    moved  = 0
    stayed = 0
    skipped = 0

    all_files = [f for f in os.listdir(SOURCE_FOLDER) if os.path.isfile(os.path.join(SOURCE_FOLDER, f))]
    all_files.sort()

    for filename in all_files:
        if filename.startswith("Episode"):
            print(f"  [STAY]   {filename}")
            stayed += 1
            continue

        source      = os.path.join(SOURCE_FOLDER, filename)
        destination = os.path.join(DESTINATION_FOLDER, filename)

        if os.path.exists(destination):
            print(f"  [SKIP]   Already exists at destination: {filename}")
            skipped += 1
            continue

        shutil.move(source, destination)
        print(f"  [MOVED]  {filename}")
        moved += 1

    print(f"\n─────────────────────────────────────")
    print(f"  Moved to transcript4 : {moved}")
    print(f"  Stayed in transcript3: {stayed}")
    print(f"  Skipped (duplicates) : {skipped}")
    print(f"  Total files found    : {len(all_files)}")
    print(f"─────────────────────────────────────")

if __name__ == "__main__":
    move_files()