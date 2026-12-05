import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup


# =====================================
# 1. CONFIGURATION
# =====================================

BASE_URL = "https://boroshor.ir"

PROJECT_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = PROJECT_DIR / "data" / "raw"
OUTPUT_DIR = DATA_DIR / "boroshor"

URLS_FILE = DATA_DIR / "boroshor_urls.json"
FAILED_FILE = DATA_DIR / "boroshor_failed.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "MedicineResearchBot/1.0"

DELAY = 3.0
MAX_DRUGS = 0  # 0 = all URLs

session = requests.Session()

session.headers.update({
    "User-Agent": USER_AGENT,
    "Accept": "text/html"
})


# =====================================
# 2. JSON HELPERS
# =====================================

def load_json(path, default):
    if not path.exists():
        return default

    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    # Write to a temporary file first
    temp_path = path.with_suffix(".tmp")

    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(
            data,
            file,
            ensure_ascii=False,
            indent=2
        )

    temp_path.replace(path)


# =====================================
# 3. CHECK ROBOTS.TXT
# =====================================

def load_robots():
    robots_url = f"{BASE_URL}/robots.txt"

    response = session.get(
        robots_url,
        timeout=20
    )

    response.raise_for_status()

    robots = RobotFileParser()
    robots.parse(response.text.splitlines())

    return robots


# =====================================
# 4. DOWNLOAD HTML
# =====================================

def fetch_page(url, robots):
    if not robots.can_fetch(USER_AGENT, url):
        raise PermissionError(
            f"Crawling is not allowed: {url}"
        )

    time.sleep(DELAY)

    try:
        response = session.get(
            url,
            timeout=(10, 30)
        )

        # Do not continue if access is restricted
        if response.status_code in (401, 403, 429):
            raise PermissionError(
                f"Website restricted access "
                f"(HTTP {response.status_code}): {url}"
            )

        response.raise_for_status()

        return BeautifulSoup(response.text, "lxml")

    except requests.RequestException as error:
        print(f"Connection error: {url}")
        print(f"Reason: {error}")
        return None


# =====================================
# 5. EXTRACT MEDICINE CONTENT
# =====================================

def extract_medicine(soup, url):

    if soup is None:
        raise ValueError("HTML was not downloaded")

    main = soup.find("main")

    if main is None:
        raise ValueError("Main content missing")

    heading = main.find("h1")

    if heading is None:
        raise ValueError("Medicine name missing")

    name = heading.get_text(" ", strip=True)

    # Create a copy so original HTML is unchanged
    article = BeautifulSoup(str(main), "lxml")

    # Remove non-medical HTML components
    for tag in article.select(
        "script, style, nav, footer, aside, "
        "button, form, noscript, svg"
    ):
        tag.decompose()

    # Extract text while preserving line breaks
    text = article.get_text(
        separator="\n",
        strip=True
    )

    # Remove sections that belong to navigation
    for marker in (
        "داروهای مرتبط",
        "این دارو در نسخه‌های بیماری‌ها"
    ):
        if marker in text:
            text = text.split(marker, 1)[0]

    # Normalize whitespace
    lines = []

    for line in text.splitlines():
        cleaned = re.sub(r"\s+", " ", line).strip()

        if cleaned:
            lines.append(cleaned)

    content = "\n".join(lines)

    return {
        "name_fa": name,
        "source_url": url,
        "crawled_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "content": content
    }


# =====================================
# 6. CHECK EXISTING FILE
# =====================================

def is_valid_medicine_file(path):
    if not path.exists():
        return False

    try:
        data = load_json(path, {})

        return (
            isinstance(data, dict)
            and bool(data.get("name_fa"))
            and len(data.get("content", "")) >= 300
            and bool(data.get("source_url"))
        )

    except (OSError, ValueError, TypeError):
        return False


# =====================================
# 7. CRAWL MEDICINES
# =====================================

def crawl_drugs(urls, robots):

    total = len(urls) if MAX_DRUGS == 0 else min(
        MAX_DRUGS,
        len(urls)
    )

    # Load failures from previous runs
    previous_failures = load_json(FAILED_FILE, [])

    failed = {
        item["url"]: item["error"]
        for item in previous_failures
        if isinstance(item, dict)
        and "url" in item
        and "error" in item
    }

    saved = 0
    skipped = 0

    def persist_failures():
        save_json(
            FAILED_FILE,
            [
                {"url": url, "error": error}
                for url, error in sorted(failed.items())
            ]
        )

    for index, url in enumerate(urls[:total], 1):

        slug = urlparse(url).path.strip("/").split("/")[-1]

        if not slug:
            print(f"Invalid URL: {url}")
            failed[url] = "Invalid URL"
            persist_failures()
            continue

        output = OUTPUT_DIR / f"{slug}.json"

        # Resume already completed downloads
        if is_valid_medicine_file(output):
            skipped += 1

            # Remove old failure if download succeeded
            if url in failed:
                del failed[url]
                persist_failures()

            print(
                f"[{index}/{total}] "
                f"Already saved: {slug}"
            )
            continue

        print(f"[{index}/{total}] Downloading: {slug}")

        try:
            soup = fetch_page(url, robots)

            # Connection failed: skip current medicine
            if soup is None:
                failed[url] = "Connection error"
                persist_failures()

                print(f"Skipped: {slug}")
                continue

            medicine = extract_medicine(soup, url)

            # Validate content
            if len(medicine["content"]) < 300:
                raise ValueError(
                    "Article contains fewer than "
                    "300 characters"
                )

            save_json(output, medicine)

            # Clear previous failure on success
            failed.pop(url, None)
            persist_failures()

            saved += 1

            print(
                f"Saved: {medicine['name_fa']} "
                f"({len(medicine['content'])} chars)"
            )

        except PermissionError:
            persist_failures()
            raise

        except (
            requests.RequestException,
            ValueError,
            OSError
        ) as error:

            failed[url] = str(error)
            persist_failures()

            print(f"Failed: {slug} | {error}")

    print("\n" + "=" * 45)
    print("CRAWL SUMMARY")
    print("=" * 45)

    print("Total URLs selected:", total)
    print("New medicines saved:", saved)
    print("Previously saved:", skipped)
    print("Outstanding failed URLs:", len(failed))
    print("Output directory:", OUTPUT_DIR)
    print("Failure report:", FAILED_FILE)


# =====================================
# 8. MAIN
# =====================================

if __name__ == "__main__":

    print("Loading medicine URLs...")

    urls = load_json(URLS_FILE, [])

    if not isinstance(urls, list) or not urls:
        raise ValueError(
            "No medicine URLs found in boroshor_urls.json"
        )

    # Remove duplicate URLs
    urls = list(dict.fromkeys(urls))

    print("Total medicine URLs:", len(urls))

    print("Checking crawler permissions...")
    robots = load_robots()

    print("Starting medicine collection...\n")

    crawl_drugs(urls, robots)
