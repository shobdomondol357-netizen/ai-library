#!/bin/sh
# Resumable OCR: one text file per page, so a restart picks up where it stopped.
# usage: ocr_pages.sh input.pdf outdir total_pages
PDF="$1"
OUTDIR="$2"
TOTAL="${3:-9999}"
mkdir -p "$OUTDIR"
i=1
while [ "$i" -le "$TOTAL" ]; do
  f=$(printf "%s/%04d.txt" "$OUTDIR" "$i")
  if [ -s "$f" ]; then i=$((i+1)); continue; fi
  if pdftoppm -f "$i" -l "$i" -r 200 -gray -singlefile "$PDF" "$OUTDIR/tmp-$i" 2>/dev/null; then
    tesseract "$OUTDIR/tmp-$i.pgm" - -l ben+eng --psm 3 -c preserve_interword_spaces=1 2>/dev/null > "$f" || true
    rm -f "$OUTDIR/tmp-$i.pgm"
  fi
  if [ $((i % 10)) -eq 0 ]; then echo "$i/$TOTAL $(date +%H:%M)" >> "$OUTDIR/progress.log"; fi
  i=$((i+1))
done
echo "DONE $TOTAL $(date +%H:%M)" >> "$OUTDIR/progress.log"
