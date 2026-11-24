#!/usr/bin/env bash
set -euo pipefail

PIDS=()

cleanup() {
    echo -e "\nStopping servers..."
    for pid in "${PIDS[@]}"; do
        kill "$pid"
    done
    wait 2>/dev/null || true
    exit 130
}

trap cleanup INT TERM

# Start your background servers and record their PIDs

uv run src/api/main.py &
PIDS+=("$!")
python -m http.server 5500 --bind 127.0.0.1 &
PIDS+=("$!")

xdg-open http://127.0.0.1:5500/src/webpage/webpage.html
echo "Servers running. Press Ctrl+C to stop."
wait

