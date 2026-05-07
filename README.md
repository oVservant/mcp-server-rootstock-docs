# MCP Server for Rootstock Documentation

A Model Context Protocol (MCP) server that provides AI agents with structured access to [dev.rootstock.io](https://dev.rootstock.io) documentation. Features full-text search, contradiction detection, and RSKIP specification lookup.

## Features

- 🔍 **Full-text search** - FTS5-powered search across all documentation pages
- 📄 **Page retrieval** - Get complete page content with metadata
- 📚 **Section browsing** - List all documentation sections with page counts
- ⚠️ **Contradiction detection** - Automatically identify terminology inconsistencies, missing RSKIP references, and timing contradictions
- 📊 **Index status** - Track crawl metadata and coverage statistics
- 🔗 **RSKIP lookup** - Direct access to Rootstock Improvement Proposal specifications
- 🛠️ **API reference** - Quick lookup for API endpoint documentation

## Installation

### Prerequisites

- Python 3.10+
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- Git

### Quick Start

```bash
# Clone the repository
git clone https://github.com/oVservant/mcp-server-rootstock-docs.git
cd mcp-server-rootstock-docs

# Install dependencies with uv (recommended)
uv sync

# Or with pip
pip install -r requirements.txt
```

### Configure in Hermes Agent

Add to your `~/.hermes/config.yaml`:

```yaml
mcp_servers:
  rootstock-docs:
    command: "uv"
    args: ["run", "--with", "mcp", "--with", "rich", "python", "server.py"]
    timeout: 60
```

### Manual Run

```bash
# Run the MCP server
uv run python server.py
```

## Usage

Once configured, AI agents can use these tools:

### `search_docs(query, limit=10)`

Search documentation with full-text search.

```python
search_docs("Docker node installation")
search_docs("cross-chain bridges")
search_docs("PowPeg")
```

### `get_page(slug)`

Retrieve complete page content by slug.

```python
get_page("concepts/powpeg")
get_page("node-operators/setup/installation/docker")
```

### `list_sections()`

List all documentation sections with page counts.

```python
list_sections()
# Returns: Developers, Node Operators, Concepts, Dev Tools, Resources
```

### `check_contradictions(page_slug)`

Detect documentation issues based on Rootstock audit findings:
- Terminology inconsistencies (Rootstock vs RSK)
- Missing RSKIP references
- Timing contradictions (instant vs block time)

```python
check_contradictions("concepts/powpeg")
# Returns: List of detected issues
```

### `get_doc_status()`

Get index statistics and metadata.

```python
get_doc_status()
# Returns: Page count, last crawl timestamp, section breakdown
```

### `get_rskip(number)`

Retrieve a specific RSKIP specification.

```python
get_rskip(49)  # RSKIP-0049
```

### `get_api_reference(endpoint)`

Look up API endpoint documentation.

```python
get_api_reference("/tx")
get_api_reference("/block")
```

## Data & Indexing

### Crawl Documentation

The server uses a SQLite database with FTS5 full-text search. To build or refresh the index:

```bash
# Crawl live documentation (sample: 10 pages)
python scripts/crawl_live.py

# Build the index from crawled data
python scripts/indexer_live.py
```

### Database Location

```bash
# Default path
~/.hermes/credentials/rootstock-docs-index.db

# Or set custom path via environment variable
export RSK_DOCS_INDEX_PATH=/path/to/custom.db
```

### Full Crawl (Optional)

The sample crawl fetches 10 pages. To crawl all ~314 pages from the sitemap:

1. Edit `scripts/crawl_live.py`
2. Update the `URLS` list or parse full sitemap.xml
3. Run the crawler

## Testing

```bash
# Run validation tests
python scripts/test_live.py

# Expected output: 6/6 tests passing
```

### Test Coverage

- ✅ Search functionality (5 queries)
- ✅ Page retrieval (3 pages)
- ✅ Section listing (5 sections)
- ✅ Contradiction detection
- ✅ Document status
- ✅ Crawl-to-index comparison (100% accuracy)

## Project Structure

```
mcp-server-rootstock-docs/
├── README.md                 # This file
├── LICENSE                   # MIT License
├── requirements.txt          # Python dependencies
├── server.py                 # MCP server implementation
├── SKILL.md                  # Detailed skill documentation
└── scripts/
    ├── crawler.py            # Web scraper
    ├── crawl_live.py         # Live documentation crawler
    ├── indexer_live.py       # SQLite index builder
    ├── test_live.py          # Validation test suite
    └── create_mock_data.py   # Mock data generator (dev only)
```

## Requirements

- `mcp` - Model Context Protocol SDK
- `requests` - HTTP requests for crawling
- `beautifulsoup4` - HTML parsing
- `markdownify` - HTML to Markdown conversion
- `rich` - Terminal formatting

## License

MIT License - see [LICENSE](LICENSE) for details.

## Contributing

1. Fork the repository
2. Create a feature branch
3. Run tests: `python scripts/test_live.py`
4. Submit a pull request

## Support

For issues or questions, open an issue on GitHub.

---

**Built for the Rootstock Developer Community** 🌱
