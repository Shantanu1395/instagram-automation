import time
import os
from datetime import datetime, timedelta
from playwright.sync_api import Page, TimeoutError
from src.utils import load_selectors

class InstagramBot:
    def __init__(self, page: Page):
        self.page = page
        self.selectors = load_selectors()
        self.data_dir = "data"
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def _capture_failure(self, context_name):
        """Captures screenshot and HTML on failure for debugging."""
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            shot_path = os.path.join(self.data_dir, f"fail_{context_name}_{timestamp}.png")
            html_path = os.path.join(self.data_dir, f"fail_{context_name}_{timestamp}.html")
            
            self.page.screenshot(path=shot_path, full_page=True)
            with open(html_path, "w", encoding="utf-8") as f:
                f.write(self.page.content())
            
            print(f"❌ FAILURE DETECTED in {context_name}. Saved to {shot_path}")
        except Exception as e:
            print(f"Could not capture failure artifacts: {e}")

    def login_if_needed(self, username, password):
        print("Checking login state...")
        try:
            self.page.goto("https://www.instagram.com/", wait_until="domcontentloaded", timeout=60000)
            
            # Check if we are on the login page vs home page
            # If we see the username input, we are definitely NOT logged in
            try:
                if self.page.locator(self.selectors['login']['username_input']).count() > 0:
                    print("Login form detected. Proceeding to login.")
                else:
                    # Check for logged-in indicators with a bit more patience
                    indicators = [
                        self.selectors['home']['search_icon'],
                        "a[href='/']", 
                        "a[href='/direct/inbox/']",
                        "svg[aria-label='New post']"
                    ]
                    
                    for indicator in indicators:
                        if self.page.locator(indicator).count() > 0:
                            print("✅ Already logged in (detected via indicator).")
                            return
                    
                    # One more wait just in case
                    self.page.wait_for_timeout(2000)
                    if self.page.locator(self.selectors['home']['search_icon']).count() > 0:
                        print("✅ Already logged in (detected after wait).")
                        return

            except:
                pass

            # If we reach here, we might need to login
            print("Not obviously logged in. Navigating to login page.")
            self.page.goto("https://www.instagram.com/accounts/login/")
            
            # Wait for the username field to appear
            try:
                self.page.wait_for_selector(self.selectors['login']['username_input'], timeout=10000)
            except:
                # If it's still not there, maybe we ARE logged in but indicators failed
                if self.page.locator(self.selectors['home']['search_icon']).count() > 0:
                    print("✅ Appearing to be logged in after all.")
                    return
                else:
                    raise Exception("Could not find login fields or home page indicators.")

            self.page.fill(self.selectors['login']['username_input'], username)
            self.page.fill(self.selectors['login']['password_input'], password)
            self.page.click(self.selectors['login']['login_button'])
            
            # Wait for login to complete
            self.page.wait_for_selector(self.selectors['home']['search_icon'], timeout=20000)
            print("✅ Login successful.")
            
            # Handle "Save Login Info" or "Turn on Notifications" modals if they appear
            time.sleep(3)
            if self.page.locator(self.selectors['home']['not_now_button']).count() > 0:
                 self.page.locator(self.selectors['home']['not_now_button']).click()
            
        except Exception as e:
            self._capture_failure("login")
            raise e

    def get_following_list(self, my_username):
        print(f"Fetching following list for {my_username}...")
        users = set()
        try:
            # Go to profile
            self.page.goto(f"https://www.instagram.com/{my_username}/")
            
            # Click 'following' link
            self.page.click(f"a[href*='/{my_username}/following/']")
            
            # Wait for modal
            self.page.wait_for_selector(self.selectors['following_modal']['modal_dialog'])
            
            last_count = 0
            retries = 0
            
            while True:
                links = self.page.locator(self.selectors['following_modal']['user_list_item']).all()
                count = len(links)
                
                if count > 0:
                    links[-1].scroll_into_view_if_needed()
                
                # Extract hrefs
                for link in links:
                    href = link.get_attribute("href")
                    if href:
                        users.add(href.strip("/"))
                
                print(f"Found {len(users)} users...")
                
                if count == last_count:
                    retries += 1
                    time.sleep(2)
                    if retries > 3: # End of list
                        break
                else:
                    retries = 0
                
                last_count = count
                time.sleep(1) 

            return list(users)

        except Exception as e:
            self._capture_failure("get_following")
            raise e

    def check_posts_for_user(self, username, days=1, max_posts=6, cache=None):
        """
        Checks the top max_posts of a user for activity within the last 'days'.
        Uses 'cache' (dict) to avoid re-navigating to old posts.
        """
        print(f"Checking posts for {username}...")
        if cache is None:
            cache = {}
            
        try:
            self.page.goto(f"https://www.instagram.com/{username}/", wait_until="domcontentloaded")
            
            # Brief wait then scroll to trigger grid loading
            time.sleep(3)
            self.page.mouse.wheel(0, 1000)
            time.sleep(2)

            # Check for private account (simple text check)
            if "This Account is Private" in self.page.content():
                print(f"Skipping {username} (Private)")
                return []

            # Find ALL links and filter for actual post/reel content
            all_links = self.page.locator("a").all()
            unique_urls = []
            seen_base_urls = set()
            
            junk_patterns = ["/c/", "/legal/", "/careers/", "/about/", "/accounts/", "/meta_verified/", "facebook.com", "threads.net", "/explore/", "/tags/"]
            
            for link in all_links:
                href = link.get_attribute("href")
                if not href: continue
                
                full_url = href if href.startswith("http") else f"https://www.instagram.com{href}"
                clean_url = full_url.split('?')[0].rstrip('/')
                
                # Must be a post/reel/tv and NOT junk
                if any(p in clean_url for p in ["/p/", "/reel/", "/tv/"]):
                    if not any(j in clean_url for j in junk_patterns):
                        if clean_url not in seen_base_urls:
                            parts = clean_url.replace("https://www.instagram.com", "").strip("/").split("/")
                            if 1 <= len(parts) <= 3:
                                unique_urls.append(clean_url)
                                seen_base_urls.add(clean_url)
                            
                if len(unique_urls) >= max_posts:
                    break
            
            if not unique_urls:
                print(f"  No valid posts found in extracted links for {username}")
                return []
            
            cutoff_date = datetime.now() - timedelta(days=days)
            all_checked_data = [] 
            
            for post_url in unique_urls:
                # OPTIMIZATION: Check if we already have this date in cache
                cached_date_str = cache.get(post_url)
                
                if cached_date_str:
                    try:
                        post_date = datetime.fromisoformat(cached_date_str)
                        is_recent = post_date > cutoff_date.replace(tzinfo=None)
                        
                        info = {
                            "url": post_url,
                            "date": cached_date_str,
                            "is_recent": is_recent
                        }
                        all_checked_data.append(info)
                        print(f"  ⚡️ Cached: {post_url} ({cached_date_str}) {'[RECENT]' if is_recent else '[OLD]'}")
                        continue # Skip navigation!
                    except ValueError:
                        pass # If cache is corrupt, just re-fetch
                
                # If not cached, navigate and fetch
                self.page.goto(post_url, wait_until="domcontentloaded")
                try:
                    self.page.wait_for_selector("time[datetime]", timeout=10000)
                    time_element = self.page.locator("time[datetime]").first
                    dt_str = time_element.get_attribute("datetime")
                    
                    if not dt_str: continue

                    post_date = datetime.fromisoformat(dt_str.replace('Z', '+00:00')).replace(tzinfo=None)
                    is_recent = post_date > cutoff_date.replace(tzinfo=None)
                    
                    date_str = post_date.strftime("%Y-%m-%d %H:%M:%S")
                    info = {
                        "url": post_url,
                        "date": date_str,
                        "is_recent": is_recent
                    }
                    all_checked_data.append(info)
                    
                    # Update the cache object (it's passed by reference)
                    cache[post_url] = date_str
                    
                    status_icon = "✅" if is_recent else "⚪️"
                    print(f"  {status_icon} {post_url} ({date_str})")

                except Exception as e:
                     print(f"  Error checking post {post_url}: {e}")
            
            return all_checked_data
            
        except Exception as e:
             print(f"❌ Error checking {username}: {e}")
             self._capture_failure(f"check_posts_{username}")
             return []
