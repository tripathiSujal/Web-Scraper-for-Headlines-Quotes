"""
Project 04: Web Scraper for Headlines & Quotes
Requirements:
  - HTTP requests handling (requests + headers + timeout + error handling)
  - HTML tag inspection & extraction (BeautifulSoup)
  - Data formatting into clean text (.txt) and JSON (.json)

Install required libraries first (Windows PowerShell / CMD):
  python -m pip install requests beautifulsoup4

Run:
  python scraper.py
"""

from datetime import datetime
import json
from pathlib import Path
from bs4 import BeautifulSoup
import requests

# Identify ourselves as a regular browser so sites do not block the request.
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

QUOTES_URL = "https://quotes.toscrape.com/"
TECH_NEWS_URL = "https://news.ycombinator.com/"
OUTPUT_DIR = Path(__file__).parent / "scraped_output"


def fetch_html(url: str, timeout: int = 10) -> str | None:
    """Download the raw HTML of a web page with safe error handling."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()  # Raises an error for 4xx / 5xx status codes.
        return response.text
    except requests.exceptions.Timeout:
        print(f"Error: Request to {url} timed out after {timeout} seconds.")
    except requests.exceptions.ConnectionError:
        print(f"Error: Could not connect to {url}. Check your internet connection.")
    except requests.exceptions.HTTPError as err:
        print(f"HTTP Error: {err}")
    except requests.exceptions.RequestException as err:
        print(f"Unexpected request error: {err}")
    return None


def parse_quotes(html: str, limit: int = 10) -> list[dict]:
    """Extract quotes, authors, and tags from quotes.toscrape.com HTML."""
    soup = BeautifulSoup(html, "html.parser")
    quote_blocks = soup.find_all("div", class_="quote")

    results = []
    for block in quote_blocks[:limit]:
        text_tag = block.find("span", class_="text")
        author_tag = block.find("small", class_="author")
        tag_elements = block.find_all("a", class_="tag")

        # Skip broken blocks safely instead of crashing with AttributeError.
        if not text_tag or not author_tag:
            continue

        results.append(
            {
                "quote": text_tag.get_text(strip=True),
                "author": author_tag.get_text(strip=True),
                "tags": [tag.get_text(strip=True) for tag in tag_elements],
            }
        )
    return results


def parse_tech_headlines(html: str, limit: int = 10) -> list[dict]:
    """Extract tech headlines and links from Hacker News HTML."""
    soup = BeautifulSoup(html, "html.parser")
    headline_spans = soup.find_all("span", class_="titleline")

    results = []
    for span in headline_spans[:limit]:
        link_tag = span.find("a")
        if not link_tag:
            continue

        title = link_tag.get_text(strip=True)
        link = link_tag.get("href", "")

        # Some Hacker News links are relative (e.g. "item?id=12345").
        if link.startswith("item?"):
            link = f"https://news.ycombinator.com/{link}"

        results.append({"title": title, "url": link})
    return results


def save_to_json(data: list[dict], filename: str, source_url: str) -> Path:
    """Save extracted items as clean, readable JSON."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = OUTPUT_DIR / filename

    payload = {
        "source": source_url,
        "scraped_at": datetime.now().isoformat(timespec="seconds"),
        "count": len(data),
        "items": data,
    }

    with file_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    return file_path


def save_to_text(data: list[dict], filename: str, mode: str) -> Path:
    """Save extracted items as clean, human-readable text."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    file_path = OUTPUT_DIR / filename

    lines = [
        f"Scraped on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        f"Total items: {len(data)}",
        "=" * 50,
        "",
    ]

    for index, item in enumerate(data, start=1):
        if mode == "quotes":
            tags_str = ", ".join(item["tags"]) if item["tags"] else "None"
            lines.append(f"{index}. {item['quote']}")
            lines.append(f"   - {item['author']} [Tags: {tags_str}]")
        else:
            lines.append(f"{index}. {item['title']}")
            lines.append(f"   Link: {item['url']}")
        lines.append("")

    with file_path.open("w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return file_path


def get_limit_from_user(default: int = 10) -> int:
    """Ask the user how many items to scrape with safe input validation."""
    raw = input(f"How many items do you want? (1-30, default {default}): ").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        if 1 <= value <= 30:
            return value
        print(f"Please enter a number between 1 and 30. Using {default}.")
    except ValueError:
        print(f"Invalid number. Using default ({default}).")
    return default


def main() -> None:
    print("=== Web Scraper: Headlines & Quotes ===")
    print("1. Scrape Quotes (quotes.toscrape.com)")
    print("2. Scrape Tech Headlines (Hacker News)")
    choice = input("Choose 1 or 2: ").strip()

    if choice == "1":
        mode = "quotes"
        url = QUOTES_URL
        base_name = "quotes"
    elif choice == "2":
        mode = "headlines"
        url = TECH_NEWS_URL
        base_name = "tech_headlines"
    else:
        print("Invalid choice. Please run again and enter 1 or 2.")
        return

    limit = get_limit_from_user(default=10)
    print(f"\nFetching {url} ...")
    html = fetch_html(url)
    if not html:
        print("Could not download the page. Stopping.")
        return

    items = (
        parse_quotes(html, limit=limit)
        if mode == "quotes"
        else parse_tech_headlines(html, limit=limit)
    )

    if not items:
        print("No items found. The website HTML structure may have changed.")
        return

    json_path = save_to_json(items, f"{base_name}.json", url)
    txt_path = save_to_text(items, f"{base_name}.txt", mode)

    print(f"\nDone! Extracted {len(items)} items.")
    print(f"Saved JSON: {json_path}")
    print(f"Saved TXT:  {txt_path}")


if __name__ == "__main__":
    main()