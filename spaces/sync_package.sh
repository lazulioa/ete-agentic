#!/usr/bin/env bash
# Copy the ete_agentic package into the Space working tree, then push.
set -e
rm -rf ete_agentic && cp -r ../src/ete_agentic ete_agentic
find ete_agentic -name "__pycache__" -type d -exec rm -rf {} + 2>/dev/null || true
echo "package synced; now: git add . && git commit -m sync && git push"
