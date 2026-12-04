#!/bin/bash
# TREE is a prepared baseline or patched snapshot, OUT is a separate evidence directory.
set -euo pipefail
tree=$(realpath "$1")
out=$(realpath -m "$2")
phase=$3
[[ $phase == before || $phase == after ]]
mkdir -p "$out"
python3 "$(dirname "$0")/sast.py" "$tree" > "$out/sast-$phase.json"
code=0
composer audit --locked --format=json --working-dir="$tree/vulnerabilities/api" > "$out/sca-$phase.json" || code=$?
[[ $code -le 3 ]]
for module in fi upload; do
    gitleaks dir "$tree/vulnerabilities/$module" --no-banner --redact --exit-code 0 \
        --report-format json --report-path "$out/secrets-$phase-$module.json"
done
