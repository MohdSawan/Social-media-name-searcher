# ss.py — Simple Social Profile Checker

ss.py is a small command-line Python tool that checks common social media profile URL patterns for a given username and reports which pages appear to exist. It uses simple HTTP checks and parses page titles for extra confidence — no API keys required.

## Features
- Check common platforms (Twitter, Instagram, GitHub, Reddit, LinkedIn, TikTok).
- Interactive fallback prompt if you run the script without a username.
- Outputs simple JSON with per-platform results and a confidence heuristic.
- Lightweight: uses requests + BeautifulSoup.

## Requirements
- Python 3.7+
- pip packages:
  - requests
  - beautifulsoup4

Install dependencies:
```bash
pip install requests beautifulsoup4
```

## Installation
1. Save `ss.py` and this `README.md` in the same folder.
2. Install dependencies as shown above.

## Usage
Basic (provide username on the command line):
```bash
python ss.py luna_sun42
```

Interactive (prompted):
```bash
python ss.py
# then type username (for example: luna_sun42) when prompted
```

Example output (truncated):
```json
{
  "username": "luna_sun42",
  "checked_at": "2026-06-14T12:34:56Z",
  "results": {
    "twitter": [
      {
        "url": "https://twitter.com/luna_sun42",
        "ok": false,
        "status": 404,
        "final_url": "https://twitter.com/luna_sun42",
        "title": null,
        "confidence": 0.0
      }
    ],
    "github": [
      {
        "url": "https://github.com/luna_sun42",
        "ok": true,
        "status": 200,
        "final_url": "https://github.com/luna_sun42",
        "title": "luna_sun42 (GitHub)",
        "confidence": 0.9
      }
    ]
  }
}
```

## Notes & Limitations
- This tool only attempts common public profile URL patterns. It will miss accounts that:
  - Use a different handle on a platform
  - Are private, removed, blocked, or require special routing
- Some sites block automated requests (403) or use JavaScript-heavy pages that this simple checker may not interpret correctly.
- Respect target sites' terms of service and rate limits. If you plan to run many checks, add delays, backoff, or use official APIs.

## Extending the tool
- Add more platforms or alternative URL patterns in the `PLATFORMS` dictionary inside `ss.py`.
- Integrate a search API (Bing, SerpAPI) to find profile pages by name/display name rather than strict username patterns.
- Add an `--output` flag to save results to a file (if you want I can add this).

## Make a Windows executable (optional)
1. Install PyInstaller:
```bash
pip install pyinstaller
```
2. Build:
```bash
pyinstaller --onefile ss.py
```
3. Move the generated exe from `dist/` to a folder on your PATH or rename it.

## License
MIT — feel free to modify and reuse.

## Contact / Next steps
If you want, I can:
- Add an `--output` option to save JSON to disk,
- Expand the platform list,
- Add better heuristics for confidence,
- Or create a small GUI/web wrapper.
