**English** · [Português (BR)](README.pt-BR.md)

# liquid-glass-grub

A **GRUB 2** theme inspired by **iOS 26 Liquid Glass** — featuring optical edge refraction, subtle chromatic dispersion, frosted blur, Fresnel specular highlights, minimalist white icons, and Liquid Glass shortcut keycaps.

Because GRUB has no GPU shaders or real-time blur, this repository ships a **pure-Python generator (Pillow only, no NumPy)** that pre-bakes the glass optics directly onto **any wallpaper and resolution**, keeping `theme.txt` pixel-aligned.

![liquid-glass-grub preview](assets/preview-en.png)

## Requirements

- Linux with **GRUB 2** (Ubuntu, Zorin OS, Debian, Fedora, Arch, etc.)
- `python3` + **Pillow** (`python3-pil` / `python-pillow` / `pip install pillow`)

## Quick Install

```bash
git clone https://github.com/jotavital/liquid-glass-grub.git
cd liquid-glass-grub
sudo ./install.sh
```

The installer will:
1. Build the theme for your chosen resolution (default: `1920x1080`, `4` items, `pt`).
2. Save a timestamped backup of `/etc/default/grub`.
3. Install the theme to `/usr/share/grub/themes/liquid-glass/` (or `/boot/grub/themes` / `/boot/grub2/themes`).
4. Set `GRUB_THEME` and `GRUB_GFXMODE=<res>,auto`.
5. Run `update-grub` / `grub-mkconfig`.

## Optional: Rename Windows / UEFI Entries & Enable Icons (Dual-Boot)

`install.sh` only installs the **visual theme** — it does **not** touch your menu entry names or icons. If you want to rename `Windows Boot Manager` → `Windows 11`, `UEFI Firmware Settings` → `BIOS`, and enable the gear icon on `Advanced options` (adds `--class submenu` in `/etc/grub.d/10_linux`), run this optional step:

```bash
# 1. Dry run (prints changes without modifying anything)
sudo ./scripts/setup-entries.sh --dry-run

# 2. Apply (backs up files to /var/backups/liquid-glass-grub/)
sudo ./scripts/setup-entries.sh

# Undo everything at any time
sudo ./scripts/setup-entries.sh --undo
```

> **Note:** The script automatically sets `GRUB_TIMEOUT_STYLE=menu` so the menu stays visible after disabling `30_os-prober`, and updates `GRUB_DEFAULT` to the exact index of the Windows entry. Custom labels are supported via `--windows-label` and `--bios-label`.

## Customization (wallpaper, resolution, items, language)

Pass flags directly to `install.sh`, or generate a preview first with `build.py`:

```bash
# Example: custom wallpaper, 1440p monitor, 3 menu items, English UI
sudo ./install.sh \
  --wallpaper ~/Pictures/my-wallpaper.png \
  --resolution 2560x1440 \
  --items 3 \
  --lang en
```

Generate a 1:1 preview without touching your system:

```bash
python3 build.py \
  --wallpaper ~/Pictures/my-wallpaper.png \
  --resolution 1920x1080 \
  --items 4 \
  --lang en \
  --output dist/liquid-glass \
  --preview preview.png
```

### Available Flags (`build.py` & `install.sh`)

| Flag | Default | Description |
| --- | --- | --- |
| `--wallpaper` | auto / preset | Image path or saved wallpaper ID (opens an interactive `↑`/`↓` picker if omitted) |
| `--resolution` | `1920x1080` | Native display resolution (`WIDTHxHEIGHT`) |
| `--items` | `4` | Visible boot menu entries (dynamically sizes the glass card) |
| `--lang` | `pt` | UI copy language (`pt` or `en`) |
| `--theme` | `auto` | Contrast mode (`auto` detects from wallpaper luminance, or force `dark` / `light`) |
| `--list-wallpapers` | — | List saved wallpapers in your local library and exit |
| `--remove-wallpaper` | — | Remove a saved wallpaper by ID or index |
| `--no-save` | — | Skip saving the built wallpaper to the local library |
| `--font-regular` | auto | Custom `.ttf` file for static shortcut labels on `background.png` (`build.py`) |
| `--font-semibold` | auto | Custom `.ttf` file for static header and keycaps on `background.png` (`build.py`) |
| `--preview` | — | Save a 1:1 PNG preview before installing (`build.py`) |
| `--ventoy` | — | Generate a Ventoy USB bundle (`themes/liquid-glass` + `ventoy.json`, Ventoy keycaps, no timeout bar) (`build.py`) |
| `--ventoy-dir` | auto | Target mounted Ventoy USB path for interactive copy (`build.py`) |
| `--skip-build` | — | Install prebuilt output from `dist/liquid-glass` (`install.sh`) |

## Ventoy USB Support

Generate a Ventoy-tailored Liquid Glass bundle (no timeout pill/bar, centered card, `↑ ↓ Enter F2 F5` Ventoy keycaps, and a ready-to-use `ventoy.json` with automatic ISO icon matching via `menu_class`):

![liquid-glass-grub Ventoy preview](assets/preview-ventoy-en.png)

```bash
python3 build.py --ventoy --resolution 1920x1080 --items 4 --lang en
```

When a mounted Ventoy USB drive is detected (or passed via `--ventoy-dir /media/$USER/Ventoy`), the script asks for confirmation before copying the theme to `/ventoy/themes/liquid-glass/` and safely merging `ventoy.json` (with an automatic backup of any existing `ventoy.json`). If you decline or no USB is mounted, it prints the exact copy commands instead.

## Saved Wallpaper Library

Every custom wallpaper that builds successfully is saved locally in `~/.local/share/liquid-glass-grub/wallpapers/` (deduplicated by SHA-256, never committed to Git). Running `sudo ./install.sh` or `python3 build.py` without `--wallpaper` opens an interactive `↑`/`↓` menu so you can rebuild from previously used wallpapers even if you deleted the original files.

```bash
# List saved wallpapers
./install.sh --list-wallpapers

# Rebuild using a saved ID (or index)
sudo ./install.sh --wallpaper sunset-ridge-8b2f10

# Remove a saved wallpaper
./install.sh --remove-wallpaper sunset-ridge-8b2f10
```

## Install with an AI CLI Agent (Claude Code, Antigravity/AGY, Codex)

This repo includes [AGENT_INSTALL.md](AGENT_INSTALL.md) with safe environment checks, preview generation, and a guided `sudo` handoff. Paste this prompt inside the repo folder:

```text
Read AGENT_INSTALL.md and install liquid-glass-grub tailored to my screen resolution, number of GRUB menu items, and wallpaper. Generate a preview for me to approve before running any sudo command.
```

## Uninstall

```bash
sudo ./install.sh --uninstall
```

## Known GRUB 2 Limitations

- **No smooth animations:** moving between entries jumps the selection pill instantaneously.
- **Fixed resolution:** since the glass refraction is pre-baked into `background.png`, the theme must be built for the exact `GRUB_GFXMODE` resolution.
- **Countdown label:** GRUB 2 only exposes `%d` (seconds remaining) — it cannot dynamically print the highlighted OS name.
- **Default GRUB font for dynamic text:** GRUB 2.12 with UEFI Secure Boot enabled blocks unsigned external `.pf2` fonts (`shim_lock` / CVE-2022-2601), so dynamic menu entries and the countdown label intentionally use GRUB's built-in font for reliable cross-machine rendering. Static elements pre-rendered on `background.png` (header and keycaps) use Inter or your system's TTF font.

## License

[MIT](LICENSE)
