
#!/usr/bin/env bash
set -e

# Initialize database and load restaurants and dishes
python -m backend.seed

# Start MCP server in the background
python -m mcp_server.server &
MCP_PID=$!

# Stop MCP when the main API process exits
trap 'kill "$MCP_PID" 2>/dev/null || true' EXIT

# Start FastAPI
uvicorn backend.main:app --host 0.0.0.0 --port "${PORT:-10000}"
