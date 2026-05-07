#!/usr/bin/env python3
"""
Crawl dev.rootstock.io and create test dataset.

This script fetches live pages from the dev portal and saves them
for comparison with the MCP server results.
"""

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify
from pathlib import Path
import json
from urllib.parse import urlparse

# Sample URLs from different sections
URLS = [
    # Node Operators
    "https://dev.rootstock.io/node-operators/setup/installation/docker/",
    "https://dev.rootstock.io/node-operators/setup/requirements/",
    
    # Smart Contracts
    "https://dev.rootstock.io/developers/smart-contracts/foundry/",
    "https://dev.rootstock.io/developers/smart-contracts/hardhat/",
    
    # Concepts
    "https://dev.rootstock.io/concepts/powpeg/",
    "https://dev.rootstock.io/concepts/rbtc/networks/",
    
    # Dev Tools
    "https://dev.rootstock.io/dev-tools/cross-chain-bridges/",
    "https://dev.rootstock.io/dev-tools/node-rpc/",
    
    # Resources/Guides
    "https://dev.rootstock.io/resources/guides/powpeg-app/overview/",
    "https://dev.rootstock.io/resources/tutorials/rootstock-metamask/",
]

OUTPUT_DIR = Path("/tmp/rootstock-crawl")
OUTPUT_DIR.mkdir(exist_ok=True)

def fetch_page(url: str) -> dict:
    """Fetch a page and convert to markdown."""
    print(f"Fetching: {url}")
    
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; RSK-Docs-MCP/1.0; contact: matiasfleker@gmail.com)"
        }
        resp = requests.get(url, headers=headers, timeout=30)
        resp.raise_for_status()
        
        soup = BeautifulSoup(resp.content, 'html.parser')
        
        # Extract title
        title_tag = soup.find('title')
        title = title_tag.get_text().strip() if title_tag else "Untitled"
        
        # Remove script and style elements
        for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
            tag.decompose()
        
        # Find main content
        main = soup.find('main') or soup.find('article') or soup.find('div', class_='content')
        if main:
            content_html = str(main)
        else:
            content_html = str(soup.body) if soup.body else str(soup)
        
        # Convert to markdown
        content_md = markdownify(content_html, heading_style="ATX")
        
        # Clean up markdown
        content_md = "\n".join([
            line.rstrip() 
            for line in content_md.split('\n') 
            if line.strip()
        ])
        
        return {
            "url": url,
            "title": title,
            "content": content_md,
            "status": "success",
            "content_length": len(content_md)
        }
        
    except Exception as e:
        return {
            "url": url,
            "title": "",
            "content": "",
            "status": "error",
            "error": str(e)
        }

def main():
    results = []
    
    for url in URLS:
        result = fetch_page(url)
        results.append(result)
        
        # Save individual page
        if result["status"] == "success":
            parsed = urlparse(url)
            slug = parsed.path.strip('/').replace('/', '_')
            output_file = OUTPUT_DIR / f"{slug}.md"
            
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(f"# {result['title']}\n\n")
                f.write(f"Source: {url}\n\n")
                f.write(result['content'])
            
            print(f"  ✓ Saved: {output_file.name} ({result['content_length']} chars)")
        else:
            print(f"  ✗ Error: {result['error']}")
    
    # Save summary
    summary_file = OUTPUT_DIR / "crawl_summary.json"
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    
    print(f"\n=== Crawl Summary ===")
    print(f"Total URLs: {len(URLS)}")
    print(f"Successful: {sum(1 for r in results if r['status'] == 'success')}")
    print(f"Failed: {sum(1 for r in results if r['status'] == 'error')}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Summary: {summary_file}")

if __name__ == "__main__":
    main()
