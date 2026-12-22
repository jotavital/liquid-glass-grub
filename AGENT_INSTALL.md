# Guia de Instalação para Agentes de IA (CLI)

Este arquivo instrui agentes de IA (Claude Code, Antigravity/AGY, Codex ou similares) a gerar e instalar o **liquid-glass-grub** de forma segura e determinística no PC do usuário.

## Regras de segurança

- **Nunca** execute `sudo`, modifique `/etc/default/grub` ou `/etc/grub.d/*` sem aprovação explícita do usuário.
- **Nunca** edite `/etc/grub.d/10_linux` ou `/boot/grub/grub.cfg` diretamente.
- Sempre gere uma prévia PNG antes de sugerir a instalação.
- Nunca chute o UUID da partição EFI do Windows — use sempre `scripts/setup-entries.sh`.

## Passo 1 — Inspecionar o ambiente do usuário

Execute em modo leitura:

```bash
python3 -c "import PIL; print('Pillow OK')"
command -v grub-mkfont || command -v grub2-mkfont
ls -d /usr/share/grub/themes /boot/grub/themes /boot/grub2/themes 2>/dev/null
cat /etc/default/grub | grep -E '^(#)?GRUB_(DEFAULT|TIMEOUT|TIMEOUT_STYLE|GFXMODE|THEME)='
```

Descubra também:
1. A resolução nativa do monitor (pergunte se não conseguir detectar via `xrandr`/`wlr-randr`).
2. Quantos itens de primeiro nível aparecem no GRUB (padrão seguro: `4`). Se `sudo` estiver disponível com permissão do usuário, conte com:
   `sudo grep -E "^menuentry |^submenu " /boot/grub/grub.cfg | wc -l`
3. Se o usuário quer usar o wallpaper padrão (`assets/wallpaper.png`) ou uma imagem própria.
4. O idioma desejado (`pt` ou `en`).

Se faltar `Pillow` ou `grub-mkfont`, informe o comando adequado para a distro:
- Debian / Ubuntu / Zorin: `sudo apt install python3-pil grub-common`
- Fedora: `sudo dnf install python3-pillow grub2-tools`
- Arch: `sudo pacman -S python-pillow grub`

## Passo 2 — Gerar o tema e a prévia (sem `sudo`)

```bash
python3 build.py \
  --wallpaper <CAMINHO_DO_WALLPAPER> \
  --resolution <LARGURAxALTURA> \
  --items <N_ITENS> \
  --lang <pt|en> \
  --output dist/liquid-glass \
  --preview preview_local.png
```

Valide antes de prosseguir:
- `dist/liquid-glass/theme.txt`, `background.png`, `select_bkg_{w,c,e}.png`, `progress_bar_{w,c,e}.png`, `progress_highlight_{w,c,e}.png`, `icons/*.png` e `*.pf2` existem.
- Mostre `preview_local.png` ao usuário (ou indique o caminho) e peça aprovação visual.

## Passo 3 — Instalação (com aprovação do usuário)

Como a instalação exige `sudo`, peça ao usuário para rodar (ou execute somente se autorizado):

```bash
sudo ./install.sh --skip-build --resolution <LARGURAxALTURA>
```

Se o usuário quiser renomear entradas UEFI (ex.: `Windows Boot Manager` → `Windows 11` e `UEFI Firmware Settings` → `BIOS`), recomende sempre rodar primeiro em modo simulação:

```bash
sudo ./scripts/setup-entries.sh --dry-run
sudo ./scripts/setup-entries.sh
```

## Passo 4 — Verificação final e rollback

- Confirme que `GRUB_THEME` aponta para `.../liquid-glass/theme.txt` e `GRUB_GFXMODE=<LARGURAxALTURA>,auto` em `/etc/default/grub`.
- Informe como reverter caso necessário:
  - Tema: `sudo ./install.sh --uninstall`
  - Entradas customizadas: `sudo ./scripts/setup-entries.sh --undo`
