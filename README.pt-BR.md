[English](README.md) · **Português (BR)**

# liquid-glass-grub

Tema **GRUB 2** inspirado no visual **Liquid Glass (iOS 26)** — com refração óptica nas bordas, dispersão cromática sutil, blur fosco, reflexo especular Fresnel, ícones minimalistas brancos e teclas de atalho em mini-pílulas de vidro.

Como o motor gráfico do GRUB não possui shaders nem blur em tempo real, este projeto inclui um **gerador em Python (Pillow puro)** que pré-renderiza a óptica do vidro diretamente sobre **qualquer wallpaper e resolução** da sua escolha, garantindo alinhamento pixel a pixel com o `theme.txt`.

![Preview do tema liquid-glass-grub](assets/preview.png)

## Requisitos

- Linux com **GRUB 2** (Ubuntu, Zorin OS, Debian, Fedora, Arch, etc.)
- `python3` + **Pillow** (`python3-pil` / `pip install pillow`)

## Instalação rápida

```bash
git clone https://github.com/jotavital/liquid-glass-grub.git
cd liquid-glass-grub
sudo ./install.sh
```

O instalador:
1. Gera o tema na resolução configurada (padrão `1920x1080`, `4` itens, `pt`).
2. Faz backup datado de `/etc/default/grub`.
3. Instala os arquivos em `/usr/share/grub/themes/liquid-glass/` (ou `/boot/grub/themes` / `/boot/grub2/themes`).
4. Configura `GRUB_THEME` e `GRUB_GFXMODE=<res>,auto`.
5. Executa `update-grub` / `grub-mkconfig`.

## Opcional: renomear Windows / UEFI e ativar ícones (dual-boot)

O `install.sh` instala apenas o **tema visual** — ele **não** altera os nomes das entradas do menu nem adiciona classes de ícone. Para renomear `Windows Boot Manager` → `Windows 11`, `UEFI Firmware Settings` → `BIOS` e exibir o ícone em `Opções avançadas` (adicionando `--class submenu` em `/etc/grub.d/10_linux`) de forma reversível, rode este passo opcional:

```bash
# 1. Simular sem alterar nada
sudo ./scripts/setup-entries.sh --dry-run

# 2. Aplicar (faz backup em /var/backups/liquid-glass-grub/)
sudo ./scripts/setup-entries.sh

# Reverter a qualquer momento
sudo ./scripts/setup-entries.sh --undo
```

> **Dica:** o script configura automaticamente `GRUB_TIMEOUT_STYLE=menu` para garantir que o menu continue visível após desativar `30_os-prober`, e define `GRUB_DEFAULT` para o índice exato do `Windows 11`.

## Personalização (wallpaper, resolução, itens e idioma)

Passe as flags diretamente para o `install.sh` ou gere antes com `build.py`:

```bash
# Exemplo: wallpaper próprio, monitor 2K, 3 itens no menu e idioma inglês
sudo ./install.sh \
  --wallpaper ~/Imagens/meu-wallpaper.png \
  --resolution 2560x1440 \
  --items 3 \
  --lang en
```

Para apenas gerar e visualizar uma prévia antes de instalar:

```bash
python3 build.py \
  --wallpaper ~/Imagens/meu-wallpaper.png \
  --resolution 1920x1080 \
  --items 4 \
  --lang pt \
  --output dist/liquid-glass \
  --preview preview.png
```

### Flags disponíveis (`build.py` e `install.sh`)

