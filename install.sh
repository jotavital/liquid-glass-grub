#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
THEME_NAME="liquid-glass"
GRUB_DEFAULT_FILE="/etc/default/grub"
COMPLETION_SRC="${SCRIPT_DIR}/completions/liquid-glass-grub.bash"
COMPLETION_DEST="/etc/bash_completion.d/liquid-glass-grub"
ZSH_COMPLETION_SRC="${SCRIPT_DIR}/completions/_liquid-glass-grub"
ZSH_COMPLETION_CANDIDATES=(
    "/usr/share/zsh/vendor-completions"
    "/usr/local/share/zsh/site-functions"
    "/usr/share/zsh/site-functions"
)

WALLPAPER=""
RESOLUTION="1920x1080"
ITEMS="4"
LANG_CODE="pt"
THEME_MODE="auto"
THEME_PARENT_DIR=""
UNINSTALL="false"
SKIP_BUILD="false"
LIST_WALLPAPERS="false"
REMOVE_WALLPAPER=""
NO_SAVE="false"

# Setup ANSI colors (respect TTY and NO_COLOR)
if [[ -t 1 && -z "${NO_COLOR:-}" ]]; then
    BOLD=$'\033[1m'
    DIM=$'\033[2m'
    RESET=$'\033[0m'
    CYAN=$'\033[36m'
    MAGENTA=$'\033[35m'
    GREEN=$'\033[32m'
    YELLOW=$'\033[33m'
    RED=$'\033[31m'
else
    BOLD=""
    DIM=""
    RESET=""
    CYAN=""
    MAGENTA=""
    GREEN=""
    YELLOW=""
    RED=""
fi

print_banner() {
    printf "\n"
    printf "  ${MAGENTA}╭───────────────────────────────────────────╮${RESET}\n"
    printf "  ${MAGENTA}│${RESET}  ${BOLD}liquid-glass-grub${RESET}                        ${MAGENTA}│${RESET}\n"
    printf "  ${MAGENTA}│${RESET}  ${DIM}Liquid Glass theme installer for GRUB 2${RESET}  ${MAGENTA}│${RESET}\n"
    printf "  ${MAGENTA}╰───────────────────────────────────────────╯${RESET}\n"
    printf "\n"
}

step() {
    printf "\n  ${CYAN}▸${RESET} ${BOLD}[%s] %s${RESET}\n" "$1" "$2"
}

ok() {
    printf "    ${GREEN}✓${RESET} %s\n" "$1"
}

info() {
    printf "    ${DIM}·${RESET} %s\n" "$1"
}

warn() {
    printf "    ${YELLOW}!${RESET} %s\n" "$1" >&2
}

err() {
    printf "\n  ${RED}✗ %s${RESET}\n\n" "$1" >&2
}

kv() {
    printf "    ${DIM}%-13s${RESET} %s\n" "$1" "$2"
}

usage() {
    print_banner
    cat <<EOF
  ${BOLD}Usage:${RESET}
    sudo ./install.sh [options]

  ${BOLD}Options:${RESET}
    ${CYAN}--wallpaper PATH|ID${RESET}     Image path or saved wallpaper ID
    ${CYAN}--resolution WxH${RESET}        Theme resolution & GRUB_GFXMODE ${DIM}(default: 1920x1080)${RESET}
    ${CYAN}--items N${RESET}               Number of visible menu entries ${DIM}(default: 4)${RESET}
    ${CYAN}--lang pt|en${RESET}            UI text language ${DIM}(default: pt)${RESET}
    ${CYAN}--theme MODE${RESET}            Contrast mode: auto, dark, light ${DIM}(default: auto)${RESET}
    ${CYAN}--theme-dir DIR${RESET}         GRUB themes parent directory ${DIM}(auto-detected)${RESET}
    ${CYAN}--list-wallpapers${RESET}       List saved wallpapers and exit
    ${CYAN}--remove-wallpaper ID${RESET}   Remove a saved wallpaper by ID or index
    ${CYAN}--no-save${RESET}               Do not save wallpaper to the local library
    ${CYAN}--skip-build${RESET}            Install prebuilt files from dist/liquid-glass
    ${CYAN}--uninstall${RESET}             Remove theme and clean up /etc/default/grub
    ${CYAN}-h, --help${RESET}              Show this help message

  ${BOLD}Example:${RESET}
    sudo ./install.sh --wallpaper ~/Pictures/bg.png --resolution 2560x1440 --items 3 --lang en

EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --wallpaper)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --wallpaper"
                exit 1
            fi
            WALLPAPER="$2"
            shift 2
            ;;
        --resolution)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --resolution"
                exit 1
            fi
            RESOLUTION="$2"
            shift 2
            ;;
        --items)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --items"
                exit 1
            fi
            ITEMS="$2"
            shift 2
            ;;
        --lang)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --lang"
                exit 1
            fi
            LANG_CODE="$2"
            shift 2
            ;;
        --theme)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --theme"
                exit 1
            fi
            THEME_MODE="$2"
            shift 2
            ;;
        --theme-dir)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --theme-dir"
                exit 1
            fi
            THEME_PARENT_DIR="$2"
            shift 2
            ;;
        --skip-build)
            SKIP_BUILD="true"
            shift
            ;;
        --list-wallpapers)
            LIST_WALLPAPERS="true"
            shift
            ;;
        --remove-wallpaper)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --remove-wallpaper"
                exit 1
            fi
            REMOVE_WALLPAPER="$2"
            shift 2
            ;;
        --no-save)
            NO_SAVE="true"
            shift
            ;;
        --uninstall)
            UNINSTALL="true"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            err "Unknown option: $1"
            usage
            exit 1
            ;;
    esac
