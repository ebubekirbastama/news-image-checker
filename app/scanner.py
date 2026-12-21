"""Desktop-independent asynchronous sitemap and cover-image scanner."""
from __future__ import annotations

import asyncio
import gzip
import io
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from typing import Callable
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from PIL import Image

COLUMNS = ("Article URL", "Title", "Image URL", "Status", "Details")
STATUSES = ("Valid", "Missing image", "Broken image", "Unverified")
FILTERS = ("Missing / broken", "Unverified", "All", "Valid")


@dataclass(frozen=True)
class Settings:
    sitemap: str = ""
    workers: int = 4
    delay: float = 0.5
    timeout: int = 20
    limit: int = 0
    selector: str = ""


# Default detection avoids site-specific settings. A custom selector overrides it.
AUTO_SELECTORS = (
    'meta[property="og:image:secure_url"]',
    'meta[property="og:image"], meta[name="og:image"]',
    'meta[name="twitter:image"], meta[property="twitter:image"], meta[name="twitter:image:src"]',
    'link[rel="image_src"]',
    '[itemprop="image"]',
    'article img',
    'main img',
)


def find_image_url(soup: BeautifulSoup, page_url: str, selector: str = "") -> str | None:
    """Return one HTTP(S) image candidate, without executing page scripts."""
    base = soup.find("base", href=True)
    if base:
        base_url = urljoin(page_url, str(base["href"]))
        if urlsplit(base_url).scheme in ("https", "http"):
            page_url = base_url
    for rule in ((selector,) if selector else AUTO_SELECTORS):
        for node in soup.select(rule):
            candidates = []
            if node.name == "meta":
                candidates.append(node.get("content"))
            elif node.name == "link":
                candidates.append(node.get("href"))
            else:
                candidates.extend(node.get(k) for k in (
                    "data-src", "data-lazy-src", "data-original"))
                for key in ("data-srcset", "srcset"):
                    srcset = node.get(key)
                    if isinstance(srcset, str) and not srcset.lstrip().lower().startswith("data:"):
                        for option in srcset.split(","):
                            parts = option.strip().split()
                            if parts:
                                candidates.append(parts[0])
                candidates.append(node.get("src"))
                candidates.append(node.get("content"))
            for candidate in candidates:
                if not isinstance(candidate, str) or not candidate.strip():
                    continue
                try:
                    resolved = urljoin(page_url, candidate.strip())
                    parts = urlsplit(resolved)
                    if parts.scheme in ("https", "http") and parts.hostname:
                        return resolved
                except ValueError:
                    continue
    return None


