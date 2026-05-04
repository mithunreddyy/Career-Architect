from __future__ import annotations

import html
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from career_architect.exceptions import ScrapeError
from career_architect.logger import logger
from career_architect.text import normalize_whitespace


@dataclass(slots=True)
class ScrapeResult:
    """ScrapeResult class."""
    source: str
    title: str
    text: str


class JobScraper:
    """JobScraper class."""
    def fetch(self, source: str) -> ScrapeResult:
        """Execute fetch."""
        logger.info(f"Scraping job source: {source}")
        parsed = urllib.parse.urlparse(source)
        if parsed.scheme in {"http", "https"}:
            return self._fetch_url_with_retry(source)
        path = Path(source)
        if path.exists():
            raw = path.read_text(encoding="utf-8")
            if path.suffix.lower() in {".html", ".htm"}:
                return self._from_html(path.name, raw)
            return ScrapeResult(source=path.name, title=path.stem, text=normalize_whitespace(raw))
        
        logger.error(f"Local file not found: {source}")
        raise ScrapeError(f"Unable to read job source: {source}")

    def _fetch_url_with_retry(self, url: str, max_retries: int = 3) -> ScrapeResult:
        """Execute _fetch_url_with_retry."""
        for attempt in range(max_retries):
            try:
                logger.debug(f"Attempt {attempt + 1}/{max_retries} fetching {url}")
                req = urllib.request.Request(
                    url,
                    headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
                )
                with urllib.request.urlopen(req, timeout=20) as response:
                    content = response.read().decode("utf-8", errors="ignore")
                return self._from_html(url, content)
            except urllib.error.URLError as e:
                logger.warning(f"Network error on attempt {attempt + 1}: {e}")
                if attempt == max_retries - 1:
                    logger.error(f"Failed to fetch {url} after {max_retries} attempts")
                    raise ScrapeError(f"Network fetch failed for {url}: {e}") from e
                time.sleep(2 ** attempt)  # exponential backoff
        raise ScrapeError("Unreachable fetch state")

    def _from_html(self, source: str, content: str) -> ScrapeResult:
        """Execute _from_html."""
        title_match = re.search(r"<title>(.*?)</title>", content, flags=re.IGNORECASE | re.DOTALL)
        title = html.unescape(title_match.group(1).strip()) if title_match else "Scraped Job"
        stripped = re.sub(r"<script.*?</script>|<style.*?</style>", " ", content, flags=re.IGNORECASE | re.DOTALL)
        stripped = re.sub(r"<[^>]+>", "\n", stripped)
        text = html.unescape(normalize_whitespace(stripped))
        return ScrapeResult(source=source, title=title, text=text)
