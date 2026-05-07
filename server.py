#!/usr/bin/env python3
"""
MCP Server: Rootstock Developer Documentation

Exposes dev.rootstock.io documentation as queryable tools for AI agents.
"""

import os
import sqlite3
from pathlib import Path
from mcp.server.fastmcp import FastMCP

# Configuration
DB_PATH = Path(os.environ.get(
    "RSK_DOCS_INDEX_PATH",
    "/home/ovservant/.hermes/credentials/rootstock-docs-index.db"
))

# Initialize MCP server
mcp = FastMCP("rootstock-docs")


def _get_db_connection():
    """Get database connection."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Rootstock docs index not found: {DB_PATH}\n"
            "Run: python scripts/crawler.py && python scripts/indexer.py"
        )
    return sqlite3.connect(DB_PATH)


@mcp.tool()
def search_docs(query: str, limit: int = 10) -> list[dict]:
    """Search Rootstock documentation for relevant content.
    
    Args:
        query: Search query (e.g., "JSON-RPC authentication", "RSKIP-9", "Docker node setup")
        limit: Maximum results to return (default: 10)
    
    Returns:
        List of matching pages with relevance scores
    """
    try:
        conn = _get_db_connection()
    except FileNotFoundError as e:
        return [{"error": str(e)}]
    
    cursor = conn.cursor()
    
    # Handle empty query - return all pages
    if not query or not query.strip():
        cursor.execute("""
            SELECT slug, title, section, url
            FROM pages
            ORDER BY title
            LIMIT ?
        """, (limit,))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                "slug": row[0],
                "title": row[1],
                "section": row[2],
                "url": row[3],
                "relevance_score": 1.0
            })
        
        conn.close()
        return results
    
    # FTS5 search with ranking
    # Escape special FTS5 characters: quotes, hyphens, asterisks, etc.
    # Hyphens are treated as boolean NOT operators, so we need to quote the query
    safe_query = query.replace('"', '""')
    
    # If query contains hyphens or other special chars, wrap in quotes
    if any(c in safe_query for c in '-+*~()'):
        safe_query = f'"{safe_query}"'
    
    cursor.execute("""
        SELECT p.slug, p.title, p.section, p.url,
               bm25(pages_fts) as rank
        FROM pages_fts
        JOIN pages p ON pages_fts.rowid = p.id
        WHERE pages_fts MATCH ?
        ORDER BY rank
        LIMIT ?
    """, (safe_query, limit))
    
    results = []
    for row in cursor.fetchall():
        results.append({
            "slug": row[0],
            "title": row[1],
            "section": row[2],
            "url": row[3],
            "relevance_score": -row[4]  # Negative because lower bm25 = better
        })
    
    conn.close()
    return results


@mcp.tool()
def get_page(slug: str) -> dict:
    """Get full content of a specific documentation page.
    
    Args:
        slug: Page slug (e.g., "node-operators/setup/installation/docker")
    
    Returns:
        Page content with metadata
    """
    try:
        conn = _get_db_connection()
    except FileNotFoundError as e:
        return {"error": str(e)}
    
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT url, title, section, content, crawled_at
        FROM pages
        WHERE slug = ?
    """, (slug,))
    
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        return {"error": f"Page not found: {slug}"}
    
    return {
        "url": row[0],
        "title": row[1],
        "section": row[2],
        "content": row[3],
        "crawled_at": row[4]
    }


@mcp.tool()
def get_rskip(number: int) -> dict:
    """Get RSKIP specification by number.
    
    RSKIPs are Rootstock Improvement Proposals - technical specifications
    for the RSK platform.
    
    Args:
        number: RSKIP number (e.g., 9 for RSKIP-9)
    
    Returns:
        RSKIP content and metadata
    """
    try:
        conn = _get_db_connection()
    except FileNotFoundError as e:
        return {"error": str(e)}
    
    cursor = conn.cursor()
    
    # Direct search for RSKIP-{number} in title or content
    cursor.execute("""
        SELECT slug, title, section, url
        FROM pages
        WHERE title LIKE ? OR content LIKE ? OR slug LIKE ?
        LIMIT 5
    """, (f"%RSKIP-{number}%", f"%RSKIP-{number}%", f"%RSKIP-{number}%"))
    
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        # Broader search
        return {
            "error": f"RSKIP-{number} not found in documentation",
            "suggestion": "Try list_sections() to see available documentation or search_docs('RSKIP')"
        }
    
    # Return the first match
    row = rows[0]
    return get_page(row[0])


@mcp.tool()
def get_api_reference(endpoint: str) -> dict:
    """Get API reference documentation for a specific endpoint.
    
    Args:
        endpoint: API endpoint (e.g., "/api/json-rpc", "txpool", "web3")
    
    Returns:
        API documentation with examples
    """
    # Search for API documentation
    results = search_docs(f"API {endpoint}", limit=5)
    
    if not results:
        return {
            "error": f"API documentation not found for: {endpoint}",
            "suggestion": "Try broader terms like 'JSON-RPC' or 'web3'"
        }
    
    # Get full content of most relevant page
    return get_page(results[0]["slug"])


