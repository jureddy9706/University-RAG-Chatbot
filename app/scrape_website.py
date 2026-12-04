"""Collect university pages selected by the configured sitemap filters."""
import hashlib
import logging
from pathlib import Path
from urllib.parse import urlparse

import requests
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "cleaned_texts"
logger = logging.getLogger(__name__)


def fetch_sitemap_urls(sitemap_url: str, visited=None) -> list[str]:
    visited = set() if visited is None else visited
    if sitemap_url in visited:
        return []
    visited.add(sitemap_url)
    response = requests.get(sitemap_url, timeout=30)
    response.raise_for_status()
    soup = BeautifulSoup(response.content, "xml")
    if soup.find("sitemapindex"):
        return [
            url for loc in soup.find_all("loc")
            for url in fetch_sitemap_urls(loc.get_text(strip=True), visited)
        ]
    return [loc.get_text(strip=True) for loc in soup.find_all("loc")]


def clean_html(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text(separator="\n").splitlines() if line.strip()]
    return "\n\n".join(lines)


def scrape_main():
    with (ROOT / "app" / "config.yaml").open(encoding="utf-8") as handle:
        config = yaml.safe_load(handle)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    saved = 0
    for url in dict.fromkeys(fetch_sitemap_urls(config["sitemap_url"])):
        path = urlparse(url).path
        if config["filters_to_include"] and not any(
            item in path for item in config["filters_to_include"]
        ):
            continue
        if any(item in path for item in config["filters_to_exclude"]):
            continue
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            text = clean_html(response.text)
            if text:
                filename = hashlib.sha256(url.encode()).hexdigest() + ".txt"
                (OUTPUT_DIR / filename).write_text(text, encoding="utf-8")
                saved += 1
        except requests.RequestException:
            logger.warning("Could not fetch %s", url)
    if not saved:
        raise RuntimeError("No pages saved; check the sitemap and filters")
    logger.info("Saved %d pages", saved)


def scrape_and_save():
    """Backward-compatible entry point."""
    scrape_main()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scrape_main()
