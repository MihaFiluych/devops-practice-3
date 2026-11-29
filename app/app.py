import os
import time
from contextlib import contextmanager
from typing import Any

import psycopg2
from flask import Flask, jsonify
from psycopg2.extras import RealDictCursor

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("APP_SECRET", "development-only")


def connect_db():
    """Connect to PostgreSQL; retry briefly while the database starts."""
    last_error = None
    for _ in range(10):
        try:
            return psycopg2.connect(
                host=os.environ.get("DB_HOST", "db"),
                port=int(os.environ.get("DB_PORT", "5432")),
                dbname=os.environ["DB_NAME"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"],
                connect_timeout=3,
            )
        except psycopg2.OperationalError as exc:
            last_error = exc
            time.sleep(1)
    raise last_error or RuntimeError("Could not connect to database")


@contextmanager
def db_connection():
    conn = connect_db()
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def fetch_items() -> list[dict[str, Any]]:
    with db_connection() as conn:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute("SELECT id, name, description FROM items ORDER BY id")
            return [dict(row) for row in cur.fetchall()]


@app.get("/health")
def health():
    try:
        with db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
                cur.fetchone()
        return jsonify(status="healthy", database="connected"), 200
    except Exception:
        # Do not expose connection details or credentials in an HTTP response.
        return jsonify(status="unhealthy", database="unavailable"), 503


@app.get("/api/items")
def api_items():
    try:
        return jsonify(items=fetch_items())
    except Exception:
        return jsonify(error="database_unavailable"), 503


@app.get("/api/items/count")
def api_item_count():
    try:
        with db_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT COUNT(*) FROM items")
                count = cur.fetchone()[0]
        return jsonify(count=count)
    except Exception:
        return jsonify(error="database_unavailable"), 503


@app.get("/")
def index():
    try:
        items = fetch_items()
    except Exception:
        return "<h1>Database unavailable</h1>", 503

    rows = "".join(
        f"<li><strong>{item['name']}</strong> — {item['description']}</li>"
        for item in items
    )
    # The data-item-count attribute lets CI compare the rendered web page
    # with the actual PostgreSQL row count without relying only on the API.
    html = f"""<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><title>DevOps Practice 3</title>
<style>body{{font:16px sans-serif;max-width:760px;margin:40px auto;padding:0 16px;}}
li{{margin:12px 0}} .count{{font-weight:bold}}</style></head>
<body><h1>Учебное приложение DevOps</h1>
<p>Записей в базе данных: <span class="count" id="item-count">{len(items)}</span></p>
<main data-item-count="{len(items)}"><h2>Элементы</h2><ul>{rows}</ul></main>
<p><a href="/api/items">JSON API</a> · <a href="/health">Health check</a></p>
</body></html>"""
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}
