import asyncio
import csv
import gzip
import io
import tempfile
import unittest
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from PIL import Image
from openpyxl import load_workbook

from scanner import COLUMNS, Settings, scan, matches_filter, find_image_url
from bs4 import BeautifulSoup
from exports import export_rows


def sitemap(*urls, kind="urlset"):
    item = "sitemap" if kind == "sitemapindex" else "url"
    return (f'<{kind} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' +
            "".join(f"<{item}><loc>{u}</loc></{item}>" for u in urls) +
            f"</{kind}>").encode()


def png():
    stream = io.BytesIO()
    Image.new("RGB", (10, 10), "red").save(stream, format="PNG")
    return stream.getvalue()


class ScanTests(unittest.IsolatedAsyncioTestCase):
    async def test_nested_statuses_cache_and_exports(self):
        calls = Counter()
        base = "https://test.local"
        pages = {
            "good": '<title>Türkçe başlık</title><div class="post-image"><img data-src="/good.png" src="placeholder"></div>',
            "repeat": '<div class="post-image"><img src="/good.png"></div>',
            "missing": "<title>Görselsiz</title>",
            "empty": '<div class="post-image"><img></div>',
            "broken": '<div class="post-image"><img src="/gone"></div>',
            "removed": '<div class="post-image"><img src="/removed"></div>',
            "blocked": '<div class="post-image"><img src="/blocked"></div>',
            "fake": '<div class="post-image"><img src="/fake"></div>',
            "invalid": '<div class="post-image"><img src="/invalid"></div>',
            "svg": '<div class="post-image"><img src="/svg"></div>',
            "srcset": '<div class="post-image"><img data-srcset="/good.png 1x, /gone 2x"></div>',
        }
        async def handler(req):
            p = req.url.path
            calls[p] += 1
            if p == "/sitemap.xml":
                return httpx.Response(200, content=sitemap(base+"/nested.xml.gz", base+"/bad.xml", kind="sitemapindex"))
            if p == "/nested.xml.gz":
                return httpx.Response(200, content=gzip.compress(sitemap(*[base+"/a/"+x for x in pages],base+"/a/good")))
            if p == "/bad.xml":
                return httpx.Response(200, content=b"<bad/>")
            if p.startswith("/a/"):
                return httpx.Response(200, text=pages[p.rsplit("/", 1)[-1]])
            if p == "/good.png":
                return httpx.Response(200, content=png(), headers={"Content-Type":"image/png"})
            if p == "/gone":
                return httpx.Response(404)
            if p == "/removed":
                return httpx.Response(410)
            if p == "/blocked":
                return httpx.Response(403)
            if p == "/fake":
                return httpx.Response(200, text="404 Page not found")
            if p == "/invalid":
                return httpx.Response(200, content=b"not an image")
            if p == "/svg":
                return httpx.Response(200, text='<svg xmlns="http://www.w3.org/2000/svg"/>',
                                      headers={"Content-Type":"image/svg+xml"})
            return httpx.Response(500)
        total, rows, warnings = [], [], []
        config = Settings(base+"/sitemap.xml", 10, 0, 5, 0, ".post-image img")
        count = await scan(config, total.append, rows.extend, warnings.append, transport=httpx.MockTransport(handler))
        self.assertEqual(count, len(pages))
        self.assertEqual(total, [len(pages)])
        self.assertEqual(len(warnings), 1)
        self.assertEqual(calls["/good.png"], 1)
        self.assertEqual(Counter(x["Status"] for x in rows), {
            "Valid":4, "Missing image":2, "Broken image":4, "Unverified":1
        })
        self.assertEqual(next(x for x in rows if x["Article URL"].endswith("/good"))["Title"], "Türkçe başlık")
        filtered = [x for x in rows if matches_filter(x["Status"], "Missing / broken")]
        self.assertEqual(len(filtered), 6)
        self.assertEqual(len([x for x in rows if matches_filter(x["Status"], "All")]), 11)
        with tempfile.TemporaryDirectory() as d:
            csv_path = str(Path(d)/"results.csv")
            xlsx_path = str(Path(d)/"results.xlsx")
            export_rows(csv_path, filtered, "CSV")
            with open(csv_path, encoding="utf-8-sig", newline="") as f:
                self.assertEqual(list(csv.DictReader(f)), filtered)
            export_rows(xlsx_path, filtered, "Excel")
            book = load_workbook(xlsx_path, read_only=True)
            vals = list(book.active.values)
            book.close()
            self.assertEqual(vals[0], COLUMNS)
            self.assertEqual(len(vals), len(filtered)+1)
        rows, total = [], []
        config = Settings(base+"/sitemap.xml", 3, 0, 5, 2, ".post-image img")
        await scan(config, total.append, rows.extend, lambda _:None, transport=httpx.MockTransport(handler))
        self.assertEqual(total, [2])
        self.assertEqual(len(rows), 2)

    async def test_cancel_flushes_completed_rows(self):
        base = "https://test.local"
        ready = asyncio.Event()
        async def handler(req):
            if req.url.path == "/sitemap.xml":
                return httpx.Response(200, content=sitemap(base+"/fast", base+"/slow"))
            if req.url.path == "/fast":
                return httpx.Response(200, text="<title>Hazır</title>")
            ready.set()
            await asyncio.sleep(20)
            return httpx.Response(200)
        rows = []
        task = asyncio.create_task(scan(Settings(base+"/sitemap.xml", 1, 0, 20),
                                        lambda _:None, rows.extend, lambda _:None,
                                        transport=httpx.MockTransport(handler)))
        await ready.wait()
        task.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Status"], "Missing image")


