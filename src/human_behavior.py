import time
import random
import numpy as np
from playwright.sync_api import Page

def bezier_curve(p0, p1, p2, p3, n=20):
    """Generates n points along a cubic Bezier curve."""
    t = np.linspace(0, 1, n)
    curve = (1-t)**3 * np.array(p0)[:, None] + \
            3*(1-t)**2 * t * np.array(p1)[:, None] + \
            3*(1-t) * t**2 * np.array(p2)[:, None] + \
            t**3 * np.array(p3)[:, None]
    return curve.T

class HumanBehavior:
    def __init__(self, page: Page):
        self.page = page
        self.last_mouse_pos = (random.randint(0, 500), random.randint(0, 500))

    def move_mouse_to(self, target_x, target_y, steps=None):
        """Moves mouse to target coordinates using a smooth Bezier curve."""
        if steps is None:
            steps = random.randint(15, 30)
        
        start_x, start_y = self.last_mouse_pos
        
        # Control points for the curve
        cp1 = (
            start_x + (target_x - start_x) * random.uniform(0.1, 0.4),
            start_y + (target_y - start_y) * random.uniform(0.1, 0.9)
        )
        cp2 = (
            start_x + (target_x - start_x) * random.uniform(0.6, 0.9),
            start_y + (target_y - start_y) * random.uniform(0.1, 0.9)
        )
        
        points = bezier_curve((start_x, start_y), cp1, cp2, (target_x, target_y), n=steps)
        
        for p in points:
            self.page.mouse.move(p[0], p[1])
            time.sleep(random.uniform(0.005, 0.02))
        
        self.last_mouse_pos = (target_x, target_y)

    def click_element(self, selector, wait_after=True):
        """Finds an element, moves mouse to it, and clicks."""
        try:
            element = self.page.wait_for_selector(selector, timeout=10000)
            if not element:
                return False
                
            box = element.bounding_box()
            if not box:
                return False
                
            # Target middle of the element with some randomness
            target_x = box['x'] + box['width'] * random.uniform(0.2, 0.8)
            target_y = box['y'] + box['height'] * random.uniform(0.2, 0.8)
            
            self.move_mouse_to(target_x, target_y)
            time.sleep(random.uniform(0.1, 0.5))
            self.page.mouse.down()
            time.sleep(random.uniform(0.05, 0.15))
            self.page.mouse.up()
            
            if wait_after:
                time.sleep(random.uniform(1.0, 3.0))
            return True
        except Exception as e:
            print(f"Error in click_element {selector}: {e}")
            return False

    def scroll_naturally(self, distance=None):
        """Performs a human-like scroll with jitter."""
        if distance is None:
            distance = random.randint(300, 700)
            
        steps = random.randint(5, 10)
        for _ in range(steps):
            jitter = random.randint(-20, 20)
            step_dist = (distance // steps) + jitter
            self.page.mouse.wheel(0, step_dist)
            time.sleep(random.uniform(0.1, 0.4))

    def human_type(self, selector, text):
        """Types text into an element with variable speed and errors."""
        self.click_element(selector, wait_after=False)
        for char in text:
            # Random chance to make a "mistake" and fix it (rare)
            if random.random() < 0.03:
                wrong_char = random.choice('abcdefghijklmnopqrstuvwxyz')
                self.page.keyboard.type(wrong_char)
                time.sleep(random.uniform(0.1, 0.3))
                self.page.keyboard.press("Backspace")
                time.sleep(random.uniform(0.1, 0.2))
            
            self.page.keyboard.type(char)
            time.sleep(random.uniform(0.05, 0.25)) # Human typing speed
        
        time.sleep(random.uniform(0.5, 1.2))

    def random_sleep(self, min_s=1.0, max_s=4.0):
        """Sleeps for a random amount of time."""
        time.sleep(random.uniform(min_s, max_s))