done

detect_theme_dir() {
    if [[ -n "$THEME_PARENT_DIR" ]]; then
        echo "$THEME_PARENT_DIR"
        return
    fi

    for candidate in /usr/share/grub/themes /boot/grub/themes /boot/grub2/themes; do
        if [[ -d "$candidate" ]]; then
            echo "$candidate"
            return
        fi
    done

    if [[ -d /boot/grub2 ]]; then
        echo "/boot/grub2/themes"
    else
        echo "/usr/share/grub/themes"
    fi
}

detect_zsh_completion_dir() {
    for candidate in "${ZSH_COMPLETION_CANDIDATES[@]}"; do
        if [[ -d "$candidate" ]]; then
            echo "$candidate"
            return
        fi
    done
}

clear_zsh_compdump() {
    if [[ -z "${SUDO_USER:-}" ]]; then
        return
    fi

    local user_home
    user_home="$(getent passwd "$SUDO_USER" | cut -d: -f6 || true)"

    if [[ -n "$user_home" ]]; then
        rm -f "$user_home"/.zcompdump* "$user_home"/.oh-my-zsh/cache/.zcompdump*
    fi
}

run_grub_update() {
    local tmp_log
    tmp_log="$(mktemp)"

    if command -v update-grub >/dev/null 2>&1; then
        info "Running update-grub..."
        if update-grub >"$tmp_log" 2>&1; then
            sed "s/^/      ${DIM}/; s/$/${RESET}/" "$tmp_log"
            rm -f "$tmp_log"
            ok "GRUB configuration updated"
            return
        fi

        sed "s/^/      /" "$tmp_log" >&2
        rm -f "$tmp_log"
        err "update-grub failed. Check the output above."
        exit 1
    fi

    if command -v grub-mkconfig >/dev/null 2>&1 && [[ -d /boot/grub ]]; then
        info "Running grub-mkconfig -o /boot/grub/grub.cfg..."
        if grub-mkconfig -o /boot/grub/grub.cfg >"$tmp_log" 2>&1; then
            sed "s/^/      ${DIM}/; s/$/${RESET}/" "$tmp_log"
            rm -f "$tmp_log"
            ok "GRUB configuration updated"
            return
        fi

        sed "s/^/      /" "$tmp_log" >&2
        rm -f "$tmp_log"
        err "grub-mkconfig failed. Check the output above."
        exit 1
    fi

    if command -v grub2-mkconfig >/dev/null 2>&1 && [[ -d /boot/grub2 ]]; then
        info "Running grub2-mkconfig -o /boot/grub2/grub.cfg..."
        if grub2-mkconfig -o /boot/grub2/grub.cfg >"$tmp_log" 2>&1; then
            sed "s/^/      ${DIM}/; s/$/${RESET}/" "$tmp_log"
            rm -f "$tmp_log"
            ok "GRUB configuration updated"
            return
        fi

        sed "s/^/      /" "$tmp_log" >&2
        rm -f "$tmp_log"
        err "grub2-mkconfig failed. Check the output above."
        exit 1
    fi

    rm -f "$tmp_log"
    warn "Could not find update-grub, grub-mkconfig, or grub2-mkconfig."
    warn "Please regenerate your GRUB config manually for your distribution."
}

set_grub_var() {
    local key="$1"
    local value="$2"

    python3 - "$GRUB_DEFAULT_FILE" "$key" "$value" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])
key, value = sys.argv[2], sys.argv[3]
lines = path.read_text(encoding="utf-8").splitlines()

