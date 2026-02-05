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
            self.page.goto("https://www.instagram.com/", wait_until="domcontentloaded")
            
            # Check for multiple possible logged-in indicators
            indicators = [
                self.selectors['home']['search_icon'],
                "a[href='/']", # Home link
                "a[href='/direct/inbox/']" # Inbox
            ]
            
            found = False
            for indicator in indicators:
                try:
                    self.page.wait_for_selector(indicator, timeout=3000)
                    found = True
                    break
                except:
                    continue
            
            if found:
                print("✅ Already logged in.")
                return
            else:
                print("Not logged in. Proceeding to login.")

            # Perform Login
            self.page.goto("https://www.instagram.com/accounts/login/")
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
            
            modal_xpath = "//div[@role='dialog']//div[@class='xyi19xy x1ccrb07 x1xfsgkm x14yjl9h x18nykt9 x6s0dn4 x972fbf xcfux6l x1qhh985 xm0m39n x9f619 x78zum5 xl56j7k x224287']"
             # Note: Selectors for the scrolling container are tricky and change often. 
             # usually it is the div containing the list items.
            
            # We will scroll until we hit the bottom or a limit
            # For robustness, let's just grab visible ones and scroll a bit.
            # The User requested "all channels", which implies a full scroll.
            
            scroll_box = self.page.locator("div[role='dialog'] div[style*='height']").first
            # This selector is very brittle. A better way involves finding the direct parent of list items.
            
            # Let's try locating the list items and scrolling the last one into view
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
                time.sleep(1) # Be nice
                
                # if len(users) > 50: # Safety cap removed for full list fetch
                #      print("Safety cap reached (50 users).")
                #      break

            return list(users)

        except Exception as e:
            self._capture_failure("get_following")
            raise e

    def check_posts_for_user(self, username, days=1, max_posts=6):
        print(f"Checking posts for {username}...")
        recent_posts = []
        try:
            # Navigate with a safer wait condition
            self.page.goto(f"https://www.instagram.com/{username}/", wait_until="domcontentloaded")
            
            # Short wait for any blockers/hydration
            time.sleep(2)

            # Check for private account
            if "This Account is Private" in self.page.content():
                print(f"Skipping {username} (Private)")
                return []

            # WAIT for at least one post to appear, or the 'No posts yet' text
            try:
                # Wait up to 15 seconds for a post anchor (p, reel, tv) or empty state
                # using href* to match /username/p/ style links
                self.page.wait_for_selector("a[href*='/p/'], a[href*='/reel/'], a[href*='/tv/'], div._aa_j", timeout=15000)
            except TimeoutError:
                print(f"  Timeout waiting for posts on {username}")
                # Debug: what links DO exist?
                try:
                    all_links = self.page.locator("a").all()[:20]
                    print(f"  Debug: First 20 links found on page:")
                    for l in all_links:
                        print(f"    - {l.get_attribute('href')}")
                except:
                    pass
                
                self._capture_failure(f"no_posts_found_{username}")
                return []

            # Now safe to grab links
            # Get all links that look like posts
            all_elements = self.page.locator("a").all()
            post_links = []
            seen_hrefs = set()
            for link in all_elements:
                href = link.get_attribute("href")
                if href and ("/p/" in href or "/reel/" in href or "/tv/" in href):
                    # Clean the href (remove query params if any)
                    clean_href = href.split('?')[0].rstrip('/')
                    if clean_href not in seen_hrefs:
                        post_links.append(link)
                        seen_hrefs.add(clean_href)
                if len(post_links) >= max_posts:
                    break
            
            if not post_links:
                print(f"  No post links extracted for {username}. Found {len(all_elements)} total links.")
                return []

            cutoff_date = datetime.now() - timedelta(days=days)
            
            for link in post_links:
                url = link.get_attribute("href")
                if not url: continue
                
                # Robust full URL construction
                if url.startswith("http"):
                    full_url = url
                else:
                    full_url = f"https://www.instagram.com{url}"
                
                # Filter out obvious non-post links that might have slipped through
                if "/explore/" in full_url or "/tags/" in full_url:
                    continue
                
                # Navigate to post
                self.page.goto(full_url, wait_until="domcontentloaded")
                
                # Wait for timestamp
                try:
                    self.page.wait_for_selector(self.selectors['post']['time_element'], timeout=3000)
                    time_element = self.page.locator(self.selectors['post']['time_element']).first
                    dt_str = time_element.get_attribute("datetime")
                    
                    if not dt_str: 
                        print(f"  Could not find datetime on {full_url}")
                        continue

                    # ISO format: 2023-10-27T10:00:00.000Z
                    post_date = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
                    
                    if post_date.replace(tzinfo=None) > cutoff_date.replace(tzinfo=None):
                        recent_posts.append(full_url)
                        print(f"  Found recent post: {full_url}")
                    else:
                        print("  Post too old, stopping check for this user.")
                        break 
                except Exception as e:
                     print(f"  Error checking post {full_url}: {e}")
            
            return recent_posts
            
        except Exception as e:
             print(f"❌ Error checking {username}: {e}")
             self._capture_failure(f"check_posts_{username}")
             return []
