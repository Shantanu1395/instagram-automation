import os
import sys
import json
import time

# Add current directory to path so imports work
sys.path.append(os.getcwd())

from src.browser import BrowserManager
from src.instagram import InstagramBot
from src.audio_processor import process_reels_from_file

def main():
    # Credentials from environment
    username = os.getenv("IG_USERNAME")
    password = os.getenv("IG_PASSWORD")
    
    if not username or not password:
        print("Error: IG_USERNAME and IG_PASSWORD environment variables are not set.")
        return

    # Initialize Browser
    headless_mode = os.getenv("HEADLESS", "false").lower() == "true"
    print(f"Starting Browser (Headless: {headless_mode})...")
    browser_mgr = BrowserManager(headless=headless_mode)
    page = browser_mgr.start()
    
    try:
        bot = InstagramBot(page)
        # Login if needed (usually persistent context handles this, but good to check)
        bot.login_if_needed(username, password)
        
        source_file = "recent_links_only.txt"
        reels_file = "reels_only.txt"
        
        if not os.path.exists(source_file):
            print(f"Error: {source_file} not found. Run src/main.py first.")
            return

        # Always extract fresh reels from the latest report
        print(f"Syncing {reels_file} with {source_file}...")
        from extract_links import extract_reels
        extract_reels(source_file, reels_file)
        
        if not os.path.exists(reels_file) or os.path.getsize(reels_file) == 0:
            print("No new reels to process.")
            return

        results = process_reels_from_file(reels_file, browser_mgr)
        
        print("\n" + "="*40)
        print("AUDIO EXTRACTION SUMMARY")
        if results:
            for link, path in results:
                print(f"✅ {link} -> {path}")
        else:
            print("No audio files extracted.")
        print("="*40)
        
    except Exception as e:
        print(f"Critical Error: {e}")
    finally:
        print("\nClosing browser...")
        browser_mgr.close()

if __name__ == "__main__":
    main()