active_re = re.compile(rf"^{re.escape(key)}=")
comment_re = re.compile(rf"^#\s*{re.escape(key)}=")

replaced = False
for i, line in enumerate(lines):
    if active_re.match(line):
        lines[i] = f"{key}={value}"
        replaced = True
        break

if not replaced:
    for i, line in enumerate(lines):
        if comment_re.match(line):
            lines[i] = f"{key}={value}"
            replaced = True
            break

if not replaced:
    lines.append(f"{key}={value}")

path.write_text("\n".join(lines) + "\n", encoding="utf-8")
PY
}

check_python_deps() {
    if ! command -v python3 >/dev/null 2>&1; then
        err "python3 is required to build the theme."
        exit 1
    fi

    if ! run_as_user python3 -c "import PIL" >/dev/null 2>&1; then
        err "Python Pillow (PIL) is not installed."
        info "Debian / Ubuntu / Zorin: sudo apt install python3-pil"
        info "Fedora:                  sudo dnf install python3-pillow"
        info "Arch / CachyOS:          sudo pacman -S python-pillow"
        printf "\n"
        exit 1
    fi
}

run_as_user() {
    if [[ "$EUID" -eq 0 && -n "${SUDO_USER:-}" ]]; then
        sudo -u "$SUDO_USER" "$@"
    else
        "$@"
    fi
}

if [[ "$LIST_WALLPAPERS" == "true" ]]; then
    run_as_user python3 "${SCRIPT_DIR}/build.py" --list-wallpapers
    exit 0
fi

if [[ -n "$REMOVE_WALLPAPER" ]]; then
    run_as_user python3 "${SCRIPT_DIR}/build.py" --remove-wallpaper "$REMOVE_WALLPAPER"
    exit 0
fi

if [[ "$EUID" -ne 0 ]]; then
    print_banner
    err "Root privileges are required. Please run: sudo ./install.sh"
    exit 1
fi

DEST_PARENT="$(detect_theme_dir)"
DEST_DIR="${DEST_PARENT}/${THEME_NAME}"
BACKUP_FILE="${GRUB_DEFAULT_FILE}.liquid-glass.bak.$(date +%Y%m%d-%H%M%S)"

print_banner

if [[ "$UNINSTALL" == "true" ]]; then
    kv "Action" "Uninstall"
    kv "Target dir" "$DEST_DIR"

    step "1/3" "Removing theme files"
    if [[ -d "$DEST_DIR" ]]; then
        rm -rf "$DEST_DIR"
        ok "Removed $DEST_DIR"
    else
        info "Theme directory not found (already removed)"
    fi

    if [[ -f "$COMPLETION_DEST" ]]; then
        rm -f "$COMPLETION_DEST"
        ok "Removed Bash tab-completion"
    fi

    for candidate in "${ZSH_COMPLETION_CANDIDATES[@]}"; do
        if [[ -f "${candidate}/_liquid-glass-grub" ]]; then
            rm -f "${candidate}/_liquid-glass-grub"
            ok "Removed Zsh tab-completion (${candidate}/_liquid-glass-grub)"
        fi
    done
    clear_zsh_compdump

    step "2/3" "Cleaning /etc/default/grub"
    if [[ -f "$GRUB_DEFAULT_FILE" ]]; then
        cp "$GRUB_DEFAULT_FILE" "$BACKUP_FILE"
        sed -i '/^GRUB_THEME=.*liquid-glass/d' "$GRUB_DEFAULT_FILE"
        ok "Backup saved to $BACKUP_FILE"
        ok "Removed GRUB_THEME entry"
    else
        warn "$GRUB_DEFAULT_FILE not found, skipping"
    fi

    step "3/3" "Regenerating GRUB config"
    run_grub_update

    printf "\n  ${GREEN}${BOLD}Done!${RESET} liquid-glass-grub has been uninstalled.\n\n"
    exit 0
fi

BUILD_DIR="${SCRIPT_DIR}/dist/${THEME_NAME}"

if [[ "$SKIP_BUILD" != "true" ]]; then
    check_python_deps
fi

# Interactive arrow-key wallpaper selector when no --wallpaper flag is passed
if [[ -z "$WALLPAPER" && "$SKIP_BUILD" != "true" && -t 0 ]]; then
    PICKED=""
    if ! PICKED="$(run_as_user python3 "${SCRIPT_DIR}/build.py" --pick-wallpaper)"; then
        printf "\n  ${DIM}Cancelled.${RESET}\n\n"
        exit 0
    fi
    WALLPAPER="$PICKED"
fi

if [[ "$WALLPAPER" == "__default__" || -z "$WALLPAPER" ]]; then
    DISPLAY_WALLPAPER="assets/wallpaper.png (default)"
