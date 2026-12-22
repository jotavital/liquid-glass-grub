# Bash tab-completion for liquid-glass-grub scripts

_liquid_glass_install() {
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--wallpaper --resolution --items --lang --theme --theme-dir --skip-build --uninstall --help -h"

    case "$prev" in
        --wallpaper)
            COMPREPLY=( $(compgen -f -- "$cur") )
            return 0
            ;;
        --theme-dir)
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
    local cur prev opts
    COMPREPLY=()
    cur="${COMP_WORDS[COMP_CWORD]}"
    prev="${COMP_WORDS[COMP_CWORD-1]}"

    opts="--wallpaper --resolution --items --lang --theme --output --preview --font-regular --font-semibold --help -h"

    case "$prev" in
        --wallpaper|--preview|--font-regular|--font-semibold)
            COMPREPLY=( $(compgen -f -- "$cur") )
            return 0
            ;;
        --output)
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
