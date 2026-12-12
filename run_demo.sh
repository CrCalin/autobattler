#!/usr/bin/env bash
set -e

cd -- "$(dirname -- "$0")"

# Activate virtual environment
source ".venv/bin/activate"

# Check if port 8765 is already in use
if ss -ltn 'sport = :8765' | grep -q LISTEN; then
    echo "Port 8765 is already in use. Close the running server before launching a fresh demo."
    exit 1
fi

# Start server
python main.py server &

sleep 2

# Start clients
python main.py client &
python main.py client &

wait