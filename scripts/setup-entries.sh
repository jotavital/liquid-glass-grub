#!/usr/bin/env bash
set -euo pipefail

GRUB_CFG=""
GRUB_DEFAULT_FILE="/etc/default/grub"
LINUX_10_FILE="/etc/grub.d/10_linux"
CUSTOM_FILE="/etc/grub.d/40_custom"
OS_PROBER_FILE="/etc/grub.d/30_os-prober"
UEFI_FILE="/etc/grub.d/30_uefi-firmware"

detect_grub_cfg() {
    for candidate in /boot/grub/grub.cfg /boot/grub2/grub.cfg; do
        if [[ -f "$candidate" ]]; then
            echo "$candidate"
            return
        fi
    done

    if [[ -d /boot/grub2 ]]; then
        echo "/boot/grub2/grub.cfg"
    else
        echo "/boot/grub/grub.cfg"
    fi
}

BACKUP_DIR="/var/backups/liquid-glass-grub"
MARKER_BEGIN="# >>> liquid-glass-grub custom entries >>>"
MARKER_END="# <<< liquid-glass-grub custom entries <<<"

WINDOWS_LABEL="Windows 11"
BIOS_LABEL="BIOS"
DRY_RUN="false"
UNDO="false"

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
    printf "  ${MAGENTA}╭───────────────────────────────────────────────╮${RESET}\n"
    printf "  ${MAGENTA}│${RESET}  ${BOLD}liquid-glass-grub · entries${RESET}                  ${MAGENTA}│${RESET}\n"
    printf "  ${MAGENTA}│${RESET}  ${DIM}Rename dual-boot entries & enable menu icons${RESET} ${MAGENTA}│${RESET}\n"
    printf "  ${MAGENTA}╰───────────────────────────────────────────────╯${RESET}\n"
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
    printf "    ${DIM}%-14s${RESET} %s\n" "$1" "$2"
}

usage() {
    print_banner
    cat <<EOF
  ${BOLD}Usage:${RESET}
    sudo ./scripts/setup-entries.sh [options]

  ${BOLD}What it does:${RESET}
    · Renames Windows Boot Manager → "Windows 11" ${DIM}(--class windows)${RESET}
    · Renames UEFI Firmware Settings → "BIOS" ${DIM}(--class efi)${RESET}
    · Adds ${CYAN}--class submenu${RESET} to ${DIM}10_linux${RESET} for the Advanced options icon
    · Sets ${CYAN}GRUB_TIMEOUT_STYLE=menu${RESET} and ${CYAN}GRUB_DEFAULT${RESET} to the Windows entry

  ${BOLD}Options:${RESET}
    ${CYAN}--windows-label NAME${RESET}   Custom label for Windows ${DIM}(default: "Windows 11")${RESET}
    ${CYAN}--bios-label NAME${RESET}      Custom label for firmware ${DIM}(default: "BIOS")${RESET}
    ${CYAN}--dry-run${RESET}              Preview changes without modifying any files
    ${CYAN}--undo${RESET}                 Restore 40_custom, 10_linux, and re-enable defaults
    ${CYAN}-h, --help${RESET}             Show this help message

EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --windows-label)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --windows-label"
                exit 1
            fi
            WINDOWS_LABEL="$2"
            shift 2
            ;;
        --bios-label)
            if [[ $# -lt 2 ]]; then
                err "Missing value for --bios-label"
                exit 1
            fi
            BIOS_LABEL="$2"
            shift 2
            ;;
        --dry-run)
            DRY_RUN="true"
            shift
            ;;
        --undo)
            UNDO="true"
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

run_grub_update() {
    local tmp_log
    tmp_log="$(mktemp)"

    if command -v update-grub >/dev/null 2>&1; then
        info "Running update-grub..."
        if update-grub >"$tmp_log" 2>&1; then
            sed "s/^/      ${DIM}/; s/$/${RESET}/" "$tmp_log"
            rm -f "$tmp_log"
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
            return
        fi

        sed "s/^/      /" "$tmp_log" >&2
        rm -f "$tmp_log"
        err "grub2-mkconfig failed. Check the output above."
        exit 1
    fi

    rm -f "$tmp_log"
    err "Could not find update-grub, grub-mkconfig, or grub2-mkconfig."
    exit 1
}

print_grub_entries() {
    printf "\n  ${BOLD}GRUB menu entries:${RESET}\n"
    grep -E "^menuentry |^submenu " "$GRUB_CFG" | nl -v 0 | sed -E "s/^[[:space:]]*([0-9]+)[[:space:]]+(menuentry|submenu) ['\"]([^'\"]+)['\"].*/    ${CYAN}\1${RESET}  \3/"
    printf "\n"
}