else
    DISPLAY_WALLPAPER="$WALLPAPER"
fi

kv "Resolution" "$RESOLUTION"
kv "Menu items" "$ITEMS"
kv "UI language" "$LANG_CODE"
kv "Theme mode" "$THEME_MODE"
kv "Wallpaper" "$DISPLAY_WALLPAPER"
kv "Target dir" "$DEST_DIR"

step "1/4" "Preparing theme assets"
if [[ "$SKIP_BUILD" == "true" ]]; then
    info "Skipping build (using prebuilt dist/${THEME_NAME})"
else
    BUILD_CMD=(
        python3 "${SCRIPT_DIR}/build.py"
        --resolution "$RESOLUTION"
        --items "$ITEMS"
        --lang "$LANG_CODE"
        --theme "$THEME_MODE"
        --output "$BUILD_DIR"
    )

    if [[ -n "$WALLPAPER" ]]; then
        BUILD_CMD+=(--wallpaper "$WALLPAPER")
    fi

    if [[ "$NO_SAVE" == "true" ]]; then
        BUILD_CMD+=(--no-save)
    fi

    info "Rendering Liquid Glass theme..."
    run_as_user "${BUILD_CMD[@]}" | sed "s/^/      ${DIM}/; s/$/${RESET}/"
fi

if [[ ! -f "${BUILD_DIR}/theme.txt" ]]; then
    err "Missing ${BUILD_DIR}/theme.txt — build did not complete."
    exit 1
fi
ok "Theme assets ready"

step "2/4" "Installing theme files"
mkdir -p "$DEST_DIR"
rm -rf "${DEST_DIR:?}/"*
cp -r "${BUILD_DIR}/." "$DEST_DIR/"
ok "Copied theme to $DEST_DIR"

if [[ -f "$COMPLETION_SRC" && -d /etc/bash_completion.d ]]; then
    cp "$COMPLETION_SRC" "$COMPLETION_DEST"
    chmod 644 "$COMPLETION_DEST"
    ok "Installed Bash tab-completion ($COMPLETION_DEST)"
fi

ZSH_COMPLETION_DIR="$(detect_zsh_completion_dir || true)"
if [[ -f "$ZSH_COMPLETION_SRC" && -n "$ZSH_COMPLETION_DIR" ]]; then
    ZSH_COMPLETION_DEST="${ZSH_COMPLETION_DIR}/_liquid-glass-grub"
    cp "$ZSH_COMPLETION_SRC" "$ZSH_COMPLETION_DEST"
    chmod 644 "$ZSH_COMPLETION_DEST"

    # Remove stale copy from /usr/share/zsh/site-functions if installed to a different dir
    if [[ "$ZSH_COMPLETION_DEST" != "/usr/share/zsh/site-functions/_liquid-glass-grub" && -f "/usr/share/zsh/site-functions/_liquid-glass-grub" ]]; then
        rm -f "/usr/share/zsh/site-functions/_liquid-glass-grub"
    fi

    clear_zsh_compdump
    ok "Installed Zsh tab-completion ($ZSH_COMPLETION_DEST)"
fi

step "3/4" "Updating /etc/default/grub"
cp "$GRUB_DEFAULT_FILE" "$BACKUP_FILE"
ok "Backup saved to $BACKUP_FILE"

set_grub_var "GRUB_THEME" "\"${DEST_DIR}/theme.txt\""
set_grub_var "GRUB_GFXMODE" "${RESOLUTION},auto"
ok "Set GRUB_THEME=\"${DEST_DIR}/theme.txt\""
ok "Set GRUB_GFXMODE=${RESOLUTION},auto"

step "4/4" "Regenerating GRUB config"
run_grub_update

printf "\n"
printf "  ${GREEN}╭───────────────────────────────────────────╮${RESET}\n"
printf "  ${GREEN}│${RESET}  ${BOLD}Installation complete!${RESET}                   ${GREEN}│${RESET}\n"
printf "  ${GREEN}╰───────────────────────────────────────────╯${RESET}\n"
printf "\n"
printf "  ${BOLD}Next steps:${RESET}\n"
printf "    ${CYAN}·${RESET} Reboot to see your new Liquid Glass GRUB menu.\n"
printf "    ${CYAN}·${RESET} Optional (dual-boot): ${DIM}sudo ./scripts/setup-entries.sh --dry-run${RESET} ${DIM}(rename Windows/BIOS & enable icons)${RESET}\n"
printf "    ${CYAN}·${RESET} Rollback anytime:     ${DIM}sudo ./install.sh --uninstall${RESET}\n"
printf "\n"
