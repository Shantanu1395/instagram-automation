import os
import subprocess
import json
import time

class AudioProcessor:
    def __init__(self, page, output_dir="audio_files", cookies_file=None):
        self.page = page
        
        # Determine specific run folder
        run_id = os.getenv("RUN_ID", time.strftime("%Y%m%d_%H%M%S"))
        self.output_dir = os.path.join(output_dir, run_id)
        
        self.cookies_file = cookies_file
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)
            
    def get_results_path(self):
        """Returns the path to the results JSON file."""
        return os.path.join(self.output_dir, "extraction_results.json")

    def extract_audio_for_reel(self, reel_url, username, reel_id):
        # ... (rest of the method is same)
        """Extracts audio using yt-dlp for maximum reliability."""
        # Use filename friendly format: username_reelid
        filename_base = f"{username}_{reel_id}"
        print(f"  🎵 Extracting audio for {filename_base} using yt-dlp...")
        
        output_template = os.path.join(self.output_dir, f"{filename_base}.%(ext)s")
        final_mp3 = os.path.join(self.output_dir, f"{filename_base}.mp3")
        
        # Check if already exists
        if os.path.exists(final_mp3):
            print(f"    ✅ Audio already exists: {final_mp3}")
            return final_mp3

        try:
            # Command to use yt-dlp for audio extraction
            command = [
                "yt-dlp",
                "--no-check-certificate",
                "-x",
                "--audio-format", "mp3",
                "-o", output_template
            ]
            
            # Add cookies if available
            if self.cookies_file and os.path.exists(self.cookies_file):
                command.extend(["--cookies", self.cookies_file])
            
            command.append(reel_url)
            
            # Run command
            result = subprocess.run(command, capture_output=True, text=True)
            
            if result.returncode == 0:
                if os.path.exists(final_mp3):
                    print(f"    ✅ Successfully extracted: {final_mp3}")
                    return final_mp3
                else:
                    print(f"    ⚠️ yt-dlp finished but {final_mp3} not found.")
            else:
                print(f"    ❌ yt-dlp failed: {result.stderr}")
                
        except Exception as e:
            print(f"    ❌ Error during extraction for {reel_id}: {e}")
            
        return None

def process_reels_from_file(file_path, browser_mgr):
    """Processes a list of reels from a file."""
    if not os.path.exists(file_path):
        print(f"Error: {file_path} not found.")
        return []

    # Export cookies for yt-dlp
    cookies_file = "instagram_cookies.txt"
    print(f"Exporting cookies to {cookies_file}...")
    browser_mgr.export_cookies_netscape(cookies_file)

    with open(file_path, "r") as f:
        reels = [line.strip() for line in f if line.strip()]

    print(f"\nProcessing {len(reels)} links for audio extraction...")
    
    processor = AudioProcessor(browser_mgr.page, cookies_file=cookies_file)
    results = []
    
    for i, reel_url in enumerate(reels, 1):
        # Parse URL: https://www.instagram.com/username/reel/reel_id/
        try:
            parts = reel_url.strip("/").split("/")
            # Instagram URLs vary, but usually username is index 3 and reel_id is index 5 or 4
            # index 0: https:, 1: "", 2: www.instagram.com, 3: username, 4: reel, 5: id
            username = parts[3]
            reel_id = parts[-1] 
            
            print(f"[{i}/{len(reels)}] Processing {username}'s reel ({reel_id})")
            
            mp3_path = processor.extract_audio_for_reel(reel_url, username, reel_id)
            if mp3_path:
                results.append((reel_url, mp3_path))
        except Exception as e:
            print(f"    ❌ Error parsing URL {reel_url}: {e}")
            
    # Save results to a json for reference within the dated folder
    results_path = processor.get_results_path()
    with open(results_path, "w") as f:
        json.dump(results, f, indent=2)
        
    # Also save a 'latest' symlink or copy if needed, but for now just print
    print(f"\n✅ Audio extraction complete. Results saved to: {results_path}")
        
    return results
