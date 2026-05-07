#!/usr/bin/env python3
"""
Create mock Rootstock documentation for testing the MCP server.

This creates sample pages based on the May 2026 documentation audit findings.
"""

import json
from pathlib import Path
from datetime import datetime

CACHE_DIR = Path("/home/ovservant/.hermes/credentials/rootstock-docs-cache")
CACHE_DIR.mkdir(parents=True, exist_ok=True)

# Sample pages based on your audit findings
PAGES = [
    {
        "url": "https://dev.rootstock.io/smart-contracts/overview",
        "slug": "smart-contracts/overview",
        "title": "Smart Contracts Overview - Rootstock",
        "section": "Smart Contracts",
        "content": """# Smart Contracts Overview

Rootstock (RSK) is a **near-instant** smart contract platform built on Bitcoin.

## Key Features

- Ethereum-compatible EVM
- Merged mining with Bitcoin
- **10-minute block confirmation** time (inherited from Bitcoin)
- Fast transaction propagation

## Getting Started

Deploy smart contracts using Remix, Truffle, or Hardhat.

See also: [[RSKIP-9]] for RVM specification.
""",
        "fetched_at": datetime.now().isoformat()
    },
    {
        "url": "https://dev.rootstock.io/node-operators/setup/installation/docker",
        "slug": "node-operators/setup/installation/docker",
        "title": "Docker Node Setup - Rootstock",
        "section": "Node Operators",
        "content": """# Docker Node Installation

## Prerequisites

- Docker 20.10+
- 8GB RAM minimum (16GB recommended)
- 500GB SSD storage
- AMD64 architecture (ARM64 not yet supported)

## Quick Start

```bash
docker pull rskj/node
docker volume create rsk_data
docker run -d -v rsk_data:/data -p 5050:5050 rskj/node
```

## Verify Installation

```bash
curl -X POST --data '{"jsonrpc":"2.0","method":"web3_clientVersion","id":1}' http://localhost:5050
```

## Architecture Support

Currently only AMD64 images are available. ARM64 support is planned but not yet implemented.
See GitHub issue: https://github.com/rsksmart/rskj/issues/...

## Configuration

Edit `docker-compose.yml` for advanced settings.
""",
        "fetched_at": datetime.now().isoformat()
    },
    {
        "url": "https://dev.rootstock.io/api/json-rpc",
        "slug": "api/json-rpc",
        "title": "JSON-RPC API Reference - Rootstock",
        "section": "API Reference",
        "content": """# JSON-RPC API

Rootstock implements the Ethereum JSON-RPC API with some RSK-specific extensions.

## Authentication

Connect to public endpoints or run your own node.

Public endpoint: `https://public-node.rsk.co`

## Methods

### web3_clientVersion

Returns the current client version.

```bash
curl -X POST --data '{"jsonrpc":"2.0","method":"web3_clientVersion","id":1}' https://public-node.rsk.co
```

### eth_blockNumber

Returns the current block number.

```bash
curl -X POST --data '{"jsonrpc":"2.0","method":"eth_blockNumber","id":1}' https://public-node.rsk.co
```

### rsk_getBlockByNumber

RSK-specific method for block details.

See RSKIP-9 for full specification.
""",
        "fetched_at": datetime.now().isoformat()
    },
    {
        "url": "https://dev.rootstock.io/rsk-infrastructure/rsips",
        "slug": "rsk-infrastructure/rsips",
        "title": "RSK Improvement Proposals (RSKIPs)",
        "section": "RSK Infrastructure",
        "content": """# RSK Improvement Proposals

RSKIPs are design documents providing information to the RSK community.

## Key RSKIPs

- **RSKIP-9**: RSK Virtual Machine (RVM) Specification
- **RSKIP-2C**: Merged Mining
- **RSKIP-30**: RSK Standard for Tokens (RIP-20)
- **RSKIP-45**: RSK Infrastructure Financing

## Process

1. Draft RSKIP
2. Community discussion
3. Implementation
4. Activation

## Submitting RSKIPs

Submit via GitHub: https://github.com/rsksmart/RSKIPs
""",
        "fetched_at": datetime.now().isoformat()
    },
    {
        "url": "https://dev.rootstock.io/bridges/2-way-peg",
        "slug": "bridges/2-way-peg",
        "title": "2-Way Peg Bridge - Rootstock",
        "section": "Bridges",
        "content": """# 2-Way Peg Bridge

The RSK bridge enables BTC to RBTC conversion.

## How It Works

1. Send BTC to federation address
2. Wait for Bitcoin confirmations (10-60 minutes)
3. Receive RBTC on RSK
4. Use RBTC for gas and transactions

## Federation Security

The bridge is secured by a federated multi-signature system.

## Limits

- Minimum: 0.01 BTC
- Maximum: Varies by federation capacity
- Fees: Dynamic based on network conditions
""",
        "fetched_at": datetime.now().isoformat()
    }
]


def create_mock_data():
    """Create mock documentation pages."""
    print(f"Creating mock Rootstock docs in: {CACHE_DIR}")
    
    for page in PAGES:
        cache_file = CACHE_DIR / f"{page['slug'].replace('/', '_')}.json"
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(page, f, indent=2, ensure_ascii=False)
        print(f"  ✓ {page['slug']}")
    
    print(f"\nCreated {len(PAGES)} mock pages")
    print("Now run: python scripts/indexer.py")


if __name__ == "__main__":
    create_mock_data()
