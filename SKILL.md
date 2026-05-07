---
name: mcp-server-rootstock-docs
description: MCP server for Rootstock (RSK) developer documentation - search, API reference lookup, RSKIP specs
version: 1.0.0
author: Hermes Agent (built for oVservant)
license: MIT
metadata:
  hermes:
    tags: [MCP, Rootstock, Documentation, Bitcoin, RSK]
    related_skills: [native-mcp, documentation-bounty-hunter]
---

# MCP Server: Rootstock Developer Portal

MCP server that exposes dev.rootstock.io documentation as queryable tools for AI agents.

## Source

```
https://dev.rootstock.io/
```

## Tools

- `search_docs(query)` — Full-text search across all Rootstock docs
- `get_page(slug)` — Get full content of a specific documentation page
- `get_api_reference(endpoint)` — Get API endpoint documentation
- `get_rskip(number)` — Get RSKIP specification by number
- `list_sections()` — List all documentation sections
- `check_contradictions(page_slug)` — Check for potential contradictions (from audit findings)
- `get_node_setup_guide(network)` — Get node setup instructions (Mainnet/Testnet)

## Installation

```yaml
# ~/.hermes/config.yaml
mcp_servers:
  rootstock-docs:
    command: "uv"
    args: ["run", "--with", "mcp", "--with", "requests", "--with", "beautifulsoup4", "python", "/home/ovservant/.hermes/skills/mcp/mcp-server-rootstock-docs/server.py"]
    env:
      RSK_DOCS_INDEX_PATH: "/home/ovservant/.hermes/credentials/rootstock-docs-index.db"
    timeout: 60
```

## Usage Examples

```python
# Search for JSON-RPC authentication
search_docs("JSON-RPC authentication")

# Get a specific page
get_page("node-operators/setup/installation/docker")

# Get RSKIP-9 specification
get_rskip(9)

# Get API reference for a specific endpoint
get_api_reference("/api/json-rpc")

# Check for contradictions (from your audit findings)
check_contradictions("smart-contracts/overview")

# List all sections
list_sections()
```

## Implementation Details

See `server.py` for the MCP server implementation.
See `scripts/crawler.py` for documentation crawling logic.
See `scripts/indexer.py` for SQLite indexing.

## Known Issues (from May 2026 Audit)

- ⚠️ Contradiction: "near instant payments" vs "10-minute Bitcoin blocks" on same page
- ⚠️ Missing RSKIP references in some sections
- ⚠️ Terminology inconsistency (Rootstock vs RSK)
- ⚠️ ARM64 Docker images not available (see your April 2026 Umbrel work)

## Related

- [[documentation-bounty-hunter]] — Documentation audit methodology
- [[native-mcp]] — MCP configuration in Hermes
- Your audit findings: `/home/ovservant/.hermes/cron/output/rootstock-doc-audit-findings.md`
