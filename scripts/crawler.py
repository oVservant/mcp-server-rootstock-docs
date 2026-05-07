#!/usr/bin/env python3
"""
Rootstock Documentation Crawler

Fetches and indexes documentation from dev.rootstock.io
"""

import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import re
import json
from pathlib import Path
from datetime import datetime

BASE_URL = "https://dev.rootstock.io"
SITEMAP_URL = "https://dev.rootstock.io/sitemap.xml"
OUTPUT_DIR = Path("/home/ovservant/.hermes/credentials/rootstock-docs-cache")


def fetch_sitemap():
    """Get all documentation URLs from sitemap."""
    print(f"Fetching sitemap: {SITEMAP_URL}")
    
    try:
        resp = requests.get(SITEMAP_URL, headers={
            "User-Agent": "RSK-Docs-MCP/1.0 (contact: matiasfleker@gmail.com)"
        }, timeout=30)
        resp.raise_for_status()
        
        # Parse XML to extract URLs
        urls = re.findall(r'<loc>([^<]+)</loc>', resp.text)
        
        # Filter to only dev.rootstock.io URLs
        urls = [u for u in urls if u.startswith(BASE_URL)]
        
        print(f"  Found {len(urls)} URLs in sitemap")
        return urls
        
    except Exception as e:
        print(f"  ✗ Error fetching sitemap: {e}")
        return []


def fetch_page(url):
    """Fetch a documentation page and extract content."""
    try:
        resp = requests.get(url, headers={
            "User-Agent": "RSK-Docs-MCP/1.0"
        }, timeout=30)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.content, 'html.parser')
        
        # Try common documentation selectors
        content_selectors = [
            'article',
            '.doc-content',
            '.markdown-body',
            '[role="main"]',
            '.theme-doc-markdown',
            'main',
            '.content'
        ]
        
        content_elem = None
        for selector in content_selectors:
            content_elem = soup.select_one(selector)
            if content_elem:
                break
        
        if not content_elem:
            # Fallback: get body content
            content_elem = soup.find('body')
        
        if not content_elem:
            return None
        
        # Extract title
        title_elem = soup.find('h1') or soup.find('title')
        title = title_elem.get_text(strip=True) if title_elem else urlparse(url).path
        
        # Extract breadcrumbs if available
        breadcrumbs = []
        breadcrumb_elem = soup.select_one('.breadcrumb') or soup.select_one('.breadcrumbs')
        if breadcrumb_elem:
            breadcrumbs = [el.get_text(strip=True) for el in breadcrumb_elem.select('li, a')]
        
        # Convert content to markdown (simplified)
        content = html_to_markdown(str(content_elem))
        
        # Determine section from URL or breadcrumbs
        section = breadcrumbs[0] if breadcrumbs else "unknown"
        if "/node-operators/" in url:
            section = "Node Operators"
        elif "/smart-contracts/" in url:
            section = "Smart Contracts"
        elif "/api/" in url:
            section = "API Reference"
        elif "/bridges/" in url:
            section = "Bridges"
        elif "/rsk-infrastructure/" in url:
            section = "RSK Infrastructure"
        
        return {
            "url": url,
            "slug": url.replace(BASE_URL, "").strip("/"),
            "title": title,
            "section": section,
            "breadcrumbs": breadcrumbs,
            "content": content,
            "fetched_at": datetime.now().isoformat()
        }
        
    except Exception as e:
        print(f"  ✗ Error fetching {url}: {e}")
        return None


def html_to_markdown(html):
    """Simple HTML to markdown conversion."""
    # This is a simplified converter
    # For production, use a library like 'markdownify'
    
    text = html
    
    # Headers
    text = re.sub(r'<h1[^>]*>(.*?)</h1>', r'# \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<h2[^>]*>(.*?)</h2>', r'## \1\n', text, flags=re.DOTALL)
    text = re.sub(r'<h3[^>]*>(.*?)</h3>', r'### \1\n', text, flags=re.DOTALL)
    
    # Code blocks
    text = re.sub(r'<pre[^>]*>(.*?)</pre>', r'```\n\1\n```\n', text, flags=re.DOTALL)
    text = re.sub(r'<code[^>]*>(.*?)</code>', r'`\1`', text, flags=re.DOTALL)
    
    # Links
    text = re.sub(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r'[\2](\1)', text)
    
    # Bold and italic
    text = re.sub(r'<strong[^>]*>(.*?)</strong>', r'**\1**', text, flags=re.DOTALL)
    text = re.sub(r'<b[^>]*>(.*?)</b>', r'**\1**', text, flags=re.DOTALL)
    text = re.sub(r'<em[^>]*>(.*?)</em>', r'*\1*', text, flags=re.DOTALL)
    
    # Lists
    text = re.sub(r'<li[^>]*>(.*?)</li>', r'- \1\n', text, flags=re.DOTALL)
    
    # Remove remaining HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Clean up whitespace
    text = re.sub(r'\n\s*\n', '\n\n', text)
    text = text.strip()
    
    return text


def crawl_all():
    """Crawl all documentation pages."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    urls = fetch_sitemap()
    if not urls:
        print("No URLs found, exiting")
        return []
    
    pages = []
    for i, url in enumerate(urls, 1):
        print(f"[{i}/{len(urls)}] Fetching: {url}")
        page = fetch_page(url)
        if page:
            pages.append(page)
            
            # Save individual cache file
            cache_file = OUTPUT_DIR / f"{page['slug'].replace('/', '_')}.json"
            cache_file.parent.mkdir(parents=True, exist_ok=True)
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(page, f, indent=2, ensure_ascii=False)
    
    print(f"\nCrawling complete:")
    print(f"  Fetched: {len(pages)} pages")
    print(f"  Cache directory: {OUTPUT_DIR}")
    
    return pages


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--single":
        # Crawl single URL
        if len(sys.argv) > 2:
            url = sys.argv[2]
            print(f"Fetching single page: {url}")
            page = fetch_page(url)
            if page:
                print(json.dumps(page, indent=2, ensure_ascii=False)[:2000])
        else:
            print("Usage: crawler.py --single <url>")
    else:
        # Crawl all
        pages = crawl_all()
