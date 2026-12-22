#!/usr/bin/env bash
set -euo pipefail

GRUB_CFG="/boot/grub/grub.cfg"
GRUB_DEFAULT_FILE="/etc/default/grub"
LINUX_10_FILE="/etc/grub.d/10_linux"
CUSTOM_FILE="/etc/grub.d/40_custom"
OS_PROBER_FILE="/etc/grub.d/30_os-prober"
UEFI_FILE="/etc/grub.d/30_uefi-firmware"

BACKUP_DIR="/var/backups/liquid-glass-grub"
MARKER_BEGIN="# >>> liquid-glass-grub custom entries >>>"
MARKER_END="# <<< liquid-glass-grub custom entries <<<"

WINDOWS_LABEL="Windows 11"
BIOS_LABEL="BIOS"
DRY_RUN="false"
UNDO="false"

usage() {
    cat <<EOF
Uso: sudo ./scripts/setup-entries.sh [opções]

Renomeia com segurança as entradas UEFI usando /etc/grub.d/40_custom:
  - Windows Boot Manager -> "Windows 11" (--class windows)
  - UEFI Firmware Settings -> "BIOS" (--class efi)
Adiciona --class submenu em /etc/grub.d/10_linux para exibir o ícone em Opções avançadas.
Ajusta GRUB_TIMEOUT_STYLE=menu e define Windows 11 como padrão (GRUB_DEFAULT=<índice>).

Opções:
  --windows-label "NOME"   Nome exibido para o Windows (default: "Windows 11")
  --bios-label "NOME"      Nome exibido para o firmware (default: "BIOS")
  --dry-run                Mostra exatamente o que seria alterado, sem gravar nada
  --undo                   Restaura 40_custom, reativa os-prober/uefi e atualiza o GRUB
  -h, --help               Mostra esta ajuda
EOF
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --windows-label)
            WINDOWS_LABEL="$2"
            shift 2
            ;;
        --bios-label)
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
            echo "Opção desconhecida: $1" >&2
            usage
            exit 1
            ;;
    esac
done

set_grub_var() {
    local key="$1"
    local value="$2"

    if grep -qE "^#?${key}=" "$GRUB_DEFAULT_FILE"; then
        sed -i "s|^#\?${key}=.*|${key}=${value}|" "$GRUB_DEFAULT_FILE"
    else
        echo "${key}=${value}" >> "$GRUB_DEFAULT_FILE"
    fi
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
    print(f"Aviso: linha de submenu não encontrada em {path}", file=sys.stderr)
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
    r"menuentry\s+'[^']*Windows[^']*'[^{]*\{(.*?)\n\}",
    re.IGNORECASE | re.DOTALL,
)
match = pattern.search(cfg)

if not match:
    sys.exit(1)

body = match.group(1).strip("\n")
print(body)
PY
}

if [[ "$EUID" -ne 0 ]]; then
    echo "Este script precisa rodar como root. Use: sudo ./scripts/setup-entries.sh" >&2
    exit 1
fi

if [[ "$UNDO" == "true" ]]; then
    echo "Revertendo alterações de entradas..."

    if [[ -f "$CUSTOM_FILE" ]]; then
        strip_managed_block "$CUSTOM_FILE"
    fi

    if [[ -f "$LINUX_10_FILE" ]]; then
        unpatch_submenu_class "$LINUX_10_FILE"
    fi

    [[ -f "$OS_PROBER_FILE" ]] && chmod +x "$OS_PROBER_FILE"
    [[ -f "$UEFI_FILE" ]] && chmod +x "$UEFI_FILE"

    update-grub
    echo "Reversão concluída. Entradas atuais:"
    grep -E "^menuentry |^submenu " "$GRUB_CFG" | nl -v 0
    exit 0
fi

if [[ ! -f "$GRUB_CFG" ]]; then
    echo "Erro: $GRUB_CFG não encontrado." >&2
    exit 1
fi

if ! WINDOWS_BODY="$(extract_windows_body)"; then
    echo "Erro: não foi possível localizar a entrada do Windows em $GRUB_CFG." >&2
    echo "Certifique-se de que /etc/grub.d/30_os-prober está executável e rode sudo update-grub antes." >&2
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

if [[ "$DRY_RUN" == "true" ]]; then
    echo "=== [DRY-RUN] Bloco que será adicionado em $CUSTOM_FILE ==="
    echo "$NEW_BLOCK"
    echo ""
    echo "=== [DRY-RUN] Permissões e chaves alteradas ==="
    echo "Adicionar '--class submenu' na linha de submenu em $LINUX_10_FILE (ícone de Opções avançadas)"
    echo "chmod -x $OS_PROBER_FILE $UEFI_FILE"
    echo "GRUB_TIMEOUT_STYLE=menu"
    echo "GRUB_DEFAULT=<índice exato de '${WINDOWS_LABEL}'>"
    exit 0
fi

mkdir -p "$BACKUP_DIR"
STAMP="$(date +%Y%m%d-%H%M%S)"
cp "$CUSTOM_FILE" "${BACKUP_DIR}/40_custom.bak.${STAMP}"
cp "$GRUB_DEFAULT_FILE" "${BACKUP_DIR}/grub.bak.${STAMP}"
[[ -f "$LINUX_10_FILE" ]] && cp "$LINUX_10_FILE" "${BACKUP_DIR}/10_linux.bak.${STAMP}"
echo "Backups salvos em: $BACKUP_DIR"

if [[ -f "$LINUX_10_FILE" ]]; then
    patch_submenu_class "$LINUX_10_FILE"
fi

strip_managed_block "$CUSTOM_FILE"
printf "\n%s\n" "$NEW_BLOCK" >> "$CUSTOM_FILE"
chmod +x "$CUSTOM_FILE"

[[ -f "$OS_PROBER_FILE" ]] && chmod -x "$OS_PROBER_FILE"
[[ -f "$UEFI_FILE" ]] && chmod -x "$UEFI_FILE"

set_grub_var "GRUB_TIMEOUT_STYLE" "menu"

update-grub

WIN_INDEX="$(grep -E "^menuentry |^submenu " "$GRUB_CFG" | nl -v 0 | grep -F "'${WINDOWS_LABEL}'" | awk '{print $1}' | head -n 1 || true)"

if [[ -n "$WIN_INDEX" ]]; then
    set_grub_var "GRUB_DEFAULT" "$WIN_INDEX"
    update-grub
    echo "Padrão definido para '${WINDOWS_LABEL}' (GRUB_DEFAULT=${WIN_INDEX})."
else
    echo "Aviso: não consegui detectar automaticamente o índice de '${WINDOWS_LABEL}'. Confira abaixo:" >&2
fi

echo ""
echo "Entradas finais do GRUB:"
grep -E "^menuentry |^submenu " "$GRUB_CFG" | nl -v 0
echo ""
echo "Para reverter a qualquer momento: sudo ./scripts/setup-entries.sh --undo"