class GlobalEditionTests(unittest.TestCase):
    def test_default_settings_are_site_independent(self):
        config = Settings()
        self.assertEqual(config.sitemap, "")
        self.assertEqual(config.selector, "")
        self.assertLessEqual(config.workers, 4)

    def test_automatic_detection_and_override(self):
        content = (
            '<meta property="og:image" content="/social.jpg">'
            '<article><img class="featured" data-src="/original.webp" src="placeholder.png"></article>'
        )
        soup = BeautifulSoup(content, "html.parser")
        self.assertEqual(find_image_url(soup, "https://example.com/news/1"), "https://example.com/social.jpg")
        self.assertEqual(find_image_url(soup, "https://example.com/news/1", ".featured"), "https://example.com/original.webp")
        self.assertIsNone(find_image_url(soup, "https://example.com/news/1", ".nonexistent"))

    def test_twitter_metadata_and_base_url(self):
        soup = BeautifulSoup(
            '<base href="https://cdn.example.com/images/"><meta name="twitter:image" content="photo.png">',
            "html.parser",
        )
        self.assertEqual(find_image_url(soup, "https://example.com/news"), "https://cdn.example.com/images/photo.png")

    def test_data_placeholder_does_not_hide_real_srcset(self):
        soup = BeautifulSoup('<article><img data-src="data:image/png;base64,AAA" srcset="/real.jpg 2x" src="/placeholder.png"></article>', "html.parser")
        self.assertEqual(find_image_url(soup, "https://example.com/news"), "https://example.com/real.jpg")

    def test_formula_protection_and_unicode(self):
        row = dict.fromkeys(COLUMNS, "")
        row["Title"] = '=HYPERLINK("https://example.com")'
        row["Details"] = "日本語 • Türkçe • العربية"
        with tempfile.TemporaryDirectory() as d:
            csv_file = str(Path(d) / "results.csv")
            excel_file = str(Path(d) / "results.xlsx")
            export_rows(csv_file, [row], "CSV")
            with open(csv_file, encoding="utf-8-sig", newline="") as f:
                result = next(csv.DictReader(f))
            self.assertEqual(result["Title"], "'" + row["Title"])
            self.assertEqual(result["Details"], row["Details"])
            export_rows(excel_file, [row], "Excel")
            book = load_workbook(excel_file)
            self.assertEqual(book.active["B2"].data_type, "s")
            self.assertEqual(book.active["B2"].value, row["Title"])
            book.close()


if __name__ == "__main__":
    unittest.main()
