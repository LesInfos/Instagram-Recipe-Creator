import time
import math
import sys
from playwright.sync_api import sync_playwright

INPUT_FILE = "links.txt"
OUTPUT_FILE = "captions.txt"

MAX_RETRIES = 3
DELAY_IG = 6.0
DELAY_YT = 2.0
RESTART_BROWSER_EVERY = 25


# -------------------------------
# Utility
# -------------------------------
def progress_bar(percent):
    bar_len = 40
    filled_len = int(bar_len * percent / 100)
    bar = "=" * filled_len + "-" * (bar_len - filled_len)
    sys.stdout.write(f"\r[{bar}] {percent:.0f}%")
    sys.stdout.flush()


def is_instagram(url):
    return "instagram.com/reel" in url


def is_youtube(url):
    return "youtube.com/shorts" in url or "youtu.be" in url


# -------------------------------
# Instagram Extractor (stable)
# -------------------------------
def extract_instagram_caption(page, url):
    try:
        page.goto(url, timeout=90000)
        page.wait_for_load_state("domcontentloaded")
        time.sleep(3)

        # Accept cookies if needed
        try:
            page.click("text=Allow all", timeout=2000)
        except:
            pass

        # Force render
        page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
        time.sleep(2)

        # Expand "more"
        for _ in range(3):
            try:
                page.click("text=more", timeout=1500)
                time.sleep(0.4)
            except:
                break

        candidates = []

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

        blacklist = [
            "never miss a post",
            "watch on instagram",
            "view all comments",
            "liked by",
            "follow",
            "see translation",
            "original audio",
        ]

        clean = []
        for t in candidates:
            low = t.lower()
            if len(t) < 12:
                continue
            if any(b in low for b in blacklist):
                continue
            clean.append(t)

        if not clean:
            try:
                og = page.locator('meta[property="og:description"]').get_attribute("content")
                if og:
                    return og.strip()
            except:
                pass
            return "(No caption found)"

        return max(clean, key=len).strip()

    except Exception as e:
        return f"[IG ERROR] {e}"


# -------------------------------
# YouTube Shorts Extractor
# -------------------------------
def extract_youtube_caption(page, url):
    try:
        page.goto(url, timeout=60000)
        page.wait_for_load_state("domcontentloaded")
        time.sleep(2)

        title = page.title().replace(" - YouTube", "").strip()

        try:
            desc = page.locator('meta[name="description"]').get_attribute("content")
        except:
            desc = ""

        caption = f"{title}\n{desc}".strip()

        return caption if caption else "(No caption found)"

    except Exception as e:
        return f"[YT ERROR] {e}"


# -------------------------------
# MAIN
# -------------------------------
def main():
    with open(INPUT_FILE, "r") as f:
        urls = [line.strip() for line in f if line.strip()]

    total = len(urls)
    step = max(1, math.floor(total * 0.05))
    captions = []

    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            headless=True,
            args=["--disable-gpu", "--no-sandbox", "--disable-dev-shm-usage"]
        )

        page = browser.new_page(user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0 Safari/537.36"
        ))

        for i, url in enumerate(urls, 1):

            # Restart browser periodically
            if i % RESTART_BROWSER_EVERY == 0:
                try:
                    page.close()
                    browser.close()
                except:
                    pass

                browser = pw.chromium.launch(headless=True)
                page = browser.new_page()
                time.sleep(5)

            attempt = 0
            success = False

            while attempt < MAX_RETRIES and not success:
                attempt += 1

                try:
                    if is_instagram(url):
                        caption = extract_instagram_caption(page, url)

                    elif is_youtube(url):
                        caption = extract_youtube_caption(page, url)

                    else:
                        caption = "[ERROR] Unsupported URL"

                    success = True

                except Exception as e:
                    print(f"\n[WARN] Retry {attempt} for {url}")
                    print("Reason:", e)

                    try:
                        page.close()
                        browser.close()
                    except:
                        pass

                    time.sleep(10)

                    browser = pw.chromium.launch(headless=True)
                    page = browser.new_page()

            if not success:
                caption = "[ERROR] Failed after retries"

            captions.append((url, caption))

            # Progress
            if i % step == 0 or i == total:
                progress_bar((i / total) * 100)

            # Delay
            if is_instagram(url):
                time.sleep(DELAY_IG)
            else:
                time.sleep(DELAY_YT)

        browser.close()

    print("\nWriting output...")

    with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
        for url, cap in captions:
            f.write(f"URL: {url}\n")
            f.write(f"CAPTION:\n{cap}\n")
            f.write("\n" + "="*80 + "\n\n")

    print("✅ Done! Saved to", OUTPUT_FILE)


if __name__ == "__main__":
    main()