# News Image Checker

<p align="center">
  <strong>Audit featured images across news websites, blogs, and content platforms — starting from XML sitemaps.</strong>
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img alt="PySide6" src="https://img.shields.io/badge/UI-PySide6-41CD52?style=for-the-badge&logo=qt&logoColor=white">
  <img alt="Async HTTP" src="https://img.shields.io/badge/HTTP-httpx%20%2F%20asyncio-2563EB?style=for-the-badge">
  <img alt="License" src="https://img.shields.io/badge/License-MIT-green?style=for-the-badge">
</p>

[🇹🇷 Türkçe kullanım rehberi](README.tr.md) · [Releases](https://github.com/ebubekirbastama/news-image-checker/releases) · [Report an issue](https://github.com/ebubekirbastama/news-image-checker/issues)

## Overview

**News Image Checker** is a cross-platform desktop application for finding missing, broken, and inaccessible featured images on websites. It discovers article URLs from XML sitemaps, inspects each page's image metadata and HTML, validates the selected image resource, and presents the results in a filterable desktop table.

It is designed for editors, journalists, publishers, webmasters, and SEO teams. Scanning and result processing take place locally; no account or API key is required.

## Technology stack

| Technology | Role |
| --- | --- |
| **Python 3.12+** | Application language |
| **PySide6 / Qt** | Native desktop interface |
| **asyncio** | Concurrent scan orchestration and cancellation |
| **httpx** | Asynchronous HTTP requests, redirects, timeouts |
| **Beautiful Soup 4** | HTML parsing and image metadata extraction |
| **SoupSieve** | CSS selector validation and matching |
| **Pillow** | Raster image validation |
| **ElementTree** | XML sitemap and SVG parsing |
| **openpyxl** | XLSX export |
| **csv** | UTF-8 CSV export |

## Features

- **Sitemap discovery:** supports XML sitemap indexes, nested sitemap files, URL sets, and gzip-compressed sitemap content.
- **URL deduplication:** avoids scanning the same sitemap or article URL repeatedly.
- **Automatic featured-image detection:** checks Open Graph, Twitter Card, `image_src`, schema image metadata, and article/main image elements.
- **Custom CSS selector:** override automatic detection for a particular CMS or theme (for example, `.post-image img`).
- **Lazy-load support:** reads common attributes such as `data-src`, `data-lazy-src`, `data-original`, `data-srcset`, and `srcset`.
- **Image validation:** checks downloaded raster image data and SVG XML responses.
- **Four result states:** `Valid`, `Missing image`, `Broken image`, and `Unverified`.
- **Live desktop results:** concurrent workers, progress indicators, counters, sorting, and status filters.
- **Safe cancellation:** stops active work while retaining rows that have already completed.
- **Exports:** CSV (UTF-8 with BOM) and Excel (XLSX) for the currently visible filtered rows.
- **Local preferences:** remembers scan settings using Qt settings storage.
- **Diagnostics:** writes local startup and application error logs.

## Project structure

```text
news-image-checker/
├── app/
│   ├── app.py              # PySide6 desktop UI, models, scan/export threads
│   ├── scanner.py          # Async sitemap crawler and image validation
│   ├── exports.py          # CSV/XLSX export helpers
│   ├── launch.py           # Entry point and local diagnostic logging
│   ├── requirements.txt    # Python runtime dependencies
│   └── tests/
│       ├── test_app.py     # Scanner and export behavior tests
│       └── test_ui.py      # Desktop UI tests
├── .gitignore
├── CHANGELOG.md
├── LICENSE
├── README.md
└── README.tr.md
```

## Requirements

- Python **3.12 or newer**
- Windows, macOS, or Linux
- Internet access to the sitemap, article pages, and image hosts being audited
- A graphical desktop session to run the PySide6 interface

On Linux, the Qt platform may require distribution-specific display and graphics libraries.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/ebubekirbastama/news-image-checker.git
cd news-image-checker
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\\Scripts\\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r app/requirements.txt
```

### 4. Launch the application

```bash
python app/launch.py
```

On macOS/Linux, use `python3` instead of `python` if that is how Python 3.12 is installed.

### Windows portable package

If a portable Windows build is published, download its ZIP from the [Releases page](https://github.com/ebubekirbastama/news-image-checker/releases), extract the **entire** archive, and run `NewsImageChecker.exe`. Keep the accompanying files together. Python is not required for the packaged build.

The executable is not digitally signed. Verify the source and publisher before running downloaded binaries; do not disable Windows security controls to run them.

## How to use

1. Start the application with `python app/launch.py`.
2. Enter the full URL of a sitemap, such as `https://example.com/sitemap.xml`.
3. Leave **Image selector** empty for automatic detection, or enter a CSS selector specific to the site's featured image.
4. Configure the maximum page count, concurrent workers, request delay, and timeout.
5. Start with a small page limit and conservative concurrency when auditing an unfamiliar site.
6. Select **Start scan**. Results appear as pages are checked.
7. Use the status filter to view missing/broken images, unverified pages, valid images, or all results.
8. Double-click an article or image URL to open it. Right-click a row for URL and cell copy/open actions.
9. Export the currently visible filtered rows with **Export CSV** or **Export Excel**.

### Scan settings

| Setting | Description |
| --- | --- |
| Sitemap URL | Starting XML sitemap or sitemap index |
| Concurrent workers | Number of page workers; the UI allows 1–50 |
| Request delay | Delay applied before each HTTP request |
| Request timeout | Maximum wait for an HTTP response |
| Maximum pages | Maximum number of article URLs; `0` means unlimited |
| Image selector | Optional CSS selector that replaces the automatic selector list |

### Result statuses

| Status | Meaning |
| --- | --- |
| **Valid** | The selected HTTP(S) resource passed raster-image or SVG validation. |
| **Missing image** | No usable HTTP(S) image candidate matched the detection rules. |
| **Broken image** | The image endpoint returned 404/410 or the response did not contain valid image data. |
| **Unverified** | The page or image could not be checked reliably, for example due to access denial, timeout, or a server error. |

## How it works

```text
Sitemap URL
    |
    v
Read XML / gzip sitemap
    |
    +--> Follow nested sitemap indexes
    |
    v
Collect and deduplicate article URLs
    |
    v
Fetch article HTML (async workers)
    |
    v
Find image candidate
(Open Graph / Twitter / HTML / custom CSS)
    |
    v
Download and validate image
(raster data / SVG XML)
    |
    v
Classify result and stream it to the UI
    |
    +--> Filter / sort / open URLs
    |
    +--> Export visible rows to CSV or XLSX
```

The scanner is separated from the desktop UI, allowing its asynchronous logic to be tested with mocked HTTP transports. Repeated references to the same image URL share a validation task during a scan.

## Development and tests

Install the application dependencies, then run the test suite from the repository root:

```bash
python -m unittest discover -s app/tests -v
```

The tests use controlled/mock HTTP responses and local fixtures; they are intended to validate application behavior without crawling live websites.

## Logs and troubleshooting

The application writes diagnostic logs locally:

| Platform | Log location |
| --- | --- |
| Windows | `%LOCALAPPDATA%\\NewsImageChecker\\desktop.log` |
| macOS | `~/Library/Logs/NewsImageChecker/desktop.log` |
| Linux | `$XDG_STATE_HOME/news-image-checker/desktop.log` or `~/.local/state/news-image-checker/desktop.log` |

If reporting a problem, include the application version, operating system, reproduction steps, and sanitized logs. Remove private URLs, tokens, credentials, and other sensitive information before sharing.

## Limitations

- The application does **not** execute JavaScript. Images inserted only after client-side rendering may not be detected.
- It selects one image candidate per article; it is not a full visual comparison tool.
- Open Graph metadata may differ from the image actually displayed by a site's theme.
- Authentication-protected pages, anti-bot systems, unusual CMS markup, placeholders, and uncommon image formats may produce **Unverified** or inaccurate results.
- The scanner does not automatically enforce `robots.txt`. The operator must review site policies and configure request rate/concurrency responsibly.
- A `Valid` SVG result means the response parsed as SVG XML; it does not guarantee that external resources embedded in the SVG will render.
- Network errors and remote server behavior can affect results. Treat the report as an audit aid, not absolute proof of what every browser displays.

## Security and responsible use

- Scan only websites you own or have explicit permission to audit.
- Review the target site's terms, crawler policies, and `robots.txt` before scanning.
- Start with low concurrency and a reasonable delay. Stop the scan if the target service shows signs of load or rate limiting.
- The application sends requests to the sitemap, discovered article URLs, and selected image URLs. These may include third-party image hosts.
- Results are processed locally; local logs and exported files may contain article and image URLs. Store and share them appropriately.
- Do not include private URLs, authentication data, or personal information in issue reports.

## Modernization roadmap

Potential areas for future improvement:

- Optional JavaScript-rendered page inspection for sites that require it
- More CMS-specific image extraction profiles
- Additional image format and content-type validation
- Configurable per-domain rate limits and robots.txt support
- Retry policies and clearer network failure categorization
- Scan profiles and resumable scan sessions
- More export formats and summary reports
- Expanded automated tests and release automation

These are proposals, not claims about currently implemented features.

## License

This project is distributed under the **MIT License**. See the [LICENSE](LICENSE) file for the complete terms.

## Author

**Ebubekir Bastama**  
GitHub: [@ebubekirbastama](https://github.com/ebubekirbastama)

## Contributing

Bug reports, feature suggestions, and localization contributions are welcome through [GitHub Issues](https://github.com/ebubekirbastama/news-image-checker/issues). Please include clear reproduction steps and remove sensitive information from logs and examples.
