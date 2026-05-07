#!/usr/bin/env python3
"""
Comprehensive test of Rootstock MCP server with LIVE data.

Compares MCP server results with actual crawled content.
"""

import sys
sys.path.insert(0, "/home/ovservant/.hermes/skills/mcp/mcp-server-rootstock-docs")

from server import (
    search_docs,
    get_page,
    get_rskip,
    list_sections,
    check_contradictions,
    get_doc_status
)
import json

def test_search_docs():
    """Test search functionality with live data."""
    print("=== Testing search_docs ===\n")
    
    test_queries = [
        ("Docker", "node-operators/setup/installation/docker"),
        ("PowPeg", "concepts/powpeg"),
        ("Foundry", "developers/smart-contracts/foundry"),
        ("Metamask", "resources/tutorials/rootstock-metamask"),
        ("cross-chain", "dev-tools/cross-chain-bridges"),
    ]
    
    all_passed = True
    
    for query, expected_slug in test_queries:
        results = search_docs(query, limit=5)
        
        if not results:
            print(f"  ✗ Query '{query}': No results found")
            all_passed = False
            continue
        
        # Check if expected page is in results
        found = any(expected_slug in r.get("slug", "") for r in results)
        
        if found:
            print(f"  ✓ Query '{query}': Found expected page")
            print(f"    Top result: {results[0]['title']}")
        else:
            print(f"  ⚠ Query '{query}': Expected page not in top results")
            print(f"    Results: {[r['slug'] for r in results[:3]]}")
    
    print()
    return all_passed

def test_get_page():
    """Test page retrieval with live data."""
    print("=== Testing get_page ===\n")
    
    test_slugs = [
        "node-operators/setup/installation/docker",
        "concepts/powpeg",
        "developers/smart-contracts/foundry",
    ]
    
    all_passed = True
    
    for slug in test_slugs:
        page = get_page(slug)
        
        if "error" in page:
            print(f"  ✗ Slug '{slug}': {page['error']}")
            all_passed = False
            continue
        
        # Validate content
        checks = {
            "Has title": "title" in page and len(page["title"]) > 0,
            "Has content": "content" in page and len(page["content"]) > 100,
            "Has section": "section" in page,
            "Has URL": "url" in page and "rootstock.io" in page["url"],
        }
        
        passed = all(checks.values())
        status = "✓" if passed else "✗"
        print(f"  {status} Slug '{slug}':")
        
        for check, result in checks.items():
            check_status = "✓" if result else "✗"
            print(f"    {check_status} {check}")
        
        if passed:
            print(f"    Content length: {len(page['content'])} chars")
        
        print()
        all_passed = all_passed and passed
    
    return all_passed

def test_list_sections():
    """Test section listing."""
    print("=== Testing list_sections ===\n")
    
    sections = list_sections()
    
    if "error" in sections:
        print(f"  ✗ Error: {sections['error']}")
        return False
    
    print(f"  ✓ Found {len(sections)} sections:")
    
    expected_sections = ["Node Operators", "Developers", "Concepts", "Dev Tools", "Resources"]
    found_sections = [s["name"] for s in sections]
    
    for section in sections:
        print(f"    {section['name']}: {section['page_count']} pages")
    
    # Check if expected sections are present
    missing = [s for s in expected_sections if s not in found_sections]
    
    if missing:
        print(f"\n  ⚠ Missing sections: {missing}")
        return False
    
    print("\n  ✓ All expected sections present")
    return True

def test_contradiction_detection():
    """Test contradiction detection on live content."""
    print("=== Testing check_contradictions ===\n")
    
    # Test on PowPeg page (should have good content)
    result = check_contradictions("concepts/powpeg")
    
    # Result is a list of contradictions
    if isinstance(result, list) and len(result) > 0 and "error" in result[0]:
        print(f"  ✗ Error: {result[0]['error']}")
        return False
    
    if not result:
        print(f"  ✓ No contradictions found in PowPeg page")
    else:
        print(f"  ✓ Found {len(result)} potential issues:")
        for issue in result:
            print(f"    - [{issue.get('severity', 'unknown')}] {issue.get('type', 'unknown')}: {issue.get('description', '')[:100]}")
    
    print()
    return True

def test_get_doc_status():
    """Test documentation status."""
    print("=== Testing get_doc_status ===\n")
    
    status = get_doc_status()
    
    if "error" in status:
        print(f"  ✗ Error: {status['error']}")
        return False
    
    print(f"  ✓ Total pages: {status.get('total_pages', 0)}")
    print(f"  ✓ Last crawled: {status.get('last_crawled', 'Unknown')}")
    
    if "sections" in status:
        print(f"  ✓ Sections:")
        for section, count in status["sections"].items():
            print(f"    {section}: {count} pages")
    
    print()
    return True

def compare_with_crawl():
    """Compare MCP results with original crawl data."""
    print("=== Comparing MCP vs Crawl Data ===\n")
    
    # Load crawl data
    with open("/tmp/rootstock-crawl/crawl_summary.json", 'r') as f:
        crawl_data = json.load(f)
    
    crawl_urls = {page["url"] for page in crawl_data if page.get("status") == "success"}
    
    # Get all pages from MCP
    all_results = search_docs("", limit=100)
    mcp_slugs = {r["slug"] for r in all_results}
    
    # Convert URLs to slugs for comparison
    from urllib.parse import urlparse
    crawl_slugs = {urlparse(url).path.strip('/').rstrip('/') for url in crawl_urls}
    
    print(f"  Crawl data: {len(crawl_slugs)} pages")
    print(f"  MCP index: {len(mcp_slugs)} pages")
    
    missing_in_mcp = crawl_slugs - mcp_slugs
    extra_in_mcp = mcp_slugs - crawl_slugs
    
    if missing_in_mcp:
        print(f"\n  ⚠ Pages in crawl but not in MCP:")
        for slug in missing_in_mcp:
            print(f"    - {slug}")
    
    if extra_in_mcp:
        print(f"\n  ⚠ Pages in MCP but not in crawl:")
        for slug in extra_in_mcp:
            print(f"    - {slug}")
    
    if not missing_in_mcp and not extra_in_mcp:
        print(f"\n  ✓ Perfect match! All {len(crawl_slugs)} pages indexed correctly")
        return True
    
    return len(missing_in_mcp) == 0  # Pass if all crawled pages are in MCP

def main():
    print("=" * 60)
    print("Rootstock MCP Server - Live Data Validation")
    print("=" * 60)
    print()
    
    tests = [
        ("Search", test_search_docs),
        ("Get Page", test_get_page),
        ("List Sections", test_list_sections),
        ("Contradiction Detection", test_contradiction_detection),
        ("Doc Status", test_get_doc_status),
        ("Crawl Comparison", compare_with_crawl),
    ]
    
    results = {}
    
    for name, test_func in tests:
        try:
            results[name] = test_func()
        except Exception as e:
            print(f"  ✗ {name} crashed: {e}\n")
            results[name] = False
    
    # Summary
    print("=" * 60)
    print("Test Summary")
    print("=" * 60)
    
    passed = sum(1 for r in results.values() if r)
    total = len(results)
    
    for name, result in results.items():
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n✅ All tests passed! MCP server ready for production.")
        return 0
    else:
        print(f"\n⚠ {total - passed} test(s) failed. Review issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
