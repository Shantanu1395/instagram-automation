import os
import sys

# Add current directory to path so imports work
sys.path.append(os.getcwd())

from src.transcriber import process_audio_files

def main():
    # Determine the extraction results to use
    run_id = os.getenv("RUN_ID")
    if not run_id:
        base_dir = "audio_files"
        if not os.path.exists(base_dir):
            print(f"Error: {base_dir} not found.")
            return
        
        subdirs = [os.path.join(base_dir, d) for d in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, d))]
        if not subdirs:
            print("No run directories found in audio_files/.")
            return
        
        run_dir = max(subdirs, key=os.path.getmtime)
        results_path = os.path.join(run_dir, "extraction_results.json")
        print(f"No RUN_ID provided. Using latest extraction results: {results_path}")
    else:
        results_path = os.path.join("audio_files", run_id, "extraction_results.json")
    
    # You can change model to "tiny", "base", "small", etc.
    model = os.getenv("WHISPER_MODEL", "base")
    
    if not os.path.exists(results_path):
        print(f"Error: {results_path} not found. Please run audio extraction first.")
        return

    process_audio_files(results_path, model_name=model)

if __name__ == "__main__":
    main()