@mcp.tool()
def list_sections() -> list[dict]:
    """List all documentation sections and page counts.
    
    Returns:
        Section overview with page counts
    """
    try:
        conn = _get_db_connection()
    except FileNotFoundError as e:
        return [{"error": str(e)}]
    
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT section, COUNT(*) as page_count
        FROM pages
        GROUP BY section
        ORDER BY page_count DESC
    """)
    
    sections = [
        {"name": row[0], "page_count": row[1]} 
        for row in cursor.fetchall()
    ]
    
    conn.close()
    return sections


@mcp.tool()
def check_contradictions(page_slug: str) -> list[dict]:
    """Check a page for potential contradictions with other pages.
    
    This implements patterns discovered in the May 2026 documentation audit:
    - Timing claims ("instant" vs "10 minutes")
    - Terminology inconsistencies (Rootstock vs RSK)
    - Missing RSKIP references
    
    Args:
        page_slug: Page to check (e.g., "smart-contracts/overview")
    
    Returns:
        List of potential contradictions with conflicting pages
    """
    page = get_page(page_slug)
    if "error" in page:
        return [{"error": page["error"]}]
    
    content = page["content"].lower()
    contradictions = []
    
    # Pattern 1: Timing contradictions (from your audit finding)
    # "near instant" or "immediate" vs "10 minutes" or "block time"
    timing_claims = {
        "instant": ["instant", "immediate", "real-time", "instantaneous"],
        "slow": ["10 minute", "ten minute", "block time", "confirmation time"]
    }
    
    has_instant = any(term in content for term in timing_claims["instant"])
    has_slow = any(term in content for term in timing_claims["slow"])
    
    if has_instant and has_slow:
        contradictions.append({
            "type": "timing_contradiction",
            "severity": "critical",
            "description": "Page contains contradictory timing claims",
            "patterns_found": {
                "instant_claims": [t for t in timing_claims["instant"] if t in content],
                "slow_claims": [t for t in timing_claims["slow"] if t in content]
            },
            "recommendation": "Clarify: RSK transactions are fast but depend on Bitcoin block confirmations"
        })
    
    # Pattern 2: Terminology inconsistency (Rootstock vs RSK)
    has_rootstock = "rootstock" in content
    has_rsk = "rsk" in content and "rootstock" not in content.split("rsk")[0].split()[-1]
    
    if has_rootstock and has_rsk:
        contradictions.append({
            "type": "terminology_inconsistency",
            "severity": "medium",
            "description": "Page uses both 'Rootstock' and 'RSK' terminology",
            "recommendation": "Standardize on one term (prefer 'Rootstock' in formal docs)"
        })
    
    # Pattern 3: Missing RSKIP references for technical claims
    technical_terms = ["virtual machine", "consensus", "bridge", "federated", "merged mining"]
    has_technical = any(term in content for term in technical_terms)
    has_rskip_ref = "rskip" in content
    
    if has_technical and not has_rskip_ref:
        contradictions.append({
            "type": "missing_rskip_reference",
            "severity": "medium",
            "description": "Technical claims without RSKIP specification reference",
            "recommendation": "Add RSKIP reference for technical specifications"
        })
    
    # Pattern 4: Search for conflicting pages
    if "node" in content or "docker" in content:
        # Check ARM64 availability (from your April 2026 audit)
        arm64_results = search_docs("ARM64 ARM docker image", limit=3)
        for result in arm64_results:
            other_page = get_page(result["slug"])
            if "not available" in other_page.get("content", "").lower() or "unsupported" in other_page.get("content", "").lower():
                if "arm" in content or "ARM" in page["content"]:
                    contradictions.append({
                        "type": "arm64_support_conflict",
                        "severity": "high",
                        "description": "ARM64 support status may be unclear",
                        "conflicting_page": result["slug"],
                        "recommendation": "Clarify ARM64 Docker image status (not yet available as of April 2026)"
                    })
    
    return contradictions


@mcp.tool()
def get_node_setup_guide(network: str = "mainnet") -> dict:
    """Get node setup guide for a specific network.
    
    Args:
        network: Network type ("mainnet" or "testnet")
    
    Returns:
        Complete node setup instructions
    """
    # Search for node setup documentation
    results = search_docs(f"node setup installation {network}", limit=5)
    
    if not results:
        return {
            "error": f"Node setup guide not found for: {network}",
            "suggestion": "Try 'node-operators/setup' or 'docker installation'"
        }
    
    # Compile setup information from multiple pages
    guide = {
        "network": network,
        "pages": [],
        "prerequisites": [],
        "steps": []
    }
    
    for result in results[:3]:
        page = get_page(result["slug"])
        if "error" not in page:
            guide["pages"].append({
                "title": page["title"],
                "url": page["url"],
                "section": page["section"]
            })
    
    # Extract prerequisites (common patterns)
    prereq_patterns = ["RAM", "GB", "storage", "SSD", "Docker", "CPU"]
    for result in results:
        page = get_page(result["slug"])
        if "error" not in page:
            for line in page["content"].split("\n"):
                if any(p in line for p in prereq_patterns) and ("require" in line.lower() or "minimum" in line.lower()):
                    guide["prerequisites"].append(line.strip())
    
    return guide


@mcp.tool()
def get_doc_status() -> dict:
    """Get documentation index status and statistics.
    
    Returns:
        Index metadata and coverage statistics
    """
    try:
        conn = _get_db_connection()
    except FileNotFoundError as e:
        return {"error": str(e)}
    
    cursor = conn.cursor()
    
    # Get total pages
    cursor.execute("SELECT COUNT(*) FROM pages")
    total_pages = cursor.fetchone()[0]
    
    # Get sections
    cursor.execute("""
        SELECT section, COUNT(*) as count
        FROM pages
        GROUP BY section
        ORDER BY count DESC
    """)
    sections = {row[0]: row[1] for row in cursor.fetchall()}
    
    # Get last crawl time
    cursor.execute("SELECT MAX(crawled_at) FROM pages")
    last_crawl = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_pages": total_pages,
        "sections": sections,
        "last_crawled": last_crawl,
        "database_path": str(DB_PATH)
    }


if __name__ == "__main__":
    mcp.run()
