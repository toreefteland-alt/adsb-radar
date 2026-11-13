#!/bin/sh
# Starts the radar (http://localhost:8090). / Starter radaren.
cd "$(dirname "$0")"
[ -f data/map.json ] || python3 setup.py
exec python3 server.py
