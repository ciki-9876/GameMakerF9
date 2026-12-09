#!/bin/bash
# forge launcher: runs the gameforge CLI / MCP server with the workshop's Python (numpy, Pillow, scipy; see pyenv.sh).
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$DIR/pyenv.sh"
cd "$DIR" && exec "$PY" -m forge.cli "$@"
