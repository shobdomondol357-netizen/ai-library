#!/bin/sh
# OCR a scanned PDF with Tesseract (Bengali + English).
# usage: ocr_pdf.sh input.pdf output.txt [dpi]
set -e
PDF="$1"
OUT="$2"
DPI="${3:-200}"
WORK="/tmp/ocr-$$"
mkdir -p "$WORK"
echo "render start $(date)" >> "$OUT.log"
pdftoppm -r "$DPI" -gray -png "$PDF" "$WORK/p"
echo "render done $(date)" >> "$OUT.log"
: > "$OUT"
total=$(ls "$WORK"/p-*.png | wc -l)
i=0
for f in $(ls "$WORK"/p-*.png | sort -V); do
  i=$((i+1))
  printf '\n\n===== পৃষ্ঠা %s =====\n\n' "$i" >> "$OUT"
  tesseract "$f" - -l ben+eng --psm 3 -c preserve_interword_spaces=1 2>/dev/null >> "$OUT" || true
  rm -f "$f"
  if [ $((i % 20)) -eq 0 ]; then echo "$i/$total $(date)" >> "$OUT.log"; fi
done
echo "done $total $(date)" >> "$OUT.log"
rm -rf "$WORK"
