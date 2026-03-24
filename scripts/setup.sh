#!/bin/bash
# ─────────────────────────────────────────────────────────
#  APEX Agent — Setup & Start Script
#  Run once: bash scripts/setup.sh
#  Then run: bash scripts/start.sh
# ─────────────────────────────────────────────────────────

set -e
SCRIPT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$SCRIPT_DIR"

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   APEX Agent — Setup                    ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── Python check ─────────────────────────────────────────
if ! command -v python3 &>/dev/null; then
  echo "❌ Python 3.9+ required. Install from https://python.org"
  exit 1
fi
PY=$(python3 --version | awk '{print $2}')
echo "✓ Python $PY"

# ── Virtual environment ───────────────────────────────────
if [ ! -d ".venv" ]; then
  echo "→ Creating virtual environment..."
  python3 -m venv .venv
fi
source .venv/bin/activate
echo "✓ Virtual environment active"

# ── Install dependencies ──────────────────────────────────
echo "→ Installing dependencies (this takes ~2 min first time)..."
pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "✓ Dependencies installed"

# ── Create .env if missing ────────────────────────────────
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo ""
  echo "⚠️  Created .env from template."
  echo "    Please edit it now with your credentials:"
  echo "    nano .env"
  echo ""
  echo "    Required fields:"
  echo "    • ANTHROPIC_API_KEY"
  echo "    • CONFLUENCE_URL + CONFLUENCE_USERNAME + CONFLUENCE_PASSWORD"
  echo "    • BITBUCKET_URL  + BITBUCKET_USERNAME  + BITBUCKET_PASSWORD"
  echo ""
  read -p "Press Enter after editing .env to continue setup... " _
fi

# ── Verify API key ────────────────────────────────────────
source .env 2>/dev/null || true
if [ -z "$ANTHROPIC_API_KEY" ] || [ "$ANTHROPIC_API_KEY" = "sk-ant-your-key-here" ]; then
  echo "❌ ANTHROPIC_API_KEY not set in .env"
  exit 1
fi
echo "✓ Anthropic API key found"

mkdir -p generated_code vector_store uploaded_docs
echo "✓ Output directories created"
echo ""
echo "✅ Setup complete! Run the agent with:"
echo "   bash scripts/start.sh          # starts backend + opens browser"
echo "   python cli/cli.py              # CLI mode"
echo ""
