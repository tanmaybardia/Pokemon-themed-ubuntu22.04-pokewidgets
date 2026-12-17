# Pokémon Pixel-Art Theme for Ubuntu 22.04

A cohesive **16-bit Pokémon desktop widget suite**, **32-bit Johto twilight pixel-art wallpaper**, and **automated 16-bit pixel-art icon pack converter** for Ubuntu 22.04 (GNOME).

All widgets run on the desktop layer (`DESKTOP` window hint, always below your active applications), feature official animated pixel-art sprites, and leave the bottom-right area clear for desktop folders.

## Desktop Preview

![Desktop Preview](Screenshot%20from%202026-12-17%2011-20-17.png)

---

## Features

### 9 Desktop Widgets (16-bit GBA/DS Style)
| Sprite | Widget | Pokémon / Reference | Function |
| :---: | :--- | :--- | :--- |
| <img src="assets/solrock.gif" width="40" /> <img src="assets/lunatone.gif" width="36" /> | **Day/Night Clock** | **Solrock & Lunatone** | Pokéball-dial analog clock, digital time & date, automatic day/night sprite transition |
| <img src="assets/pokeball.png" width="30" /> | **System Monitor** | **Kanto Pokédex** | Classic red Pokédex shell displaying **CPU (HP)**, **RAM (EXP)**, and **Disk Storage (BAG)** |
| <img src="assets/castform_normal.gif" width="36" /> <img src="assets/castform_sunny.gif" width="36" /> <img src="assets/castform_rainy.gif" width="36" /> <img src="assets/castform_snowy.gif" width="36" /> | **Weather Institute** | **Castform** | Live weather via `wttr.in` with animated **Sunny / Rainy / Snowy / Normal** Castform & particle effects |
| <img src="assets/magmar.gif" width="40" /> | **Core Thermometer** | **Magmar** | Live system temperature from `/sys/class/thermal` with Cool / Warm / Hot ember animations |
| <img src="assets/magnemite.gif" width="36" /> | **Network Status** | **Magnemite** | Connected Wi-Fi / Ethernet name with animated signal waves, connecting, and offline states |
| <img src="assets/pikachu.gif" width="36" /> | **Battery Buddy** | **Pikachu** | Live battery `%` with **Idle**, **Charging (sparks)**, **Full Power**, and **Low Battery (tired)** animations |
| <img src="assets/jigglypuff.gif" width="36" /> | **Music Jukebox** | **Jigglypuff** | `playerctl` media info & controls (`PREV`, `PLAY/PAUSE`, `NEXT`); Jigglypuff sings with `♪ ♫` when playing |
| <img src="assets/porygon.gif" width="38" /> | **Task Manager** | **Porygon** | Top 4 running processes sorted by CPU% & MEM% |
| 🎶 | **Audio Visualizer** | **Gym Arena** | 16-bar pixel-art `cava` frequency spectrum with peak-hold indicators |

### 32-bit Wallpaper & 16-bit Icon Pack
![Johto Twilight 32-bit Wallpaper](wallpaper/pokemon_pixel_wallpaper.jpg)

- **32-bit Johto Twilight Wallpaper** (`wallpaper/pokemon_pixel_wallpaper.jpg`): Bell Tower, soaring Ho-Oh silhouette, and foreground Pokémon integrated into the scene.
- **Pixel-Art Icon Pack Converter** (`make_pixel_icons.py`): Automatically converts your installed Ubuntu application icons (VS Code, Firefox, Terminal, etc.) and folder icons into a 16-bit quantized pixel-art icon theme (`PokemonPixel`).

---

## Requirements

- **OS:** Ubuntu 22.04 LTS (GNOME)
- **Packages:** `python3-gi`, `gir1.2-gtk-3.0`, `python3-pil`, `playerctl`, `cava`

---

## Installation & Usage

1. **Clone the repository:**
   ```bash
   git clone https://github.com/<your-username>/pokemon-ubuntu-theme.git
   cd pokemon-ubuntu-theme
   ```

2. **Make scripts executable & install dependencies:**
   ```bash
   chmod +x *.sh
   ./install_deps.sh
   ```

3. **Launch the wallpaper & widgets:**
   ```bash
   ./run_pokemon_theme.sh
   ```

4. **Convert & apply the 16-bit pixel-art icon pack (optional):**
   ```bash
   ./apply_pixel_icons.sh
   ```
   To revert icons back to default Ubuntu `Yaru`:
   ```bash
   ./restore_icons.sh
   ```

5. **Stop the widgets anytime:**
   ```bash
   ./stop_pokemon_theme.sh
   ```

---

## Tips
- **Repositioning:** Click and drag any widget to move it anywhere on your desktop.
- **Autostart on Login:** Add `/path/to/pokemon-ubuntu-theme/run_pokemon_theme.sh` to Ubuntu's **Startup Applications**.
- **Logs:** Widget output is written to `/tmp/pokemon_widgets.log`.

---

## Credits & Disclaimer
- Pokémon sprites are bundled for personal desktop customization; Pokémon and all related characters are trademarks of Nintendo / Creatures Inc. / GAME FREAK inc.
