import os
import ollama
import json
from datetime import datetime

def summarize_transcripts(transcriptions_dir="transcriptions", output_file="dev_news_summary.md"):
    if not os.path.exists(transcriptions_dir):
        print(f"Error: {transcriptions_dir} directory not found.")
        return

    # 1. Collect all transcriptions
    files = [f for f in os.listdir(transcriptions_dir) if f.endswith(".txt")]
    if not files:
        print("No transcription files found to summarize.")
        return

    print(f"Aggregating {len(files)} transcriptions...")
    
    # Sort files to keep some consistency
    files.sort()
    
    aggregated_text = ""
    for filename in files:
        file_path = os.path.join(transcriptions_dir, filename)
        source_name = filename.replace(".txt", "")
        with open(file_path, "r") as f:
            content = f.read().strip()
            if content:
                aggregated_text += f"\n--- Source: {source_name} ---\n{content}\n"

    if not aggregated_text:
        print("All transcription files are empty.")
        return

    # 2. Prepare the prompt
    prompt = f"""
    You are a high-level Technical Intelligence Assistant. 
    Below are several transcriptions from tech-focused Instagram Reels/News.
    
    TASK:
    - Summarize this technical news into a CRISP, HIGH-UTILITY report for Developers.
    - Focus ONLY on new tools, libraries, GitHub repos, models (AI), or architectural concepts.
    - NO FLUFF, NO HYPE, NO INTRO/OUTRO.
    - Use clear bullet points.
    - If a specific link/keyword (like 'Comment AI for link') is mentioned, translate that to the core tool/topic name.
    
    TRANSCRIPTIONS:
    {aggregated_text}
    
    FORMAT:
    # 🚀 Dev Intelligence Report - {datetime.now().strftime('%Y-%m-%d')}
    
    ## [Topic/Tool Name]
    - **What it is**: 1 sentence summary.
    - **Why it matters**: Dev utility.
    - **Source**: Channel Name.
    
    ...and so on.
    """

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
