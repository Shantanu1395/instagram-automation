import os
import sys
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
    psutil.cpu_percent(interval=None) # Initialize CPU tracking
    
    # Initialize Browser
    headless_mode = os.getenv("HEADLESS", "false").lower() == "true"
    print(f"Starting Browser (Headless: {headless_mode})...")
    browser_mgr = BrowserManager(headless=headless_mode)
    page = browser_mgr.start()
    
    try:
        bot = InstagramBot(page)
        
        # 1. Login
        bot.login_if_needed(username, password)
        
        # 2. Load influencers from need_updates.txt
        input_file = "need_updates.txt"
        if not os.path.exists(input_file):
            print(f"Error: {input_file} not found.")
            return

        with open(input_file, "r") as f:
            influencers = [line.strip() for line in f if line.strip()]
        
        print(f"Checking {len(influencers)} influencers for updates in the last 24 hours...")
        
        # 3. Check Posts
        output_results = []
        for i, user in enumerate(influencers):
            print(f"\n[{i+1}/{len(influencers)}] Processing @{user}...")
            # check_posts_for_user now returns a list of dictionaries with date and status
            all_posts = bot.check_posts_for_user(user, days=1, max_posts=6)
            
            user_log = [f"@{user}:"]
            recent_found = False
            
            if all_posts:
                for p in all_posts:
                    status = "[RECENT]" if p['is_recent'] else "[OLD]"
                    if p['is_recent']: recent_found = True
                    user_log.append(f"  {status} {p['date']} - {p['url']}")
            else:
                user_log.append("  No posts found on profile.")
            
            if not recent_found and all_posts:
                 user_log.append("  (No posts in the last 24h among top 6)")
                 
            output_results.append("\n".join(user_log))
        
        # 4. Save Final Report
        with open("influencer_updates_last_24h.txt", "w") as f:
            f.write("=== Instagram Updates Detailed Report (Last 24 Hours) ===\n")
            f.write(f"Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("\n\n".join(output_results))
        
        print("\n✅ Job Complete. Detailed report saved to influencer_updates_last_24h.txt")
        
    except KeyboardInterrupt:
        print("\nJob interrupted by user.")
    except Exception as e:
        print(f"Critical Error: {e}")
        page.screenshot(path="fatal_error.png")
    finally:
        # Performance Report
        end_time = time.time()
        elapsed = end_time - start_time
        stats = get_process_stats()
        
        print("\n" + "="*40)
        print("PERFORMANCE REPORT")
        print(f"Total Time:   {elapsed:.2f} seconds ({elapsed/60:.2f} minutes)")
        print(f"Peak Memory:  ~{stats['memory_mb']:.2f} MB (Process + Browser)")
        print(f"CPU Threads:  {psutil.cpu_count()} logical cores")
        print("="*40)
        
        print("\nClosing browser properly to ensure no ghost processes...")
        browser_mgr.close()
        # Small delay to let browser processes exit
        time.sleep(1)

if __name__ == "__main__":
    main()