| Flag | Padrão | Descrição |
| --- | --- | --- |
| `--wallpaper` | auto / preset | Caminho de imagem ou ID salvo na biblioteca (abre seletor interativo `↑`/`↓` se omitido) |
| `--resolution` | `1920x1080` | Resolução nativa do monitor (`LARGURAxALTURA`) |
| `--items` | `4` | Quantidade de itens no menu (ajusta a altura do card de vidro) |
| `--lang` | `pt` | Idioma dos textos da tela (`pt` ou `en`) |
| `--theme` | `auto` | Modo de contraste (`auto` detecta pela luminância do wallpaper, ou force `dark` / `light`) |
| `--list-wallpapers` | — | Lista os wallpapers salvos na biblioteca local e sai |
| `--remove-wallpaper` | — | Remove um wallpaper salvo por ID ou índice |
| `--no-save` | — | Não salva o wallpaper usado na biblioteca local |
| `--font-regular` | auto | Arquivo `.ttf` personalizado para os rótulos estáticos dos atalhos no `background.png` (`build.py`) |
| `--font-semibold` | auto | Arquivo `.ttf` personalizado para o cabeçalho e teclas estáticas no `background.png` (`build.py`) |
| `--preview` | — | Salva uma imagem PNG fiel 1:1 antes de instalar (`build.py`) |
| `--ventoy` | — | Gera um pacote próprio para Ventoy (`themes/liquid-glass` + `ventoy.json`, teclas do Ventoy, sem barra de timeout) (`build.py`) |
| `--ventoy-dir` | auto | Caminho do pendrive Ventoy montado para cópia interativa (`build.py`) |
| `--skip-build` | — | Instala diretamente o conteúdo já gerado em `dist/liquid-glass` (`install.sh`) |

## Suporte a Ventoy (Pendrive Multiboot)

Gere um pacote Liquid Glass adaptado para o **Ventoy** (card centralizado sem pílula/barra de timeout, teclas `↑ ↓ Enter F2 F5` do Ventoy e `ventoy.json` pronto com `menu_class` para exibir ícones automaticamente nas suas ISOs):

![Preview Ventoy do liquid-glass-grub](assets/preview-ventoy.png)

```bash
python3 build.py --ventoy --resolution 1920x1080 --items 4 --lang pt
```

Se houver um pendrive Ventoy montado (ou informado via `--ventoy-dir /media/$USER/Ventoy`), o script pede confirmação antes de copiar para `/ventoy/themes/liquid-glass/` e fazer o merge seguro do `ventoy.json` (criando backup automático caso você já tenha um `ventoy.json`). Se recusar ou não houver pendrive conectado, ele exibe os comandos exatos de cópia manual.

## Biblioteca de Wallpapers Salvos

Todo wallpaper personalizado que compila com sucesso é salvo automaticamente em `~/.local/share/liquid-glass-grub/wallpapers/` (deduplicado por SHA-256, fora do Git). Ao rodar `sudo ./install.sh` ou `python3 build.py` sem `--wallpaper`, abre um menu interativo com setas (`↑`/`↓`) para escolher qualquer wallpaper já usado, mesmo que você tenha apagado o arquivo original.

```bash
# Listar wallpapers salvos
./install.sh --list-wallpapers

# Reconstruir usando um ID salvo (ou índice)
sudo ./install.sh --wallpaper sunset-ridge-8b2f10

# Remover um wallpaper salvo
./install.sh --remove-wallpaper sunset-ridge-8b2f10
```

## Instalar com agente de IA (Claude Code, Antigravity/AGY, Codex)

Este repositório inclui o playbook [AGENT_INSTALL.md](AGENT_INSTALL.md) com verificação de ambiente, build seguro e entrega dos comandos `sudo`. Cole este prompt no seu agente dentro da pasta do repositório:

```text
Read AGENT_INSTALL.md and install liquid-glass-grub tailored to my screen resolution, number of GRUB menu items, and wallpaper. Generate a preview for me to approve before running any sudo command.
```

## Desinstalação

```bash
sudo ./install.sh --uninstall
```

## Limitações conhecidas do GRUB 2

- **Sem animações fluidas:** ao navegar com as setas, a pílula de vidro pula instantaneamente de uma linha para a outra.
- **Resolução fixa:** como o efeito de vidro é pré-renderizado no `background.png`, o tema precisa ser gerado na resolução exata usada em `GRUB_GFXMODE`.
- **Contador dinâmico:** o GRUB 2 suporta apenas `%d` (segundos restantes) no texto da contagem regressiva — não exibe dinamicamente o nome do sistema selecionado.
- **Fonte padrão do GRUB nos textos dinâmicos:** no GRUB 2.12 com UEFI Secure Boot ativado, o `shim_lock` bloqueia arquivos `.pf2` externos não assinados (CVE-2022-2601). Por isso, os itens dinâmicos do menu e a contagem regressiva usam intencionalmente a fonte nativa do GRUB para máxima compatibilidade. Os elementos estáticos pré-renderizados no `background.png` (cabeçalho e teclas) continuam usando a fonte Inter / TTF do sistema.

## Licença

[MIT](LICENSE)
