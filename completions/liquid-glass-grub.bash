# Bash tab-completion for liquid-glass-grub scripts

_liquid_glass_saved_wallpapers() {
    local index_file="${XDG_DATA_HOME:-$HOME/.local/share}/liquid-glass-grub/wallpapers/index.json"
    if [[ ! -f "$index_file" ]]; then
        return 0
    fi

    python3 -c '
import json, sys
try:
    data = json.load(open(sys.argv[1], encoding="utf-8"))
    print("\n".join(e.get("id", "") for e in data if isinstance(e, dict) and e.get("id")))
except Exception:
    pass
' "$index_file" 2>/dev/null
}

_liquid_glass_install() {
    local cur prev opts saved
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--wallpaper --resolution --items --lang --theme --theme-dir --list-wallpapers --remove-wallpaper --no-save --skip-build --uninstall --help -h"

    case "$prev" in
        --wallpaper)
            local IFS=$'\n'
            saved="$(_liquid_glass_saved_wallpapers)"
            COMPREPLY=( $(compgen -f -- "$cur") $(compgen -W "$saved" -- "$cur") )
            return 0
            ;;
        --remove-wallpaper)
            local IFS=$'\n'
            saved="$(_liquid_glass_saved_wallpapers)"
            COMPREPLY=( $(compgen -W "$saved" -- "$cur") )
            return 0
            ;;
        --theme-dir)
            local IFS=$'\n'
            COMPREPLY=( $(compgen -d -- "$cur") )
            return 0
            ;;
        --resolution)
            COMPREPLY=( $(compgen -W "1920x1080 2560x1440 3840x2160 1280x720" -- "$cur") )
            return 0
            ;;
        --items)
            COMPREPLY=( $(compgen -W "2 3 4 5 6" -- "$cur") )
            return 0
            ;;
        --lang)
            COMPREPLY=( $(compgen -W "pt en" -- "$cur") )
            return 0
            ;;
        --theme)
            COMPREPLY=( $(compgen -W "auto dark light" -- "$cur") )
            return 0
            ;;
    esac

    COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
}

_liquid_glass_setup_entries() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--windows-label --bios-label --dry-run --undo --help -h"

    case "$prev" in
        --windows-label|--bios-label)
            return 0
            ;;
    esac

    COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
}

_liquid_glass_build() {
    local cur prev opts saved
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--wallpaper --resolution --items --lang --theme --output --preview --ventoy --ventoy-dir --font-regular --font-semibold --list-wallpapers --remove-wallpaper --no-save --help -h"

    case "$prev" in
        --wallpaper)
            local IFS=$'\n'
            saved="$(_liquid_glass_saved_wallpapers)"
            COMPREPLY=( $(compgen -f -- "$cur") $(compgen -W "$saved" -- "$cur") )
            return 0
            ;;
        --remove-wallpaper)
            local IFS=$'\n'
            saved="$(_liquid_glass_saved_wallpapers)"
            COMPREPLY=( $(compgen -W "$saved" -- "$cur") )
            return 0
            ;;
        --preview|--font-regular|--font-semibold)
            local IFS=$'\n'
            COMPREPLY=( $(compgen -f -- "$cur") )
            return 0
            ;;
        --output|--ventoy-dir)
            local IFS=$'\n'
            COMPREPLY=( $(compgen -d -- "$cur") )
            return 0
            ;;
        --resolution)
            COMPREPLY=( $(compgen -W "1920x1080 2560x1440 3840x2160 1280x720" -- "$cur") )
            return 0
            ;;
        --items)
            COMPREPLY=( $(compgen -W "2 3 4 5 6" -- "$cur") )
            return 0
            ;;
        --lang)
            COMPREPLY=( $(compgen -W "pt en" -- "$cur") )
            return 0
            ;;
        --theme)
            COMPREPLY=( $(compgen -W "auto dark light" -- "$cur") )
            return 0
            ;;
    esac

    COMPREPLY=( $(compgen -W "$opts" -- "$cur") )
}

complete -F _liquid_glass_install ./install.sh install.sh
complete -F _liquid_glass_setup_entries ./scripts/setup-entries.sh setup-entries.sh
complete -F _liquid_glass_build ./build.py build.py
