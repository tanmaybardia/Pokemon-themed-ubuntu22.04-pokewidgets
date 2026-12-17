#!/usr/bin/env bash
# Stops the Pokemon Pixel-Art Desktop Widgets

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
pkill -f "$SCRIPT_DIR/widgets.py" 2>/dev/null && echo "Pokemon widgets stopped." || echo "No Pokemon widgets running."
