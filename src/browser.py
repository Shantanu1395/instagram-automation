import os
import time
from playwright.sync_api import sync_playwright

class BrowserManager:
    def __init__(self, headless=False):
        self.data_dir = os.getenv("CHROME_DATA_DIR", os.path.join(os.getcwd(), "chrome_data"))
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
        self.headless = headless
        self.playwright = None
        self.context = None
        self.page = None

    def start(self):
        self.playwright = sync_playwright().start()
        print(f"Launching browser with user data dir: {self.data_dir}")
        self.context = self.playwright.chromium.launch_persistent_context(
            user_data_dir=self.data_dir,
            headless=self.headless,
            viewport={"width": 1366, "height": 768},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            args=[
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars",
                "--disable-dev-shm-usage",
                "--disable-browser-side-navigation",
                "--disable-gpu",
                "--no-first-run",
                "--no-zygote",
                "--disable-setuid-sandbox",
                "--ignore-certificate-errors",
                "--disable-extensions"
            ]
        )
        
        if len(self.context.pages) > 0:
            self.page = self.context.pages[0]
        else:
            self.page = self.context.new_page()
            
        # Disable cache to force network requests for media
        self.context.set_offline(False) # Ensure online
        # Note: set_cache_enabled is not on context, let's use it on page if possible
        # or use headers. 
        # Actually in Playwright sync, it's on the page.
        # self.page.set_cache_enabled(False)
        
        # Add basic evasion scripts
        self.page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        # Route logic to intercept and disable cache headers for media
        def handle_media_route(route):
            request = route.request
            headers = {**request.headers}
            headers["Cache-Control"] = "no-cache"
            headers["Pragma"] = "no-cache"
            route.continue_(headers=headers)
        
        # Only intercept likely media/audio URLs
        self.page.route("**/reel/**", handle_media_route)
        self.page.route("**/*.m4a*", handle_media_route)
        self.page.route("**/*.mp4*", handle_media_route)
        self.page.route("**/video_dash/**", handle_media_route)
        
        return self.page

    def close(self):
        print("Closing browser...")
        if self.context:
            self.context.close()
        if self.playwright:
            self.playwright.stop()

    def export_cookies_netscape(self, output_path):
        """Exports cookies in Netscape format for yt-dlp."""
        if not self.context:
            return False
            
        cookies = self.context.cookies()
        with open(output_path, "w") as f:
            f.write("# Netscape HTTP Cookie File\n")
            f.write("# http://curl.haxx.se/rfc/cookie_spec.html\n")
            f.write("# This is a generated file!  Do not edit.\n\n")
            
            for c in cookies:
                # domain, flag, path, secure, expiration, name, value
                domain = c['domain']
                flag = "TRUE" if domain.startswith(".") else "FALSE"
                path = c['path']
                secure = "TRUE" if c['secure'] else "FALSE"
                expires = int(c.get('expires', time.time() + 3600*24*30)) # Default 30 days
                name = c['name']
                value = c['value']
                
                f.write(f"{domain}\t{flag}\t{path}\t{secure}\t{expires}\t{name}\t{value}\n")
        return True
