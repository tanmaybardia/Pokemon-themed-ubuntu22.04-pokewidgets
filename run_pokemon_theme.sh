#!/usr/bin/env bash
# Launches the Pokemon Pixel-Art Wallpaper & Desktop Widgets
# Does NOT disable or modify any existing theme scripts.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WALLPAPER="$SCRIPT_DIR/wallpaper/pokemon_pixel_wallpaper.jpg"

# 1. Set GNOME desktop wallpaper (light & dark mode)
if [ -f "$WALLPAPER" ]; then
    gsettings set org.gnome.desktop.background picture-uri "file://$WALLPAPER" 2>/dev/null || true
    gsettings set org.gnome.desktop.background picture-uri-dark "file://$WALLPAPER" 2>/dev/null || true
    gsettings set org.gnome.desktop.background picture-options "zoom" 2>/dev/null || true
fi

# 2. Stop any previous instance of our Pokemon widgets
pkill -f "$SCRIPT_DIR/widgets.py" 2>/dev/null || true

# 3. Launch the Pokemon widgets in the background
nohup python3 "$SCRIPT_DIR/widgets.py" >/tmp/pokemon_widgets.log 2>&1 &

echo "Pokemon Pixel-Art Theme started! (Logs: /tmp/pokemon_widgets.log)"
echo "Drag any widget with your mouse to reposition it."
