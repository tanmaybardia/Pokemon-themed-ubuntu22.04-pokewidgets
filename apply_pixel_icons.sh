#!/usr/bin/env bash
set -e
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "Converting application and folder icons into 16-bit pixel art..."
python3 "$SCRIPT_DIR/make_pixel_icons.py"

echo "Applying PokemonPixel icon theme..."
gsettings set org.gnome.desktop.interface icon-theme "PokemonPixel"
echo "Done! Your apps and folders now use the 16-bit PokemonPixel icon pack."
echo "To revert anytime, run: ./restore_icons.sh"
