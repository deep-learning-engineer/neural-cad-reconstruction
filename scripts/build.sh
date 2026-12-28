#!/usr/bin/env bash
# Сборка дипломной работы: Markdown -> DOCX

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -d "$SCRIPT_DIR/../docs/thesis" ]; then
  REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
elif [ -d "$SCRIPT_DIR/../../docs/thesis" ]; then
  REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
else
  echo "Ошибка: не найдена папка docs/thesis относительно $SCRIPT_DIR" >&2
  exit 1
fi

THESIS_DIR="$REPO_ROOT/docs/thesis"

if [ -f "$SCRIPT_DIR/postprocess.py" ]; then
  HELPER_DIR="$SCRIPT_DIR"
elif [ -f "$SCRIPT_DIR/thesis/postprocess.py" ]; then
  HELPER_DIR="$SCRIPT_DIR/thesis"
elif [ -f "$REPO_ROOT/scripts/thesis/postprocess.py" ]; then
  HELPER_DIR="$REPO_ROOT/scripts/thesis"
else
  echo "Ошибка: не найден postprocess.py" >&2
  exit 1
fi

# проверки окружения
if ! command -v pandoc >/dev/null 2>&1; then
  echo "Ошибка: pandoc не установлен." >&2
  echo "Установите: https://pandoc.org/installing.html" >&2
  exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Ошибка: python3 не установлен." >&2
  exit 1
fi

if ! python3 -c "import docx" 2>/dev/null; then
  echo "Ошибка: пакет python-docx не установлен." >&2
  echo "Установите: pip install python-docx" >&2
  exit 1
fi

if ! command -v pandoc-crossref >/dev/null 2>&1; then
  echo "Предупреждение: pandoc-crossref не найден. Автонумерация рисунков и таблиц будет недоступна." >&2
fi

OUT_ARG="${1:-$THESIS_DIR/Диплом.docx}"

case "$OUT_ARG" in
  /*|[A-Za-z]:[\\/]*)
    OUT_ABS="$OUT_ARG"
    ;;
  *)
    OUT_ABS="$PWD/$OUT_ARG"
    ;;
esac

OUT_DIR="$(dirname "$OUT_ABS")"
OUT_BASE="$(basename "$OUT_ABS")"
mkdir -p "$OUT_DIR"
OUT="$(cd "$OUT_DIR" && pwd)/$OUT_BASE"

cd "$THESIS_DIR"

# сбор исходников по порядку
shopt -s nullglob
MD_FILES=( [0-9][0-9]_*.md )
shopt -u nullglob

if [ ${#MD_FILES[@]} -eq 0 ]; then
  echo "Ошибка: в $THESIS_DIR не найдено файлов вида NN_*.md" >&2
  echo "Пример: 00_introduction.md, 10_requirements.md, 99_appendix_a.md" >&2
  exit 1
fi

echo "Собираемые файлы (в порядке сборки):"
printf '  %s\n' "${MD_FILES[@]}"

# сборка Pandoc
PANDOC_ARGS=(
  "${MD_FILES[@]}"
  -o "$OUT"
  --number-sections
  --toc
  --toc-depth=2
  --metadata-file="$HELPER_DIR/crossref_config.yaml"
  --from=markdown+pipe_tables+raw_tex
  --to=docx
)

if command -v pandoc-crossref >/dev/null 2>&1; then
  PANDOC_ARGS+=(--filter pandoc-crossref)
fi

pandoc "${PANDOC_ARGS[@]}"

# постобработка python-docx
python3 "$HELPER_DIR/postprocess.py" "$OUT"

echo "Собрано: $OUT"
echo "Откройте в Word, обновите поле оглавления (Ctrl+A, F9)."
