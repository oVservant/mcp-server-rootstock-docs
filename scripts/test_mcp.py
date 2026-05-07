#!/usr/bin/env python3
"""Test script for Rootstock Docs MCP server."""

import sys
sys.path.insert(0, "/home/ovservant/.hermes/skills/mcp/mcp-server-rootstock-docs")

from server import (
    search_docs,
    get_page,
    get_rskip,
    list_sections,
    check_contradictions,
    get_node_setup_guide,
    get_doc_status
)

def test_search():
    print("=== Testing search_docs ===")
    results = search_docs("Docker installation", limit=3)
    for r in results:
        print(f"  ✓ {r['title']} ({r['section']})")
        print(f"    URL: {r['url']}")
    print()

def test_get_page():
    print("=== Testing get_page ===")
    page = get_page("node-operators/setup/installation/docker")
    if "error" in page:
        print(f"  ✗ Error: {page['error']}")
    else:
        print(f"  ✓ Title: {page['title']}")
        print(f"  ✓ Section: {page['section']}")
        print(f"  ✓ Content length: {len(page['content'])} chars")
        print(f"  ✓ First 200 chars: {page['content'][:200]}...")
    print()

def test_rskip():
    print("=== Testing get_rskip ===")
    rskip = get_rskip(9)
    if "error" in rskip:
        print(f"  ✗ Error: {rskip['error']}")
    else:
        print(f"  ✓ Found: {rskip['title']}")
    print()

def test_sections():
    print("=== Testing list_sections ===")
    sections = list_sections()
    for s in sections:
        print(f"  ✓ {s['section']}: {s['page_count']} pages")
    print()

def test_contradictions():
    print("=== Testing check_contradictions ===")
    contradictions = check_contradictions("smart-contracts/overview")
    if contradictions:
        for c in contradictions:
            print(f"  ⚠️  [{c['severity'].upper()}] {c['type']}")
            print(f"      {c['description']}")
            if 'recommendation' in c:
                print(f"      → {c['recommendation']}")
    else:
        print("  ✓ No contradictions found")
    print()

def test_node_setup():
    print("=== Testing get_node_setup_guide ===")
    guide = get_node_setup_guide("mainnet")
    if "error" in guide:
        print(f"  ✗ Error: {guide['error']}")
    else:
        print(f"  ✓ Found {len(guide['pages'])} relevant pages")
        print(f"  ✓ Prerequisites: {len(guide['prerequisites'])} items")
        for prereq in guide['prerequisites'][:3]:
            print(f"    - {prereq[:80]}")
    print()

def test_status():
    print("=== Testing get_doc_status ===")
    status = get_doc_status()
    if "error" in status:
        print(f"  ✗ Error: {status['error']}")
    else:
        print(f"  ✓ Total pages: {status['total_pages']}")
        print(f"  ✓ Last crawled: {status['last_crawled']}")
        for section, count in status['sections'].items():
            print(f"  ✓ {section}: {count} pages")
    print()

if __name__ == "__main__":
    test_search()
    test_get_page()
    test_rskip()
    test_sections()
    test_contradictions()
    test_node_setup()
    test_status()
    print("✅ All Rootstock MCP tests completed!")
