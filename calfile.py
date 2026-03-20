import os

def count_and_combine(folders, output_dir, chunk_size=50):
    os.makedirs(output_dir, exist_ok=True)
    
    # Collect all files from all folders
    all_files = []
    for folder in folders:
        if os.path.exists(folder):
            files = [f for f in os.listdir(folder) if f.endswith('.txt') or f.endswith('.md')]
            for file in files:
                all_files.append(os.path.join(folder, file))
            print(f"📁 {folder}: {len(files)} files")
    
    print(f"\n📊 Total files: {len(all_files)}")
    
    # Combine into chunks
    for i in range(0, len(all_files), chunk_size):
        chunk = all_files[i:i+chunk_size]
        chunk_num = (i // chunk_size) + 1
        
        combined = ""
        for filepath in chunk:
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    content = f.read()
                filename = os.path.basename(filepath)
                combined += f"\n\n{'='*50}\n{filename}\n{'='*50}\n\n{content}"
            except Exception as e:
                print(f"❌ {filepath} — {e}")
        
        output_path = f"{output_dir}/corpus_chunk_{chunk_num}.md"
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(combined)
            
        print(f"✅ Chunk {chunk_num} created — {len(chunk)} files")

# Run it
folders = ["transcripts", "transcripts2", "transcripts3", "transcripts4"]
count_and_combine(folders, "combined_corpus", chunk_size=50)