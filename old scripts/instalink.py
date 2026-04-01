import instaloader
import re
import math
import sys

INPUT_FILE = "recipes.txt"
OUTPUT_FILE = "recipecaptions.txt"
SESSION_FILE = "session-your_username"  # Replace with your Instagram username session file
INSTAGRAM_USERNAME = "your_username"    # Replace with your Instagram username

SHORTCODE_RE = re.compile(r"instagram\.com/(?:p|reel|tv)/([A-Za-z0-9_-]+)")

def progress_bar(percent):
    bar_len = 40
    filled_len = int(round(bar_len * percent / 100))
    bar = "=" * filled_len + "-" * (bar_len - filled_len)
    sys.stdout.write(f"\r[{bar}] {percent:.0f}%")
    sys.stdout.flush()

def main():
    L = instaloader.Instaloader()

    try:
        L.load_session_from_file(INSTAGRAM_USERNAME, filename=SESSION_FILE)
    except FileNotFoundError:
        print(f"Session file {SESSION_FILE} not found. Run 'instaloader -l {INSTAGRAM_USERNAME}' first.")
        return

    with open(INPUT_FILE, "r") as f:
        links = [line.strip() for line in f if line.strip()]

    total = len(links)
    step = max(1, math.floor(total * 0.05))  # update every 5%
    captions = []

    for i, link in enumerate(links, 1):
        match = SHORTCODE_RE.search(link)
        if not match:
            captions.append("")
            print(f"Skipping invalid URL: {link}")
            continue
        shortcode = match.group(1)
        try:
            post = instaloader.Post.from_shortcode(L.context, shortcode)
            caption = post.caption or "(No caption)"
        except Exception as e:
            caption = f"[ERROR] {e}"
            print(f"Error fetching {link}: {e}")

        captions.append(caption)

        if i % step == 0 or i == total:
            progress_bar((i / total) * 100)


    print()  # Newline after progress bar

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for cap in captions:
            f.write(cap + "\n\n")

    print(f"Done! Captions saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
