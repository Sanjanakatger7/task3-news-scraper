#!/usr/bin/env python3
"""
scraper.py
Simple news headline scraper — saves headlines to a .txt file.

Usage:
    python scraper.py --url "https://www.bbc.com/news" --out headlines.txt
"""

import argparse
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import urllib.robotparser
import sys

# Change this user-agent to include your contact email if you want:
USER_AGENT = "Mozilla/5.0 (compatible; InternshipScraper/1.0; +https://example.com)"

def allowed_by_robots(url, user_agent=USER_AGENT):
    """Check robots.txt for the domain. Returns True if allowed or robots cannot be fetched."""
    try:
        parsed = urlparse(url)
        robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
        rp = urllib.robotparser.RobotFileParser()
        rp.set_url(robots_url)
        rp.read()
        return rp.can_fetch(user_agent, url)
    except Exception:
        # If robots.txt cannot be fetched/parsed, warn and continue cautiously.
        print("Warning: couldn't fetch/parse robots.txt — proceeding but please check site policy.")
        return True

def fetch_html(url, timeout=10):
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    return resp.text

def extract_headlines(html):
    soup = BeautifulSoup(html, "html.parser")

    # Collect text from headline-like tags
    candidates = []
    for tagname in ("h1", "h2", "h3", "title"):
        for tag in soup.find_all(tagname):
            text = tag.get_text(separator=" ", strip=True)
            if text:
                text = " ".join(text.split())
                candidates.append(text)

    # If few results, also try anchor texts (common for news links)
    if len(candidates) < 6:
        for a in soup.find_all("a", href=True):
            text = a.get_text(strip=True)
            if text and len(text) >= 12 and any(c.isalpha() for c in text):
                candidates.append(text)

    # Deduplicate while keeping order
    seen = set()
    headlines = []
    for t in candidates:
        if t not in seen:
            seen.add(t)
            headlines.append(t)

    # Optional: filter out tiny strings
    headlines = [h for h in headlines if len(h) >= 8]
    return headlines

def save_headlines(headlines, out_path):
    with open(out_path, "w", encoding="utf-8") as f:
        for h in headlines:
            f.write(h + "\n")

def main():
    parser = argparse.ArgumentParser(description="Scrape headlines from a news page and save to a .txt file.")
    parser.add_argument("--url", "-u", required=True, help="Target page URL (e.g. https://www.bbc.com/news)")
    parser.add_argument("--out", "-o", default="headlines.txt", help="Output text file (default: headlines.txt)")
    args = parser.parse_args()

    url = args.url
    out_file = args.out

    print("Target URL:", url)
    if not allowed_by_robots(url):
        print("This URL disallows scraping via robots.txt. Please choose another URL or get permission.")
        sys.exit(1)

    try:
        html = fetch_html(url)
    except Exception as e:
        print("Failed to fetch page:", e)
        sys.exit(1)

    headlines = extract_headlines(html)
    if not headlines:
        print("No headlines found with default heuristics. You may need to customize selectors for the site.")
        sys.exit(1)

    save_headlines(headlines, out_file)
    print(f"Saved {len(headlines)} headlines to {out_file}")
    for i, h in enumerate(headlines, 1):
        print(f"{i}. {h}")

if __name__ == "__main__":
    main()
