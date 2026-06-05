"""
Flask URL Shortener with SQLite storage.
Generates random 6-character short codes and provides a simple web UI.
"""

import sqlite3
import random
import string
from urllib.parse import urlparse

from flask import Flask, request, redirect, render_template, url_for

app = Flask(__name__)
DATABASE = "urls.db"
SHORT_CODE_LENGTH = 6


def get_db():
    """Get a database connection with row_factory enabled."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Create the urls table if it doesn't exist."""
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT UNIQUE NOT NULL,
                original_url TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                clicks INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_short_code ON urls(short_code)"
        )


def generate_short_code():
    """Generate a random short code (alphanumeric, case-sensitive)."""
    chars = string.ascii_letters + string.digits
    return "".join(random.choices(chars, k=SHORT_CODE_LENGTH))


def is_valid_url(url: str) -> bool:
    """Basic URL validation — must have scheme and netloc."""
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        original_url = request.form.get("url", "").strip()

        # Normalize: prepend https:// if no scheme provided
        if original_url and "://" not in original_url:
            original_url = "https://" + original_url

        if not original_url or not is_valid_url(original_url):
            error = "Please enter a valid URL (e.g., https://example.com)"
            return render_template("index.html", error=error)

        with get_db() as conn:
            # Check if URL already exists
            row = conn.execute(
                "SELECT short_code FROM urls WHERE original_url = ?",
                (original_url,),
            ).fetchone()

            if row:
                short_code = row["short_code"]
            else:
                # Generate a unique short code
                for _ in range(10):  # Retry up to 10 times on collision
                    short_code = generate_short_code()
                    existing = conn.execute(
                        "SELECT id FROM urls WHERE short_code = ?",
                        (short_code,),
                    ).fetchone()
                    if not existing:
                        break
                else:
                    return render_template(
                        "index.html",
                        error="Could not generate a unique short code. Please try again.",
                    )

                conn.execute(
                    "INSERT INTO urls (short_code, original_url) VALUES (?, ?)",
                    (short_code, original_url),
                )

        short_url = url_for("redirect_to_url", short_code=short_code, _external=True)
        return render_template("index.html", short_url=short_url, short_code=short_code)

    return render_template("index.html")


@app.route("/<short_code>")
def redirect_to_url(short_code):
    """Redirect a short code to its original URL."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT original_url FROM urls WHERE short_code = ?",
            (short_code,),
        ).fetchone()

        if row is None:
            return render_template("index.html", error="Short link not found."), 404

        # Increment click counter
        conn.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE short_code = ?",
            (short_code,),
        )

        return redirect(row["original_url"], code=302)


@app.route("/stats")
def stats():
    """Display statistics for all shortened URLs."""
    with get_db() as conn:
        rows = conn.execute(
            "SELECT short_code, original_url, created_at, clicks FROM urls ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return render_template("stats.html", urls=rows)


if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", port=5000, debug=True)
