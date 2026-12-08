#!/bin/bash
# forge launcher: runs the gameforge CLI / MCP server with the PixelWorkbench Python (numpy, Pillow, scipy).
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PY="${FORGE_PYTHON:-$HOME/PixelWorkbench/.venv/bin/python}"
cd "$DIR" && exec "$PY" -m forge.cli "$@"
