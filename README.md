# URL Shortener

A simple Flask URL shortener with SQLite storage.

## Features

- Shorten long URLs to random 6-character codes
- SQLite database for persistent storage
- Click tracking
- Stats page showing all shortened links
- Dark-themed web UI with copy-to-clipboard

## Quick Start

```bash
pip install -r requirements.txt
python app.py
```

Then open http://localhost:5000

## Files

- `app.py` — Flask application with all routes and database logic
- `templates/index.html` — Main UI for shortening URLs
- `templates/stats.html` — Statistics page showing all links
- `urls.db` — SQLite database (created automatically on first run)