async def scan(
    settings: Settings,
    on_total: Callable[[int], None],
    on_rows: Callable[[list[dict]], None],
    on_warning: Callable[[str], None],
    *,
    transport: httpx.AsyncBaseTransport | None = None,
) -> int:
    """Scan nested sitemaps, sending completed rows in small batches.

    Cancelling this coroutine cancels workers/requests and flushes completed rows.
    """
    if not settings.sitemap:
        raise ValueError("A sitemap URL is required")
    if settings.workers < 1 or settings.delay < 0 or settings.timeout <= 0 or settings.limit < 0:
        raise ValueError("Invalid scan settings")
    pending_rows: list[dict] = []
    last_emit = time.monotonic()
    completed = 0

    def flush() -> None:
        nonlocal last_emit
        if pending_rows:
            on_rows(pending_rows.copy())
            pending_rows.clear()
            last_emit = time.monotonic()

    async with httpx.AsyncClient(
        follow_redirects=True,
        timeout=settings.timeout,
        headers={"User-Agent": "NewsImageChecker/1.0"},
        limits=httpx.Limits(max_connections=settings.workers),
        transport=transport,
    ) as client:

        async def get(url: str) -> httpx.Response:
            await asyncio.sleep(settings.delay)
            return await client.get(url)

        seen_sitemaps: set[str] = set()
        urls: list[str] = []
        seen_urls: set[str] = set()

        async def load(url: str) -> None:
            if url in seen_sitemaps or (settings.limit and len(urls) >= settings.limit):
                return
            seen_sitemaps.add(url)
            try:
                r = await get(url)
                r.raise_for_status()
                data = r.content
                if data.startswith(b"\x1f\x8b"):
                    data = gzip.decompress(data)
                root = ET.fromstring(data)
                kind = root.tag.split("}")[-1]
                if kind not in ("sitemapindex", "urlset"):
                    raise ValueError("Invalid sitemap")
                for item in root:
                    loc = next((x.text for x in item if x.tag.split("}")[-1] == "loc"), None)
                    if not loc or not loc.strip():
                        continue
                    loc = urljoin(str(r.url), loc.strip())
                    if kind == "sitemapindex":
                        await load(loc)
                    elif loc not in seen_urls:
                        seen_urls.add(loc)
                        urls.append(loc)
                    if settings.limit and len(urls) >= settings.limit:
                        break
            except Exception as exc:
                on_warning(f"{url}: {exc}")

        await load(settings.sitemap)
        on_total(len(urls))
        if not urls:
            return 0

        image_cache: dict[str, asyncio.Task] = {}

        async def inspect_image(url: str) -> tuple[str, str]:
            try:
                r = await get(url)
                if r.status_code in (404, 410):
                    return "Broken image", f"HTTP {r.status_code}"
                if r.status_code >= 400:
                    return "Unverified", f"HTTP {r.status_code}"
                try:
                    with Image.open(io.BytesIO(r.content)) as im:
                        im.verify()
                    return "Valid", "Valid image"
                except Exception:
                    if "svg" in r.headers.get("content-type", "").lower():
                        try:
                            if ET.fromstring(r.content).tag.split("}")[-1] == "svg":
                                return "Valid", "SVG"
                        except Exception:
                            pass
                    text = BeautifulSoup(r.content[:200000], "html.parser").get_text(" ", strip=True).lower()
                    if any(s in text for s in (
                        "sayfa bulunamadı", "aradığınız sayfa mevcut değil", "404", "page not found"
                    )):
                        return "Broken image", "404 / Page not found"
                    return "Broken image", "Not valid image data"
            except Exception as exc:
                return "Unverified", str(exc) or type(exc).__name__

        async def check(url: str) -> dict:
            row = dict.fromkeys(COLUMNS, "")
            row["Article URL"] = url
            try:
                r = await get(url)
                r.raise_for_status()
                soup = BeautifulSoup(r.content, "html.parser")
                row["Title"] = soup.title.get_text(strip=True) if soup.title else ""
                img = find_image_url(soup, str(r.url), settings.selector)
                if img is None:
                    row.update(Status="Missing image", Details="No featured image URL found")
                    return row
                row["Image URL"] = img
                if img not in image_cache:
                    image_cache[img] = asyncio.create_task(inspect_image(img))
                row["Status"], row["Details"] = await image_cache[img]
            except Exception as exc:
                row.update(Status="Unverified", Details=str(exc) or type(exc).__name__)
            return row

        # An iterator is enough; next() is atomic between awaits in this event loop.
        iterator = iter(urls)

        async def worker() -> None:
            nonlocal completed
            for url in iterator:
                pending_rows.append(await check(url))
                completed += 1
                if len(pending_rows) >= 100 or time.monotonic() - last_emit >= 0.12:
                    flush()

        async def periodic_flush() -> None:
            while True:
                await asyncio.sleep(0.15)
                flush()

        workers = [asyncio.create_task(worker()) for _ in range(min(settings.workers, len(urls)))]
        broadcaster = asyncio.create_task(periodic_flush())
        try:
            await asyncio.gather(*workers)
        finally:
            broadcaster.cancel()
            for task in workers:
                if not task.done():
                    task.cancel()
            for task in image_cache.values():
                if not task.done():
                    task.cancel()
            await asyncio.gather(broadcaster, *workers, *image_cache.values(), return_exceptions=True)
            flush()
    return completed


def matches_filter(status: str, mode: str) -> bool:
    if mode == "All":
        return True
    if mode == "Missing / broken":
        return status in ("Missing image", "Broken image")
    return status == mode
