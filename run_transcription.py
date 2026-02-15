import os
import sys

# Add current directory to path so imports work
sys.path.append(os.getcwd())

from src.transcriber import process_audio_files

def main():
    results_path = "audio_files/extraction_results.json"
    
    # You can change model to "tiny", "base", "small", etc.
    # Since you have base and small in cache, "base" is a good starting point.
    model = os.getenv("WHISPER_MODEL", "base")
    
    if not os.path.exists(results_path):
        print(f"Error: {results_path} not found. Please run audio extraction first.")
        return

    process_audio_files(results_path, model_name=model)

if __name__ == "__main__":
    main()
