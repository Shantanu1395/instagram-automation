import os
import sys
import json
# Add current directory to path so imports work
sys.path.append(os.getcwd())

from src.browser import BrowserManager
from src.instagram import InstagramBot

import psutil
import time
from datetime import datetime

def get_process_stats():
    process = psutil.Process(os.getpid())
    # Children processes (Chromium) stats
    children = process.children(recursive=True)
    total_mem = process.memory_info().rss
    for child in children:
        try:
            total_mem += child.memory_info().rss
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return {
        "memory_mb": total_mem / (1024 * 1024),
        "cpu_percent": process.cpu_percent(interval=None) # Note: first call is always 0.0
    }

def main():
    # Credentials from environment
    username = os.getenv("IG_USERNAME")
    password = os.getenv("IG_PASSWORD")
    
    if not username or not password:
        print("Error: IG_USERNAME and IG_PASSWORD environment variables are not set.")
        return

    # Start tracking
    start_time = time.time()
    psutil.cpu_percent(interval=None) 
    
    # 0. Load Cache for Idempotency
    cache_file = "data/processed_posts.json"
    cache = {}
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r") as f:
                cache = json.load(f)
            print(f"Loaded cache with {len(cache)} existing post dates.")
        except Exception as e:
            print(f"Could not load cache: {e}")

    # Initialize Browser
    headless_mode = os.getenv("HEADLESS", "false").lower() == "true"
    print(f"Starting Browser (Headless: {headless_mode})...")
    browser_mgr = BrowserManager(headless=headless_mode)
    page = browser_mgr.start()
    
    try:
        bot = InstagramBot(page)
        bot.login_if_needed(username, password)
        
        input_file = "need_updates.txt"
        if not os.path.exists(input_file):
            print(f"Error: {input_file} not found.")
            return

        with open(input_file, "r") as f:
            influencers = [line.strip() for line in f if line.strip()]
        
        print(f"Checking {len(influencers)} influencers...")
        
        detailed_results = []
        recent_only_results = []
        
        for i, user in enumerate(influencers):
            print(f"\n[{i+1}/{len(influencers)}] Processing @{user}...")
            all_posts = bot.check_posts_for_user(user, days=1, max_posts=6, cache=cache)
            
            user_log = [f"@{user}:"]
            user_recent_links = []
            
            if all_posts:
                for p in all_posts:
                    status = "[RECENT]" if p['is_recent'] else "[OLD]"
                    if p['is_recent']:
                        user_recent_links.append(f"  - {p['url']}")
                    user_log.append(f"  {status} {p['date']} - {p['url']}")
            else:
                user_log.append("  No posts found on profile.")
            
            if not user_recent_links and all_posts:
                  user_log.append("  (No posts in the last 24h among top 6)")
                 
            detailed_results.append("\n".join(user_log))
            
            if user_recent_links:
                header = f"@{user}:"
                recent_only_results.append(f"{header}\n" + "\n".join(user_recent_links))
        
        # 4. Save Detailed Report
        with open("influencer_updates_last_24h.txt", "w") as f:
            f.write("=== Instagram Updates Detailed Report (Last 24 Hours) ===\n")
            f.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("\n\n".join(detailed_results))

        # 5. Save Recent Links Only Report
        with open("recent_links_only.txt", "w") as f:
            f.write("=== Recent Instagram Links Only (Last 24 Hours) ===\n")
            f.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            if recent_only_results:
                f.write("\n\n".join(recent_only_results))
            else:
                f.write("No new updates found in this run.")

        # 6. Save Updated Cache
        if not os.path.exists("data"): os.makedirs("data")
        with open(cache_file, "w") as f:
            json.dump(cache, f, indent=2)
        
        print(f"\n✅ Job Complete.")
        print("   - Detailed report: influencer_updates_last_24h.txt")
        print("   - Recent links:    recent_links_only.txt")
        print(f"   - Cache updated:   {cache_file}")
        
    except KeyboardInterrupt:
        print("\nJob interrupted by user.")
    except Exception as e:
        print(f"Critical Error: {e}")
        try: page.screenshot(path="data/fatal_error.png")
        except: pass
    finally:
        # Performance Report (Same as before)
        end_time = time.time()
        elapsed = end_time - start_time
        stats = get_process_stats()
        
        print("\n" + "="*40)
        print("PERFORMANCE REPORT")
        print(f"Total Time:   {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")
        print(f"Peak Memory:  ~{stats['memory_mb']:.2f} MB (Process + Browser)")
        print(f"CPU Threads:  {psutil.cpu_count()} logical cores")
        print("="*40)
        
        print("\nClosing browser...")
        browser_mgr.close()
        time.sleep(1)

if __name__ == "__main__":
    main()
