#!/usr/bin/env python3
"""
Converts Ubuntu 22.04 application & folder icons into a 16-bit Pixel-Art Icon Pack
installed at ~/.local/share/icons/PokemonPixel/
Uses Gtk.IconTheme to resolve both PNG and SVG icons, then pixelates them via PIL.
"""

import glob
import os
import subprocess
from PIL import Image

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GdkPixbuf

THEME_NAME = "PokemonPixel"
THEME_DIR = os.path.expanduser(f"~/.local/share/icons/{THEME_NAME}")

PLACE_ICONS = [
    "folder",
    "inode-directory",
    "user-home",
    "user-desktop",
    "folder-documents",
    "folder-downloads",
    "folder-music",
    "folder-pictures",
    "folder-videos",
    "user-trash",
    "user-trash-full",
]


def collect_app_icon_names():
    names = set()
    desktop_dirs = [
        "/usr/share/applications",
        "/var/lib/snapd/desktop/applications",
        os.path.expanduser("~/.local/share/applications"),
    ]
    for d in desktop_dirs:
        if not os.path.isdir(d):
            continue
        for path in glob.glob(os.path.join(d, "*.desktop")):
            try:
                with open(path, "r", errors="ignore") as f:
                    for line in f:
                        if line.startswith("Icon="):
                            val = line.split("=", 1)[1].strip()
                            if val:
                                names.add(val)
                            break
            except Exception:
                pass
    return sorted(names)


def pixbuf_to_pil(pb):
    w, h = pb.get_width(), pb.get_height()
    has_alpha = pb.get_has_alpha()
    rowstride = pb.get_rowstride()
    pixels = pb.get_pixels()
    mode = "RGBA" if has_alpha else "RGB"
    img = Image.frombuffer(mode, (w, h), pixels, "raw", mode, rowstride, 1)
    return img.convert("RGBA")


def pixelate_icon(img, grid_size=20, out_size=48):
    # Downsample to crisp 16-bit grid
    small = img.resize((grid_size, grid_size), Image.Resampling.BILINEAR)
    # Quantize RGB channels to 24 colors for authentic 16-bit palette while keeping crisp alpha
    r, g, b, a = small.split()
    rgb_quant = Image.merge("RGB", (r, g, b)).quantize(colors=24, method=Image.Quantize.MEDIANCUT).convert("RGB")
    # Crisp 1-bit-ish alpha threshold for clean pixel edges
    a_crisp = a.point(lambda p: 255 if p >= 96 else 0)
    pixel_small = Image.merge("RGBA", (*rgb_quant.split(), a_crisp))
    return pixel_small.resize((out_size, out_size), Image.Resampling.NEAREST)


def write_index_theme():
    content = """[Icon Theme]
Name=PokemonPixel
Comment=16-bit Pixel-Art Icon Pack generated for Pokemon Ubuntu Theme
Inherits=Yaru,hicolor
Directories=48x48/apps,48x48/places,128x128/apps,128x128/places

[48x48/apps]
Size=48
Context=Applications
Type=Fixed

[48x48/places]
Size=48
Context=Places
Type=Fixed

[128x128/apps]
Size=128
Context=Applications
Type=Fixed

[128x128/places]
Size=128
Context=Places
Type=Fixed
"""
    os.makedirs(THEME_DIR, exist_ok=True)
    with open(os.path.join(THEME_DIR, "index.theme"), "w") as f:
        f.write(content)


def convert_and_save(icon_theme, icon_name, category):
    pb = None
    if os.path.isabs(icon_name) and os.path.exists(icon_name):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_size(icon_name, 64, 64)
            icon_key = os.path.splitext(os.path.basename(icon_name))[0]
        except Exception:
            return False
    else:
        info = icon_theme.lookup_icon(icon_name, 64, Gtk.IconLookupFlags.FORCE_SIZE)
        if not info:
            return False
        try:
            pb = info.load_icon()
            icon_key = icon_name
        except Exception:
            return False

    if pb is None:
        return False

    img = pixbuf_to_pil(pb)
    for sz in (48, 128):
        out_dir = os.path.join(THEME_DIR, f"{sz}x{sz}", category)
        os.makedirs(out_dir, exist_ok=True)
        out_img = pixelate_icon(img, grid_size=20, out_size=sz)
        out_img.save(os.path.join(out_dir, f"{icon_key}.png"), "PNG")
    return True


def main():
    write_index_theme()
    icon_theme = Gtk.IconTheme.get_default()

    count = 0
    for name in PLACE_ICONS:
        if convert_and_save(icon_theme, name, "places"):
            count += 1

    for name in collect_app_icon_names():
        if convert_and_save(icon_theme, name, "apps"):
            count += 1

    subprocess.run(["gtk-update-icon-cache", "-f", "-t", THEME_DIR], check=False)
    print(f"Converted {count} icons into 16-bit pixel art at {THEME_DIR}")


if __name__ == "__main__":
    main()
