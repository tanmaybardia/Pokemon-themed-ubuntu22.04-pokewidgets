#!/usr/bin/env bash
set -e

echo "Installing dependencies for Pokemon Pixel-Art Theme on Ubuntu 22.04..."
sudo apt-get update
sudo apt-get install -y python3-gi gir1.2-gtk-3.0 python3-pil playerctl cava

echo "Dependencies installed! You can now run ./run_pokemon_theme.sh"
