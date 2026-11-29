#!/bin/sh
# Resumable OCR with batched rendering (pdftoppm seeks once per batch).
# usage: ocr_batch.sh input.pdf outdir total_pages
PDF="$1"
OUTDIR="$2"
TOTAL="${3:-9999}"
BATCH=25
WORK="$OUTDIR/.work"
mkdir -p "$OUTDIR" "$WORK"
start=1
while [ "$start" -le "$TOTAL" ]; do
  end=$((start + BATCH - 1))
  [ "$end" -gt "$TOTAL" ] && end="$TOTAL"
  pdftoppm -f "$start" -l "$end" -r 200 -gray "$PDF" "$WORK/p" 2>/dev/null || true
  for f in "$WORK"/p-*.pgm; do
    [ -e "$f" ] || continue
    n=$(basename "$f" .pgm | sed 's/^p-//')
    n=$((10#$n))
    out=$(printf "%s/%04d.txt" "$OUTDIR" "$n")
    if [ ! -s "$out" ]; then
      tesseract "$f" - -l ben+eng --psm 3 -c preserve_interword_spaces=1 2>/dev/null > "$out" || true
    fi
  done
  rm -f "$WORK"/p-*.pgm
  echo "$end/$TOTAL $(date +%H:%M)" >> "$OUTDIR/progress.log"
  start=$((end + 1))
done
echo "DONE $TOTAL $(date +%H:%M)" >> "$OUTDIR/progress.log"
