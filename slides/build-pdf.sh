#!/usr/bin/env bash
# Converte um slide HTML (padrão 1280×720) em PDF usando Gotenberg (Chromium).
# Docs: https://gotenberg.dev/docs/convert-with-chromium/convert-html-to-pdf
#
# Uso:
#   ./build-pdf.sh [entrada.html] [saida.pdf]
#
# Comportamento:
#   - Usa um Gotenberg já em execução em $GOTENBERG_URL (default localhost:3000).
#   - Se não houver, sobe um container efêmero via Docker e o encerra ao final.
#
# Variáveis de ambiente:
#   GOTENBERG_URL    (default http://localhost:3000)
#   GOTENBERG_IMAGE  (default gotenberg/gotenberg:8)

set -euo pipefail
cd "$(dirname "$0")"

IN="${1:-proposta-etapa1.html}"
OUT="${2:-${IN%.html}.pdf}"
GOTENBERG_URL="${GOTENBERG_URL:-http://localhost:3000}"
GOTENBERG_IMAGE="${GOTENBERG_IMAGE:-gotenberg/gotenberg:8}"

[ -f "$IN" ] || { echo "ERRO: arquivo '$IN' não encontrado." >&2; exit 1; }

reachable() { curl -sf -o /dev/null "${GOTENBERG_URL}/health"; }

STARTED_CID=""
cleanup() {
  if [ -n "$STARTED_CID" ]; then
    echo ">> Encerrando Gotenberg ($STARTED_CID)"
    docker stop "$STARTED_CID" >/dev/null 2>&1 || true
  fi
}
trap cleanup EXIT

# 1) Sobe o Gotenberg se ainda não estiver acessível.
if ! reachable; then
  if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
    echo ">> Gotenberg não encontrado; subindo container ($GOTENBERG_IMAGE)..."
    STARTED_CID="$(docker run -d --rm -p 3000:3000 "$GOTENBERG_IMAGE")"
    echo -n ">> Aguardando health"
    for _ in $(seq 1 30); do
      if reachable; then echo " — pronto."; break; fi
      echo -n "."; sleep 1
    done
  fi
fi

if ! reachable; then
  cat >&2 <<EOF
ERRO: Gotenberg não está acessível em ${GOTENBERG_URL}.
Inicie o serviço manualmente e rode de novo, por exemplo:

  docker run --rm -p 3000:3000 ${GOTENBERG_IMAGE}
  # ou: docker compose up -d   (usa o docker-compose.yml desta pasta)

Depois: ./build-pdf.sh "${IN}" "${OUT}"
EOF
  exit 1
fi

# 2) Converte. O arquivo é enviado como 'index.html' (exigência do Gotenberg).
#    preferCssPageSize honra o @page { size: 1280px 720px } do nosso CSS.
echo ">> Convertendo '$IN' -> '$OUT' via Gotenberg (${GOTENBERG_URL})"
curl -sf --request POST "${GOTENBERG_URL}/forms/chromium/convert/html" \
  --form "files=@${IN};filename=index.html" \
  --form "preferCssPageSize=true" \
  --form "printBackground=true" \
  --form "marginTop=0" --form "marginBottom=0" \
  --form "marginLeft=0" --form "marginRight=0" \
  -o "$OUT"

echo ">> PDF gerado: $OUT"
