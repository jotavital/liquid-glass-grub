# AI CLI Agent Installation Guide

This file guides AI CLI agents (Claude Code, Antigravity/AGY, Codex, or similar) through building and installing **liquid-glass-grub** safely on a user's machine.

## Safety Rules

- **Never** run `sudo` or modify `/etc/default/grub` or `/etc/grub.d/*` without explicit user approval.
- **Never** edit `/boot/grub/grub.cfg` directly.
- Always generate a PNG preview and get visual confirmation before recommending installation.
- Never guess the Windows EFI partition UUID — always use `scripts/setup-entries.sh`.

## Step 1 — Inspect the Environment (Read-Only)

```bash
python3 -c "import PIL; print('Pillow OK')"
command -v grub-mkfont || command -v grub2-mkfont
ls -d /usr/share/grub/themes /boot/grub/themes /boot/grub2/themes 2>/dev/null
grep -E '^(#)?GRUB_(DEFAULT|TIMEOUT|TIMEOUT_STYLE|GFXMODE|THEME)=' /etc/default/grub
```

Gather from the environment or ask the user:
1. Native display resolution (use `xrandr` / `wlr-randr` if available, otherwise ask).
2. Number of top-level GRUB entries (safe default: `4`). If authorized to use `sudo`:
   `sudo grep -E "^menuentry |^submenu " /boot/grub/grub.cfg | wc -l`
3. Whether to use the bundled `assets/wallpaper.png` or a custom image path.
4. Preferred UI language (`en` or `pt`).

If `Pillow` or `grub-mkfont` is missing, suggest the distro package command:
- Debian / Ubuntu / Zorin: `sudo apt install python3-pil grub-common`
- Fedora: `sudo dnf install python3-pillow grub2-tools`
- Arch: `sudo pacman -S python-pillow grub`

## Step 2 — Build Theme & Preview (No `sudo`)

```bash
python3 build.py \
  --wallpaper <WALLPAPER_PATH> \
  --resolution <WIDTHxHEIGHT> \
  --items <ITEM_COUNT> \
  --lang <en|pt> \
  --output dist/liquid-glass \
  --preview preview_local.png
```

Verify before continuing:
- `dist/liquid-glass/` contains `theme.txt`, `background.png`, `select_bkg_{w,c,e}.png`, `progress_bar_{w,c,e}.png`, `progress_highlight_{w,c,e}.png`, `icons/*.png`, and `*.pf2`.
- Show `preview_local.png` (or share its path) and wait for the user's approval.

## Step 3 — Install (After User Approval)

Ask the user to run (or run only when explicitly authorized):

```bash
sudo ./install.sh --skip-build --resolution <WIDTHxHEIGHT>
```

If the user also wants to rename UEFI dual-boot entries (e.g., `Windows Boot Manager` → `Windows 11`, `UEFI Firmware Settings` → `BIOS`) and add the icon to `Advanced options`, always preview first with `--dry-run`:

```bash
sudo ./scripts/setup-entries.sh --dry-run
sudo ./scripts/setup-entries.sh
```

## Step 4 — Verify & Share Rollback Commands

- Confirm `GRUB_THEME` points to `.../liquid-glass/theme.txt` and `GRUB_GFXMODE=<WIDTHxHEIGHT>,auto` in `/etc/default/grub`.
- Remind the user how to revert cleanly if needed:
  - Theme: `sudo ./install.sh --uninstall`
  - Custom entries & submenu class patch: `sudo ./scripts/setup-entries.sh --undo`
