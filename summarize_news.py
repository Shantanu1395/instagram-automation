import os
import ollama
import json
from datetime import datetime

def summarize_transcripts(transcriptions_base_dir="transcriptions", output_file="dev_news_summary.md"):
    # Determine which run to summarize:
    run_id = os.getenv("RUN_ID")
    if not run_id:
        # If no RUN_ID, find the latest subdirectory in transcriptions/
        if not os.path.exists(transcriptions_base_dir):
            print(f"Error: {transcriptions_base_dir} directory not found.")
            return
        
        subdirs = [os.path.join(transcriptions_base_dir, d) for d in os.listdir(transcriptions_base_dir) 
                   if os.path.isdir(os.path.join(transcriptions_base_dir, d)) and d != "archive"]
        if not subdirs:
            print("No run directories found in transcriptions/.")
            return
        
        # Sort by creation time to find latest
        run_dir = max(subdirs, key=os.path.getmtime)
        print(f"No RUN_ID provided. Summarizing latest run: {run_dir}")
    else:
        run_dir = os.path.join(transcriptions_base_dir, run_id)

    if not os.path.exists(run_dir):
        print(f"Error: run directory {run_dir} not found.")
        return

    # 1. Collect all transcriptions from the specific run folder
    files = [f for f in os.listdir(run_dir) if f.endswith(".txt")]
    if not files:
        print(f"No transcription files found in {run_dir} to summarize.")
        return

    print(f"Aggregating {len(files)} transcriptions from {run_dir}...")
    
    # Sort files to keep some consistency
    files.sort()
    
    aggregated_text = ""
    for filename in files:
        file_path = os.path.join(run_dir, filename)
        source_name = filename.replace(".txt", "")
        with open(file_path, "r") as f:
            content = f.read().strip()
            if content:
                aggregated_text += f"\n--- Source: {source_name} ---\n{content}\n"

    if not aggregated_text:
        print("All transcription files are empty.")
        return

    # 2. Prepare the prompt
    prompt_file = "config/summary_prompt.txt"
    if not os.path.exists(prompt_file):
        print(f"Error: {prompt_file} not found.")
        return

    with open(prompt_file, "r") as f:
        prompt_template = f.read()
    
    prompt = prompt_template.replace("{aggregated_text}", aggregated_text)
    prompt = prompt.replace("{date}", datetime.now().strftime('%Y-%m-%d'))

    print("Sending to Ollama (deepseek-r1:8b)...")
    try:
        response = ollama.chat(model='deepseek-r1:8b', messages=[
            {
                'role': 'user',
                'content': prompt,
            },
        ])
        
        summary = response['message']['content']
        
        # Save to file
        with open(output_file, "w") as f:
            f.write(summary)
            
        print(f"✨ Summary generated and saved to {output_file}")
        return summary

    except Exception as e:
        print(f"❌ Error communicating with Ollama: {e}")
        return None

if __name__ == "__main__":
    summarize_transcripts()
