#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d /tmp/trialmap-clean-XXXXXX)"
cleanup() {
    rm -rf "$TMP_DIR"
}
trap cleanup EXIT

START_TS=$(date +%s)

echo "Cloning $REPO_DIR -> $TMP_DIR/trialmap"
git clone --quiet "$REPO_DIR" "$TMP_DIR/trialmap"
cd "$TMP_DIR/trialmap"

python3 -m venv .venv
source .venv/bin/activate
pip install --quiet --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
pip install --quiet --no-cache-dir -e .

HF_HUB_OFFLINE=1 trialmap demo

END_TS=$(date +%s)
ELAPSED=$((END_TS - START_TS))
echo "Clean-clone check passed in ${ELAPSED}s"
