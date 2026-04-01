#Risheek
#ILOVEVIBECODING

import time
import math
import sys
from playwright.sync_api import sync_playwright

INPUT_FILE = "recipes.txt"
OUTPUT_FILE = "recipecaptions.txt"

def progress_bar(percent):
    bar_len = 40
    filled_len = int(round(bar_len * percent / 100))
    bar = "=" * filled_len + "-" * (bar_len - filled_len)
    sys.stdout.write(f"\r[{bar}] {percent:.0f}%")
    sys.stdout.flush()

def is_cta_like(text):
    """Return True if text looks like a UI/CTA string we should ignore."""
    if not text:
        return True
    t = text.strip().lower()
    ctas = [
        "never miss a post from",
        "see translation",
        "see more",
        "more",
        "follow",
        "follow for more",
        "like",
        "view insights",
        "view profile",
        "watch on instagram",
        "view this post on instagram",
    ]
    # very short UI strings
    if len(t) < 6:
        return True
    for c in ctas:
        if c in t:
            return True
    return False

def extract_caption_from_page(page):
    try:
        # ✅ PRIMARY: wait for any visible caption-like text
        page.wait_for_selector("h1, span[dir='auto']", timeout=30000)
        time.sleep(1.5)

        # ✅ Try clicking all "more" buttons
        for _ in range(3):
            try:
                page.click("text=more", timeout=1500)
                time.sleep(0.4)
            except:
                break

        candidates = []

        # ✅ Pull from all likely caption containers
        selectors = [
            "h1",
            "span[dir='auto']",
            "div[role='presentation'] span",
            "div[role='dialog'] span",
        ]

        for sel in selectors:
            nodes = page.query_selector_all(sel)
            for n in nodes:
                try:
                    txt = n.inner_text().strip()
                    if txt:
                        candidates.append(txt)
                except:
                    pass

        # ✅ Filter UI junk
        blacklist = [
            "never miss a post",
            "watch on instagram",
            "view all comments",
            "liked by",
            "follow",
            "see translation",
            "original audio",
            "reels",
            "instagram",
        ]

        clean = []
        for t in candidates:
            low = t.lower()
            if len(t) < 12:
                continue
            if any(b in low for b in blacklist):
                continue
            clean.append(t)

        # ✅ STRONG FALLBACK: meta tag (works on nearly all public reels)
        if not clean:
            try:
                og = page.locator('meta[property="og:description"]').get_attribute("content")
                if og:
                    return og.strip()
            except:
                pass
            return "(No caption found)"

        # ✅ Keep the longest real text block
        return max(clean, key=len).strip()

    except Exception as e:
        return f"(Extraction error: {e})"

def main():
    # Read URLs
    with open(INPUT_FILE, "r") as f:
        urls = [line.strip() for line in f if line.strip()]

    total = len(urls)
    step = max(1, math.floor(total * 0.05))
    captions = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        page = browser.new_page(user_agent=
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        )

        for i, url in enumerate(urls, 1):
            try:
                page.goto(url, timeout=60000)
                page.wait_for_load_state("domcontentloaded")
                time.sleep(2.5)

                # Handle cookie/consent popup if it appears
                try:
                    page.click("text=Allow all", timeout=2000)
                    time.sleep(1.0)
                except:
                    pass

                # Force hydration
                page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
                time.sleep(2.0)
                caption = extract_caption_from_page(page)
            except Exception as e:
                caption = f"[ERROR] {e}"

            captions.append([ url, caption])

            if i % step == 0 or i == total:
                progress_bar((i / total) * 100)



        browser.close()

    print("\nWriting captions...")

    # Write output file
    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for cap in captions:
            f.write(cap[0]+ "\n")
            f.write(cap[1] + "\n\n")

    print("Done! Saved to:", OUTPUT_FILE)

if __name__ == "__main__":
    main()
