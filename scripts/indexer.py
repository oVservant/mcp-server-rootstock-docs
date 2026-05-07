#!/usr/bin/env python3
"""
Rootstock Documentation Indexer

Creates a searchable SQLite index of crawled Rootstock documentation.
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime
import re

CACHE_DIR = Path("/home/ovservant/.hermes/credentials/rootstock-docs-cache")
DB_PATH = Path("/home/ovservant/.hermes/credentials/rootstock-docs-index.db")


def init_db():
    """Initialize SQLite database with FTS5 full-text search."""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Main pages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pages (
            id INTEGER PRIMARY KEY,
            slug TEXT UNIQUE,
            url TEXT,
            title TEXT,
            section TEXT,
            content TEXT,
            fetched_at TIMESTAMP,
            indexed_at TIMESTAMP
        )
    """)
    
    # FTS5 virtual table for full-text search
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
            DELETE FROM pages_fts WHERE rowid=old.id;
        END
    """)
    
    cursor.execute("""
        CREATE TRIGGER IF NOT EXISTS pages_au AFTER UPDATE ON pages BEGIN
            DELETE FROM pages_fts WHERE rowid=old.id;
            INSERT INTO pages_fts(rowid, title, content, section)
            VALUES (new.id, new.title, new.content, new.section);
        END
    """)
    
    conn.commit()
    return conn


def index_docs():
    """Index all cached documentation pages."""
    print(f"Indexing Rootstock docs from: {CACHE_DIR}")
    
    conn = init_db()
    cursor = conn.cursor()
    
    # Clear existing index
    cursor.execute("DELETE FROM pages")
    
    indexed_count = 0
    error_count = 0
    
    for json_file in CACHE_DIR.rglob("*.json"):
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                page = json.load(f)
            
            # Insert into database
            cursor.execute("""
                INSERT OR REPLACE INTO pages 
                (slug, url, title, section, content, fetched_at, indexed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                page.get('slug', ''),
                page.get('url', ''),
                page.get('title', ''),
                page.get('section', 'unknown'),
                page.get('content', ''),
                page.get('fetched_at', ''),
                datetime.now().isoformat()
            ))
            
            indexed_count += 1
            print(f"  ✓ {page.get('slug', 'unknown')}")
            
        except Exception as e:
            error_count += 1
            print(f"  ✗ {json_file.name}: {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\nIndexing complete:")
    print(f"  Indexed: {indexed_count} pages")
    print(f"  Errors: {error_count}")
    print(f"  Database: {DB_PATH}")


def search(query: str, limit: int = 10):
    """Search the index."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT p.slug, p.title, p.section, p.url,
               bm25(pages_fts) as rank
        FROM pages_fts
        JOIN pages p ON pages_fts.rowid = p.id
        WHERE pages_fts MATCH ?
        ORDER BY rank
        LIMIT ?
    """, (query, limit))
    
    results = []
    for row in cursor.fetchall():
        results.append({
            "slug": row[0],
            "title": row[1],
            "section": row[2],
            "url": row[3],
            "relevance_score": -row[4]
        })
    
    conn.close()
    return results


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # Search mode
        query = " ".join(sys.argv[1:])
        print(f"Searching for: {query}")
        results = search(query)
        for r in results:
            print(f"  {r['title']} ({r['section']})")
            print(f"    URL: {r['url']}")
    else:
        # Index mode
        index_docs()
