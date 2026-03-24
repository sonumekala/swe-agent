#!/bin/bash
# APEX Agent — Start Script

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"

if [ ! -d ".venv" ]; then
  echo "❌ Run setup first: bash scripts/setup.sh"
  exit 1
fi
source .venv/bin/activate
source .env 2>/dev/null || true

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   APEX Agent — Starting                 ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  Backend:  http://localhost:8000"
echo "  Web UI:   http://localhost:8000"
echo "  CLI:      python cli/cli.py"
echo ""

# Check for --mock flag
MOCK_FLAG=false
for arg in "$@"; do
  if [ "$arg" == "--mock" ]; then
    MOCK_FLAG=true
    export APEX_MOCK_MODE=true
    echo "  🟡 MOCK MODE — Confluence & Bitbucket are simulated (no VPN needed)"
  fi
done

if [ "$MOCK_FLAG" == "false" ]; then
  echo "  Make sure VPN is connected for Confluence/Bitbucket access."
  echo "  Tip: Use 'bash scripts/start.sh --mock' to test locally without VPN."
fi

echo ""
echo "  Press Ctrl+C to stop."
echo ""

# Open browser after 2 seconds
(sleep 2 && python3 -c "import webbrowser; webbrowser.open('http://localhost:8000')" 2>/dev/null) &

# Start FastAPI backend
cd backend
python server.py
