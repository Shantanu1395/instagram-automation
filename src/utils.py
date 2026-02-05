import json
import os

def load_selectors(file_path="config/selectors.json"):
    base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    full_path = os.path.join(base_path, file_path)
    with open(full_path, 'r') as f:
        return json.load(f)
