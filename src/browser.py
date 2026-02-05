import os
from playwright.sync_api import sync_playwright

class BrowserManager:
    def __init__(self, headless=False):
        self.data_dir = os.path.join(os.getcwd(), "chrome_data")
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
                "--disable-infobars"
            ]
        )
        
        if len(self.context.pages) > 0:
            self.page = self.context.pages[0]
        else:
            self.page = self.context.new_page()
            
        # Add basic evasion scripts
        self.page.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return self.page

    def close(self):
        print("Closing browser...")
        if self.context:
            self.context.close()
        if self.playwright:
            self.playwright.stop()
