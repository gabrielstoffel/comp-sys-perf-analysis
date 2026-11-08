#!/usr/bin/env bash
# Renderiza um deck Marp: slides.md -> HTML -> PDF, ao lado do fonte.
#
# Uso:
#   ./build.sh [entrada.slides.md]
#
# Cadeia: arquivo de conteúdo (Markdown) -> HTML -> PDF. O caminho reprodutível
# do projeto é `nix run .#slides` (Marp vindo do nixpkgs travado). Este script é
# a alternativa local, usando o Marp CLI via `npx` quando o Nix não está à mão
# (p. ex. no dev box). Para o PDF, o Marp usa um Chromium headless; defina
# CHROME_PATH se o navegador não for encontrado automaticamente.

set -euo pipefail
cd "$(dirname "$0")"

# Fonte padrão: o deck da Etapa 2.
IN="${1:-parcial-etapa2.slides.md}"

if [ ! -f "$IN" ]; then
  echo "ERRO: arquivo '$IN' não encontrado." >&2
  exit 1
fi

# Tira a extensão Marp para os dois arquivos saírem com o mesmo nome-base.
BASE="${IN%.slides.md}"
BASE="${BASE%.md}"

# Escolhe o invocador do Marp: binário no PATH, senão npx.
if command -v marp >/dev/null 2>&1; then
  MARP=(marp)
elif command -v npx >/dev/null 2>&1; then
  MARP=(npx --yes @marp-team/marp-cli@latest)
else
  echo "ERRO: nem 'marp' nem 'npx' no PATH." >&2
  echo "Prefira o caminho reprodutível: nix run .#slides" >&2
  exit 1
fi

# 1) Markdown -> HTML.
echo ">> HTML: $IN -> $BASE.html"
"${MARP[@]}" --html --allow-local-files "$IN" -o "$BASE.html"

# 2) Markdown -> PDF (uma página por slide).
# Marp usa um Chromium headless para o PDF. Em WSL/Linux mínimo o sandbox de
# namespace do Chromium costuma não estar disponível; CHROME_NO_SANDBOX é a
# chave oficial do Marp para esse caso. Defina CHROME_PATH se o navegador não
# for encontrado automaticamente.
export CHROME_NO_SANDBOX="true"
echo ">> PDF:  $IN -> $BASE.pdf"
"${MARP[@]}" --html --allow-local-files --pdf "$IN" -o "$BASE.pdf"

echo ">> gerados: $BASE.html e $BASE.pdf"
