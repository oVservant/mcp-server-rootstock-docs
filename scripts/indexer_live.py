#!/usr/bin/env python3
"""
Create Rootstock documentation index from LIVE crawled data.

This replaces the mock data with real content from dev.rootstock.io
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse

CRAWL_DIR = Path("/tmp/rootstock-crawl")
DB_PATH = Path("/home/ovservant/.hermes/credentials/rootstock-docs-index.db")

def extract_section_from_url(url: str) -> str:
    """Extract section from URL path."""
    parsed = urlparse(url)
    path_parts = parsed.path.strip('/').split('/')
    
    if len(path_parts) >= 2:
        # Map first path segment to section name
        section_map = {
            "node-operators": "Node Operators",
            "developers": "Developers",
            "concepts": "Concepts",
            "dev-tools": "Dev Tools",
            "resources": "Resources",
            "use-cases": "Use Cases",
        }
        return section_map.get(path_parts[0], path_parts[0].replace('-', ' ').title())
    return "General"

def create_slug_from_url(url: str) -> str:
    """Create slug from URL."""
    parsed = urlparse(url)
    return parsed.path.strip('/').rstrip('/')

def init_db():
    """Initialize SQLite database with FTS5."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    # Remove old database
    if DB_PATH.exists():
        DB_PATH.unlink()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Main table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pages (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE,
            title TEXT,
            section TEXT,
            url TEXT,
            content TEXT,
            crawled_at TIMESTAMP
        )
    """)
    
    # FTS5 for full-text search
    cursor.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS pages_fts USING fts5(
            title, content, section,
            content='pages',
            content_rowid='id'
        )
    """)
    
    # Triggers to keep FTS in sync
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS pages_ai AFTER INSERT ON pages BEGIN
            INSERT INTO pages_fts(rowid, title, content, section)
            VALUES (new.id, new.title, new.content, new.section);
        END
    """)
    
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS pages_ad AFTER DELETE ON pages BEGIN
            INSERT INTO pages_fts(pages_fts, rowid, title, content, section)
            VALUES('delete', old.id, old.title, old.content, old.section);
        END
    """)
    
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
            INSERT INTO pages_fts(pages_fts, rowid, title, content, section)
            VALUES('delete', old.id, old.title, old.content, old.section);
            INSERT INTO pages_fts(rowid, title, content, section)
            VALUES (new.id, new.title, new.content, new.section);
        END
    """)
    
    conn.commit()
    return conn

def load_crawled_data() -> list[dict]:
    """Load crawled pages from JSON summary."""
    summary_file = CRAWL_DIR / "crawl_summary.json"
    
    if not summary_file.exists():
        raise FileNotFoundError(f"Crawl summary not found: {summary_file}")
    
    with open(summary_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def index_pages(conn, pages: list[dict]):
    """Index crawled pages into database."""
    cursor = conn.cursor()
    
    indexed = 0
    errors = 0
    
    for page in pages:
        if page.get("status") != "success":
            errors += 1
            continue
        
        try:
            slug = create_slug_from_url(page["url"])
            section = extract_section_from_url(page["url"])
            
            cursor.execute("""
                INSERT OR REPLACE INTO pages (slug, title, section, url, content, crawled_at)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                slug,
                page["title"],
                section,
                page["url"],
                page["content"],
                datetime.now().isoformat()
            ))
            
            indexed += 1
            print(f"  ✓ Indexed: {slug} ({len(page['content'])} chars)")
            
        except Exception as e:
            errors += 1
            print(f"  ✗ Error indexing {page['url']}: {e}")
    
    conn.commit()
    return indexed, errors

def main():
    print("=== Rootstock Documentation Indexer (Live Data) ===\n")
    
    print(f"Loading crawled data from: {CRAWL_DIR}")
    pages = load_crawled_data()
    print(f"Found {len(pages)} pages in crawl summary\n")
    
    print("Initializing database...")
    conn = init_db()
    print(f"Database: {DB_PATH}\n")
    
    print("Indexing pages...")
    indexed, errors = index_pages(conn, pages)
    
    # Print statistics
    cursor = conn.cursor()
    cursor.execute("SELECT section, COUNT(*) FROM pages GROUP BY section")
    sections = cursor.fetchall()
    
    print(f"\n=== Index Complete ===")
    print(f"Total pages indexed: {indexed}")
    print(f"Errors: {errors}")
    print(f"\nBy section:")
    for section, count in sections:
        print(f"  {section}: {count} pages")
    
    cursor.execute("SELECT MAX(crawled_at) FROM pages")
    last_crawl = cursor.fetchone()[0]
    print(f"\nLast crawled: {last_crawl}")
    
    conn.close()
    print(f"\nDatabase saved to: {DB_PATH}")

if __name__ == "__main__":
    main()
