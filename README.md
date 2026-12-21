# News Image Checker

[Türkçe kullanım rehberi](README.tr.md)

A desktop tool for detecting missing, broken, and inaccessible featured images across news websites, blogs, and other content sites — starting from a sitemap.

Built for editors, journalists, publishers, webmasters, and SEO teams. No account or API key required.

## Features

- **Sitemap scanning:** reads XML sitemap indexes, nested sitemaps, and gzip-compressed sitemaps; deduplicates article URLs.
- **Automatic image detection:** checks Open Graph, Twitter Card, image metadata, and article/main image tags. Enter a custom CSS selector to override detection for a specific CMS or theme.
- **Image validation:** downloads and validates image data, including common raster formats and SVG markup; handles relative URLs, common lazy-load attributes, and redirects.
- **Clear results:** Valid, Missing image, Broken image, or Unverified. Filter and sort results, open article/image URLs, or copy them.
- **Responsive desktop UI:** concurrent requests, live results, cancellation that keeps completed results, and locally remembered settings.
- **Export:** CSV (UTF-8 with BOM) and Excel (XLSX) for the currently visible filtered rows.

## Quick start

### Windows portable build

When a Windows build is available, download the ZIP from the [Releases page](https://github.com/ebubekirbastama/news-image-checker/releases). Extract the entire archive, open the extracted folder, and run `NewsImageChecker.exe`. Python is not required for this packaged build. Keep the accompanying files together.

The executable is not digitally signed. Verify the publisher and source before running a downloaded executable; do not disable system security settings.

### Run from source (Windows, macOS, Linux)

Install Python 3.12 and Git, open a terminal, and run:

```bash
git clone https://github.com/ebubekirbastama/news-image-checker.git
cd news-image-checker
python -m venv .venv
```

Activate the virtual environment:

- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- macOS / Linux: `source .venv/bin/activate`

Then install the dependencies and start the application:

```bash
python -m pip install -r app/requirements.txt
python app/launch.py
```

On macOS/Linux, use `python3` instead of `python` if necessary. On Linux, Qt may require your distribution's display and graphics libraries.

## How to scan

1. Enter your website's sitemap URL (for example, `https://example.com/sitemap.xml`).
2. Keep the image selector empty for automatic detection, or enter your site's exact featured-image selector (e.g., `.post-image img` or `article img.featured`).
3. Set the maximum pages, number of concurrent workers, timeout, and per-worker delay. Start with a small page limit and low concurrency.
4. Click **Start scan**. The missing/broken filter is selected initially; choose **All** to see every inspected page.
5. Double-click an article or image URL to open it. Right-click a row to copy a URL or cell.
6. Export the visible results as CSV or Excel.

| Status | Meaning |
| --- | --- |
| Valid | The selected HTTP(S) resource passed image validation. |
| Missing image | No usable HTTP(S) image candidate matched the detection rules. |
| Broken image | The selected URL returned 404/410 or invalid image data. |
| Unverified | The page or image could not be checked reliably (e.g., access denied, timeout, server error). |

## Privacy and responsible use

The desktop application processes results locally. It makes requests to the specified sitemap, discovered URLs, and their selected image resources, including third-party image hosts. It does not send results to a separate analytics or processing service. Local logs and exports may contain URLs.

Only scan sites you own or have authorization to audit. Check the site's crawler policies, robots.txt, and rate limits. The tool does not enforce robots.txt automatically; reduce concurrency or increase delay if a server is under load.

Results are an audit aid, not proof of what every browser displays. Detection checks one candidate per page and does not execute JavaScript or handle every CMS, placeholder, authentication, or image format. Open Graph images can differ from the visually displayed cover. Use a custom selector for more precise results. A Valid SVG means the response parsed as SVG XML, not that every embedded resource rendered.

## Development

```bash
python -m unittest discover -s app/tests -v
```

Run this command from the repository root after installing requirements. The tests use mocked HTTP responses rather than scanning live websites.

```text
news-image-checker/
├── app/
│   ├── app.py           # Qt desktop UI
│   ├── scanner.py       # Asynchronous sitemap and image checks
│   ├── exports.py       # CSV and XLSX export
│   ├── launch.py        # Desktop entry point and diagnostics
│   ├── requirements.txt # Runtime dependencies
│   └── tests/
├── .github/workflows/  # Tests and Windows packaging
├── .gitignore
├── CHANGELOG.md
└── README.md
```

GitHub Actions can run tests and build a portable Windows ZIP. Run the **Build Windows portable app** workflow manually from the Actions tab to obtain an artifact. A suggested version tag such as `v1.0.0` also triggers a build; after checking the artifact, attach it to a GitHub Release yourself.

### Troubleshooting

Local diagnostic logs are stored in:

- Windows: `%LOCALAPPDATA%\NewsImageChecker\desktop.log`
- macOS: `~/Library/Logs/NewsImageChecker/desktop.log`
- Linux: `$XDG_STATE_HOME/news-image-checker/desktop.log` or `~/.local/state/news-image-checker/desktop.log`

If you find an issue, include the app version, operating system, reproduction steps, and sanitized logs. Avoid posting private URLs or credentials.

## Author

[ebubekirbastama](https://github.com/ebubekirbastama)

## Contributing

Suggestions, bug reports, and localization proposals are welcome via GitHub Issues.

The repository owner should choose and add a license before distributing the project for third-party reuse. Dependencies have their own licenses.
