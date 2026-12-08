#!/usr/bin/env bash
# Reproducibility check (gate G4): fresh clone -> install -> first result. Prints elapsed seconds.
# Usage: bash scripts/clean_clone_check.sh <repo-url-or-local-path>
set -euo pipefail
SRC="${1:-.}"
TMP="$(mktemp -d)"
START=$(date +%s)
git clone --quiet "$SRC" "$TMP/trialmap"
cd "$TMP/trialmap"
python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install --quiet -e .
trialmap demo
END=$(date +%s)
echo "clean-clone first result in $((END - START)) s (dir: $TMP)"
