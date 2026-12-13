#!/usr/bin/env bash
# make-tgz.sh — empacota o diretório de trabalho para a entrega (um .tgz).
#
# O Moodle aceita até 16 MB, então o pacote leva só o necessário para avaliar e
# reproduzir a análise final (cadernos 06 e 07). O resto fica no GitHub:
#   - o histórico do git (.git/);
#   - os testes de unidade (etapa2/src/tests/);
#   - as instâncias que não entram na campanha 3 (só as usadas vão no pacote);
#   - os registros brutos das etapas anteriores (só os da campanha 3 entram);
#   - os arquivos de solução de cada execução (o resultado deles já está em
#     data/processed/; os logs, que o caderno 07 lê, entram);
#   - material de terceiros (references/), o template ACM completo (acmart-primary/),
#     as notas de decisão da Etapa 3, os roteiros de apresentação e .kiro/;
#   - caches e artefatos de compilação.
#
# Uso: scripts/make-tgz.sh [saida.tgz]    (padrão: ../entrega-tf.tgz)
set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-../entrega-tf.tgz}"
NAME="$(basename "$PWD")"
LIMIT_MB=16

# Avisa se há mudanças não commitadas: o tgz reflete a árvore de trabalho.
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "AVISO: há mudanças não commitadas (o tgz leva a árvore de trabalho)." >&2
fi
# Marcas de pendência não podem ir na entrega.
if grep -rn "CONFIRMAR\|PENDENTE" report/*.tex >/dev/null 2>&1; then
  echo "AVISO: report/ ainda tem CONFIRMAR/PENDENTE:" >&2
  grep -rn "CONFIRMAR\|PENDENTE" report/*.tex >&2 || true
fi
# O PDF do relatório precisa existir e ser mais novo que o .tex.
if [ ! -f report/relatorio.pdf ] || [ report/relatorio.tex -nt report/relatorio.pdf ]; then
  echo "AVISO: report/relatorio.pdf não existe ou está mais antigo que relatorio.tex." >&2
fi

# Sessões e instâncias da campanha 3, lidas das tabelas processadas.
read -r -a KEEP_RUNS <<< "$(python3 - <<'EOF'
import csv, glob
runs = set()
for f in glob.glob("data/processed/campaign3-b*/results.csv"):
    runs |= {r["source_run"] for r in csv.DictReader(open(f))}
print(" ".join(sorted(runs)))
EOF
)"
read -r -a KEEP_INSTANCES <<< "$(python3 -c '
import csv, glob
names = set()
for f in glob.glob("data/processed/campaign3-b*/results.csv"):
    names |= {r["instance"] for r in csv.DictReader(open(f))}
print(" ".join(sorted(names)))
')"

EXCLUDES=()
for f in data/raw/orlib/*.txt; do
  inst="$(basename "$f" .txt)"
  [[ " ${KEEP_INSTANCES[*]} " == *" $inst "* ]] || EXCLUDES+=(--exclude="$NAME/$f")
done
for d in data/runs/harness-*; do
  run="$(basename "$d")"
  [[ " ${KEEP_RUNS[*]} " == *" $run "* ]] || EXCLUDES+=(--exclude="$NAME/$d")
done

tar \
    --exclude="$NAME/.git" \
    --exclude="$NAME/etapa2/src/tests" \
    --exclude="$NAME/references" \
    --exclude="$NAME/acmart-primary" \
    --exclude="$NAME/etapa3/decisoes-pos-piloto4d.md" \
    --exclude="$NAME/etapa3/plano-campanha3.md" \
    --exclude="$NAME/etapa3/licoes-etapa2.md" \
    --exclude="$NAME/.kiro" \
    --exclude="$NAME/slides/roteiro-final-etapa3.md" \
    --exclude="$NAME/slides/roteiro-parcial-etapa2.md" \
    "${EXCLUDES[@]}" \
    --exclude="$NAME/data/runs/*/raw/*/solution" \
    --exclude="*:Zone.Identifier" \
    --exclude="__pycache__" --exclude=".pytest_cache" --exclude=".ipynb_checkpoints" \
    --exclude="*.aux" --exclude="*.log" --exclude="*.out" --exclude="*.bbl" \
    --exclude="*.blg" --exclude="*.toc" --exclude="*.fls" --exclude="*.fdb_latexmk" \
    -czf "$OUT" -C .. "$NAME"

SIZE_MB=$(( $(stat -c %s "$OUT") / 1048576 ))
echo "Gerado: $OUT (${SIZE_MB} MiB; sessões brutas: ${#KEEP_RUNS[@]}; instâncias: ${#KEEP_INSTANCES[@]})"
tar -tzf "$OUT" | grep -c . | xargs echo "arquivos:"
if [ "$SIZE_MB" -ge "$LIMIT_MB" ]; then
  echo "AVISO: o pacote passa de ${LIMIT_MB} MB." >&2
fi
