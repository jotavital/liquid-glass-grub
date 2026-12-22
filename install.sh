#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
THEME_NAME="liquid-glass"
GRUB_DEFAULT_FILE="/etc/default/grub"

WALLPAPER=""
RESOLUTION="1920x1080"
ITEMS="4"
LANG_CODE="pt"
THEME_PARENT_DIR=""
UNINSTALL="false"
SKIP_BUILD="false"

usage() {
    cat <<EOF
Uso: sudo ./install.sh [opções]

Opções:
  --wallpaper CAMINHO   Imagem de fundo personalizada (default: assets/wallpaper.png)
  --resolution LxA      Resolução do tema e GRUB_GFXMODE (default: 1920x1080)
  --items N             Número de itens visíveis no menu (default: 4)
  --lang pt|en          Idioma dos textos da tela (default: pt)
  --theme-dir DIR       Pasta pai de temas do GRUB (auto-detectada)
  --skip-build          Instala o conteúdo já gerado em dist/liquid-glass
  --uninstall           Remove o tema e restaura as chaves anteriores
  -h, --help            Mostra esta ajuda
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --wallpaper)
            WALLPAPER="$2"
            shift 2
            ;;
        --resolution)
            RESOLUTION="$2"
            shift 2
            ;;
        --items)
            ITEMS="$2"
            shift 2
            ;;
        --lang)
            LANG_CODE="$2"
            shift 2
            ;;
        --theme-dir)
            THEME_PARENT_DIR="$2"
            shift 2
            ;;
        --skip-build)
            SKIP_BUILD="true"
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
            echo "Opção desconhecida: $1" >&2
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

run_grub_update() {
    if command -v update-grub >/dev/null 2>&1; then
        update-grub
        return
    fi

    if command -v grub-mkconfig >/dev/null 2>&1 && [[ -d /boot/grub ]]; then
        grub-mkconfig -o /boot/grub/grub.cfg
        return
    fi

    if command -v grub2-mkconfig >/dev/null 2>&1 && [[ -d /boot/grub2 ]]; then
        grub2-mkconfig -o /boot/grub2/grub.cfg
        return
    fi

    echo "Aviso: não encontrei update-grub, grub-mkconfig nem grub2-mkconfig." >&2
    echo "Rode manualmente o comando de atualização do GRUB da sua distro." >&2
}

set_grub_var() {
    local key="$1"
    local value="$2"

    if grep -qE "^#?${key}=" "$GRUB_DEFAULT_FILE"; then
        sed -i "s|^#\?${key}=.*|${key}=${value}|" "$GRUB_DEFAULT_FILE"
    else
        echo "${key}=${value}" >> "$GRUB_DEFAULT_FILE"
    fi
}

if [[ "$EUID" -ne 0 ]]; then
    echo "Este script precisa rodar como root. Use: sudo ./install.sh" >&2
    exit 1
fi

DEST_PARENT="$(detect_theme_dir)"
DEST_DIR="${DEST_PARENT}/${THEME_NAME}"
BACKUP_FILE="${GRUB_DEFAULT_FILE}.liquid-glass.bak.$(date +%Y%m%d-%H%M%S)"

if [[ "$UNINSTALL" == "true" ]]; then
    if [[ -d "$DEST_DIR" ]]; then
        rm -rf "$DEST_DIR"
        echo "Tema removido de: $DEST_DIR"
    fi

    if [[ -f "$GRUB_DEFAULT_FILE" ]]; then
        cp "$GRUB_DEFAULT_FILE" "$BACKUP_FILE"
        sed -i '/^GRUB_THEME=.*liquid-glass/d' "$GRUB_DEFAULT_FILE"
        echo "Backup salvo em: $BACKUP_FILE"
    fi

    run_grub_update
    echo "Desinstalação concluída."
    exit 0
fi

BUILD_DIR="${SCRIPT_DIR}/dist/${THEME_NAME}"

if [[ "$SKIP_BUILD" != "true" ]]; then
    BUILD_CMD=(
        python3 "${SCRIPT_DIR}/build.py"
        --resolution "$RESOLUTION"
        --items "$ITEMS"
        --lang "$LANG_CODE"
        --output "$BUILD_DIR"
    )

    if [[ -n "$WALLPAPER" ]]; then
        BUILD_CMD+=(--wallpaper "$WALLPAPER")
    fi

    # Build using the invoking user when run via sudo so permissions stay tidy
    if [[ -n "${SUDO_USER:-}" ]]; then
        sudo -u "$SUDO_USER" "${BUILD_CMD[@]}"
    else
        "${BUILD_CMD[@]}"
    fi
fi

if [[ ! -f "${BUILD_DIR}/theme.txt" ]]; then
    echo "Erro: ${BUILD_DIR}/theme.txt não encontrado." >&2
    exit 1
fi

mkdir -p "$DEST_DIR"
rm -rf "${DEST_DIR:?}/"*
cp -r "${BUILD_DIR}/." "$DEST_DIR/"
echo "Tema copiado para: $DEST_DIR"

cp "$GRUB_DEFAULT_FILE" "$BACKUP_FILE"
echo "Backup salvo em: $BACKUP_FILE"

set_grub_var "GRUB_THEME" "\"${DEST_DIR}/theme.txt\""
set_grub_var "GRUB_GFXMODE" "${RESOLUTION},auto"

run_grub_update

echo ""
echo "Instalação concluída!"
echo "Reinicie o computador para visualizar o tema Liquid Glass no GRUB."