strip_managed_block() {
    local file="$1"
    python3 - "$file" "$MARKER_BEGIN" "$MARKER_END" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
begin, end = sys.argv[2], sys.argv[3]
text = path.read_text(encoding="utf-8")

while begin in text and end in text:
    start = text.index(begin)
    stop = text.index(end, start) + len(end)
    before = text[:start].rstrip("\n")
    after = text[stop:].lstrip("\n")
    text = f"{before}\n\n{after}\n" if after else f"{before}\n"

path.write_text(text, encoding="utf-8")
PY
}

patch_submenu_class() {
    local file="$1"
    python3 - "$file" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
target = r"\$menuentry_id_option 'gnulinux-advanced-"
patched = r"--class submenu \$menuentry_id_option 'gnulinux-advanced-"
text = path.read_text(encoding="utf-8")

if patched in text:
    sys.exit(0)

if target not in text:
    print(f"Warning: submenu line not found in {path}", file=sys.stderr)
    sys.exit(0)

path.write_text(text.replace(target, patched, 1), encoding="utf-8")
PY
}

unpatch_submenu_class() {
    local file="$1"
    python3 - "$file" <<'PY'
import sys
from pathlib import Path

path = Path(sys.argv[1])
target = r"\$menuentry_id_option 'gnulinux-advanced-"
patched = r"--class submenu \$menuentry_id_option 'gnulinux-advanced-"
text = path.read_text(encoding="utf-8")

if patched not in text:
    sys.exit(0)

path.write_text(text.replace(patched, target, 1), encoding="utf-8")
PY
}

extract_windows_body() {
    python3 - "$GRUB_CFG" <<'PY'
import re
import sys
from pathlib import Path

cfg = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace")
pattern = re.compile(
    r"menuentry\s+['\"][^'\"]*Windows[^'\"]*['\"][^{]*\{(.*?)\n\}",
    re.IGNORECASE | re.DOTALL,
)
match = pattern.search(cfg)

if not match:
    sys.exit(1)

body = match.group(1).strip("\n")
print(body)
PY
}

if [[ "$WINDOWS_LABEL" == *"'"* || "$BIOS_LABEL" == *"'"* ]]; then
    print_banner
    err "Labels cannot contain single quotes (')."
    exit 1
fi

if [[ "$EUID" -ne 0 ]]; then
    print_banner
    err "Root privileges are required. Please run: sudo ./scripts/setup-entries.sh"
    exit 1
fi

GRUB_CFG="$(detect_grub_cfg)"

print_banner

if [[ "$UNDO" == "true" ]]; then
    kv "Action" "Undo custom entries"
    kv "Targets" "40_custom, 10_linux, 30_os-prober, 30_uefi-firmware"

    step "1/3" "Removing custom entries block"
    if [[ -f "$CUSTOM_FILE" ]]; then
        strip_managed_block "$CUSTOM_FILE"
        ok "Cleaned $CUSTOM_FILE"
    fi

    if [[ -f "$LINUX_10_FILE" ]]; then
        unpatch_submenu_class "$LINUX_10_FILE"
        ok "Restored submenu line in $LINUX_10_FILE"
    fi

    step "2/3" "Re-enabling default GRUB scripts"
    [[ -f "$OS_PROBER_FILE" ]] && chmod +x "$OS_PROBER_FILE" && ok "Re-enabled $OS_PROBER_FILE"
    [[ -f "$UEFI_FILE" ]] && chmod +x "$UEFI_FILE" && ok "Re-enabled $UEFI_FILE"

    step "3/3" "Regenerating GRUB config"
    run_grub_update
    ok "GRUB configuration updated"

    print_grub_entries
    printf "  ${GREEN}${BOLD}Done!${RESET} Default GRUB entries have been restored.\n\n"
    exit 0
fi

if [[ ! -f "$GRUB_CFG" ]]; then
    err "$GRUB_CFG not found."
    exit 1
fi

if ! WINDOWS_BODY="$(extract_windows_body)"; then
    err "Could not find a Windows entry in $GRUB_CFG."
    info "Make sure $OS_PROBER_FILE is executable and run: sudo update-grub"
    printf "\n"
    exit 1
fi

