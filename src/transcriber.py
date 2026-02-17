import os
import whisper
import json
import time

class Transcriber:
    def __init__(self, model_name="base", output_base_dir="transcriptions"):
        self.model_name = model_name
        
        # Determine specific run folder
        run_id = os.getenv("RUN_ID", time.strftime("%Y%m%d_%H%M%S"))
        self.output_dir = os.path.join(output_base_dir, run_id)
        
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
        print(f"Loading Whisper model '{model_name}'...")
        self.model = whisper.load_model(model_name)

    def transcribe_file(self, audio_path):
        """Transcribes a single audio file and saves the result."""
        filename = os.path.basename(audio_path)
        name_without_ext = os.path.splitext(filename)[0]
        output_path = os.path.join(self.output_dir, f"{name_without_ext}.txt")

        if os.path.exists(output_path):
            print(f"    ✅ Transcription already exists: {output_path}")
            with open(output_path, 'r') as f:
                return f.read()

        print(f"  🎙️ Transcribing {filename}...")
        try:
            start_time = time.time()
            result = self.model.transcribe(audio_path)
            text = result['text'].strip()
            
            with open(output_path, "w") as f:
                f.write(text)
            
            elapsed = time.time() - start_time
            print(f"    ✅ Done in {elapsed:.1f}s. Saved to {output_path}")
            return text
        except Exception as e:
            print(f"    ❌ Error transcribing {filename}: {e}")
            return None

def process_audio_files(extraction_results_path, model_name="base"):
    """Transcribes all files listed in the extraction results JSON."""
    if not os.path.exists(extraction_results_path):
        print(f"Error: {extraction_results_path} not found.")
        return

    with open(extraction_results_path, "r") as f:
        results = json.load(f)

    if not results:
        print("No audio files to transcribe.")
        return

    transcriber = Transcriber(model_name=model_name)
    
    print(f"\nProcessing {len(results)} audio files for transcription...")
    
    transcription_data = []
    for i, (reel_url, audio_path) in enumerate(results, 1):
        print(f"[{i}/{len(results)}] {os.path.basename(audio_path)}")
        text = transcriber.transcribe_file(audio_path)
        if text:
            transcription_data.append({
                "url": reel_url,
                "audio": audio_path,
                "transcription": text
            })
            
    # Save a master JSON with all transcriptions in the dated folder
    all_trans_path = os.path.join(transcriber.output_dir, "all_transcriptions.json")
    with open(all_trans_path, "w") as f:
        json.dump(transcription_data, f, indent=2)
    
    print(f"\n✨ All transcriptions completed and saved to: {transcriber.output_dir}")
    return all_trans_path
