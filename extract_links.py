import re
import os

def extract_reels(input_file, output_file):
    with open(input_file, 'r') as f:
        content = f.read()
    
    # Matches URLs like https://www.instagram.com/username/reel/CODE/
    # Also handles /p/ links just in case, though user specified reels
    links = re.findall(r'https://www\.instagram\.com/[^/]+/(?:reel|p)/[A-Za-z0-9_-]+', content)
    
    # Remove duplicates while preserving order
    unique_links = []
    seen = set()
    for link in links:
        if link not in seen:
            unique_links.append(link)
            seen.add(link)
            
    with open(output_file, 'w') as f:
        for link in unique_links:
            f.write(link + '\n')
            
    print(f"Extracted {len(unique_links)} links to {output_file}")

if __name__ == "__main__":
    extract_reels("recent_links_only.txt", "reels_only.txt")