NEW_BLOCK=$(cat <<EOF
${MARKER_BEGIN}
menuentry '${WINDOWS_LABEL}' --class windows --class os \$menuentry_id_option 'custom-windows-11' {
${WINDOWS_BODY}
}

if [ "\$grub_platform" = "efi" ]; then
	fwsetup --is-supported
	if [ "\$?" = 0 ]; then
		menuentry '${BIOS_LABEL}' --class efi \$menuentry_id_option 'custom-uefi-bios' {
			fwsetup
		}
	fi
fi
${MARKER_END}
EOF
)

kv "Windows label" "$WINDOWS_LABEL"
kv "BIOS label" "$BIOS_LABEL"
kv "Submenu icon" "Enabled (--class submenu)"

if [[ "$DRY_RUN" == "true" ]]; then
    step "DRY-RUN" "Preview of changes (no files will be modified)"

    printf "\n    ${BOLD}Block to add in %s:${RESET}\n" "$CUSTOM_FILE"
    printf "%s\n" "$NEW_BLOCK" | sed "s/^/      ${DIM}/; s/$/${RESET}/"

    printf "\n    ${BOLD}Planned system changes:${RESET}\n"
    info "Backup $CUSTOM_FILE, $GRUB_DEFAULT_FILE, and $LINUX_10_FILE to $BACKUP_DIR"
    info "Add '--class submenu' to submenu line in $LINUX_10_FILE"
    info "Disable $OS_PROBER_FILE and $UEFI_FILE (chmod -x)"
    info "Set GRUB_TIMEOUT_STYLE=menu"
    info "Set GRUB_DEFAULT=<detected index of '${WINDOWS_LABEL}'>"

    printf "\n  ${YELLOW}${BOLD}Dry run complete.${RESET} Apply with: ${DIM}sudo ./scripts/setup-entries.sh${RESET}\n\n"
    exit 0
fi

step "1/4" "Backing up and updating GRUB scripts"
mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
cp "$CUSTOM_FILE" "${BACKUP_DIR}/40_custom.bak.${STAMP}"
cp "$GRUB_DEFAULT_FILE" "${BACKUP_DIR}/grub.bak.${STAMP}"
[[ -f "$LINUX_10_FILE" ]] && cp "$LINUX_10_FILE" "${BACKUP_DIR}/10_linux.bak.${STAMP}"
ok "Backups saved to $BACKUP_DIR"

if [[ -f "$LINUX_10_FILE" ]]; then
    patch_submenu_class "$LINUX_10_FILE"
    ok "Added --class submenu in $LINUX_10_FILE"
fi

strip_managed_block "$CUSTOM_FILE"
printf "\n%s\n" "$NEW_BLOCK" >> "$CUSTOM_FILE"
chmod +x "$CUSTOM_FILE"
ok "Updated $CUSTOM_FILE"

step "2/4" "Disabling duplicate entries & enabling menu"
[[ -f "$OS_PROBER_FILE" ]] && chmod -x "$OS_PROBER_FILE" && ok "Disabled $OS_PROBER_FILE"
[[ -f "$UEFI_FILE" ]] && chmod -x "$UEFI_FILE" && ok "Disabled $UEFI_FILE"

set_grub_var "GRUB_TIMEOUT_STYLE" "menu"
ok "Set GRUB_TIMEOUT_STYLE=menu"

step "3/4" "Regenerating GRUB config & detecting default entry"
run_grub_update
ok "Initial grub.cfg generated"

WIN_INDEX="$(grep -E "^menuentry |^submenu " "$GRUB_CFG" | nl -v 0 | grep -F "'${WINDOWS_LABEL}'" | awk '{print $1}' | head -n 1 || true)"

step "4/4" "Setting default boot entry"
if [[ -n "$WIN_INDEX" ]]; then
    set_grub_var "GRUB_DEFAULT" "$WIN_INDEX"
    ok "Set GRUB_DEFAULT=${WIN_INDEX} (${WINDOWS_LABEL})"
    run_grub_update
    ok "Final GRUB configuration updated"
else
    warn "Could not auto-detect index for '${WINDOWS_LABEL}'. Check the list below."
fi

print_grub_entries

printf "  ${GREEN}╭───────────────────────────────────────────────╮${RESET}\n"
printf "  ${GREEN}│${RESET}  ${BOLD}Entries configured successfully!${RESET}             ${GREEN}│${RESET}\n"
printf "  ${GREEN}╰───────────────────────────────────────────────╯${RESET}\n"
printf "\n"
printf "  ${BOLD}Next steps:${RESET}\n"
printf "    ${CYAN}·${RESET} Reboot to see the updated names and icons.\n"
printf "    ${CYAN}·${RESET} Rollback anytime: ${DIM}sudo ./scripts/setup-entries.sh --undo${RESET}\n"
printf "\n"
