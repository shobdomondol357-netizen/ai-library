#!/usr/bin/env python3
"""Add a document to the AI Library.

Usage:
  python3 add_doc.py FILE --title "শিরোনাম" [--desc "..."] [--tags "a,b"] [--lang bn] [--no-push]

What it does:
  1. copies the file to uploads/
  2. extracts plain text (pdf/docx/pptx/xlsx/epub/html/txt/md/csv/json)
  3. writes text/<slug>.txt and chunks/<slug>/0001.txt ...
  4. uploads the file to the GitHub release "library"
  5. updates data/documents.json, rebuilds the site, commits and pushes
"""
import argparse
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import zipfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OWNER = "shobdomondol357-netizen"
REPO = "ai-library"
TAG = "library"
MAX_BYTES = int(1.9 * 1024 ** 3)  # GitHub release assets: 2 GiB max
CHUNK = 20000

TEXT_EXT = {".txt", ".md", ".markdown", ".csv", ".json", ".html", ".htm",
            ".xml", ".yaml", ".yml", ".log", ".srt", ".vtt", ".tex"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".heic", ".svg"}


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, capture_output=True, **kw).stdout


def strip_xml(xml):
    xml = re.sub(r"</w:p>|</a:p>|</text:p>", "\n", xml)
    xml = re.sub(r"<w:tab[^>]*/>|<a:tab[^>]*/>", "\t", xml)
    xml = re.sub(r"<w:br[^>]*/>|<a:br[^>]*/>", "\n", xml)
    xml = re.sub(r"<[^>]+>", "", xml)
    return html.unescape(xml)


def extract_zip_text(path, members):
    out = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if any(re.fullmatch(p, name) for p in members):
                out.append(strip_xml(z.read(name).decode("utf-8", "replace")))
    return "\n".join(out)


def text_score(t: str) -> float:
    """Lower is better: little whitespace padding, few one-letter fragments,
    longer words (word splitting is the usual failure mode)."""
    toks = t.split()
    if not toks:
        return 1e9
    single = sum(1 for x in toks if len(x) == 1) / len(toks)
    space = t.count(" ") / max(len(t), 1)
    avg = sum(len(x) for x in toks) / len(toks)
    return 200 * space + 100 * single - 5 * avg + t.count("\ufffd")


def pdf_text(path: Path) -> str:
    """Try pypdf and both pdftotext modes; keep the cleanest text."""
    candidates = []
    try:
        from pypdf import PdfReader  # pure python, best for Bengali PDFs
        reader = PdfReader(str(path))
        candidates.append("".join((p.extract_text() or "") for p in reader.pages))
    except Exception:  # noqa: BLE001
        pass
    for args in (["-enc", "UTF-8"], ["-layout", "-enc", "UTF-8"]):
        r = subprocess.run(["pdftotext", *args, str(path), "-"],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip():
            candidates.append(r.stdout)
    candidates = [c for c in candidates if c and c.strip()]
    if not candidates:
        return ""
    return min(candidates, key=text_score)


def extract_text(path: Path) -> str:
    ext = path.suffix.lower()
    try:
        if ext == ".pdf":
            return pdf_text(path)
        if ext == ".docx":
            return extract_zip_text(path, [r"word/document\.xml", r"word/(footnotes|endnotes)\.xml"])
        if ext == ".pptx":
            return extract_zip_text(path, [r"ppt/slides/slide\d+\.xml", r"ppt/notesSlides/.*\.xml"])
        if ext == ".xlsx":
            raw = extract_zip_text(path, [r"xl/sharedStrings\.xml"])
            return raw
        if ext == ".epub":
            return extract_zip_text(path, [r".*\.(xhtml|html|htm)"])
        if ext in (".html", ".htm"):
            raw = path.read_text(encoding="utf-8", errors="replace")
            raw = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", raw)
            return html.unescape(re.sub(r"<[^>]+>", " ", raw))
        if ext in TEXT_EXT:
            return path.read_text(encoding="utf-8", errors="replace")
    except Exception as exc:  # noqa: BLE001
        print(f"! text extraction failed: {exc}", file=sys.stderr)
    return ""


def clean_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text.strip()


def split_chunks(text: str, size: int = CHUNK):
    chunks, buf = [], ""
    for para in re.split(r"\n\s*\n", text):
        if len(buf) + len(para) + 2 > size and buf:
            chunks.append(buf.strip())
            buf = ""
        while len(para) > size:
            chunks.append(para[:size])
            para = para[size:]
        buf += para + "\n\n"
    if buf.strip():
        chunks.append(buf.strip())
    return chunks


def slugify(text: str, fallback: str) -> str:
    s = text.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    if not s:
        s = re.sub(r"[^a-z0-9]+", "-", fallback.lower()).strip("-")
    return s or "doc"


def unique_slug(base: str, docs) -> str:
    taken = {d["slug"] for d in docs}
    if base not in taken:
        return base
    i = 2
    while f"{base}-{i}" in taken:
        i += 1
    return f"{base}-{i}"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def upload_release(path: Path, asset: str):
    try:
        run(["gh", "release", "view", TAG, "-R", f"{OWNER}/{REPO}"])
    except subprocess.CalledProcessError:
        run(["gh", "release", "create", TAG, "-R", f"{OWNER}/{REPO}",
             "--title", "Library files", "--notes",
             "Original files of the AI Library. Public downloads, no login."])
    run(["gh", "release", "upload", TAG, str(path) + f"#{asset}",
         "-R", f"{OWNER}/{REPO}", "--clobber"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--title", required=True)
    ap.add_argument("--title-en", default="")
    ap.add_argument("--desc", default="")
    ap.add_argument("--tags", default="")
    ap.add_argument("--lang", default="bn")
    ap.add_argument("--text", default="", help="use this text file instead of extracting")
    ap.add_argument("--skip-upload", action="store_true", help="asset is already on the release")
    ap.add_argument("--no-push", action="store_true")
    args = ap.parse_args()

    src = Path(args.file).expanduser().resolve()
    if not src.exists():
        sys.exit(f"no such file: {src}")
    size = src.stat().st_size
    if size > MAX_BYTES:
        sys.exit(f"file is {human(size)} — GitHub allows max 2 GB per file")

    docs_path = ROOT / "data" / "documents.json"
    docs = json.loads(docs_path.read_text(encoding="utf-8")) if docs_path.exists() else []

    slug = unique_slug(slugify(args.title_en or src.stem, src.stem), docs)
    ext = src.suffix.lower()
    asset = f"{slug}{ext}"
    mime_guess = {
        ".pdf": "application/pdf", ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ".epub": "application/epub+zip", ".txt": "text/plain", ".md": "text/markdown",
        ".csv": "text/csv", ".json": "application/json", ".html": "text/html",
    }.get(ext, "application/octet-stream")

    # 1. keep a local copy
    (ROOT / "uploads").mkdir(exist_ok=True)
    local_copy = ROOT / "uploads" / asset
    if src != local_copy:
        shutil.copy2(src, local_copy)

    # 2. text
    print("• extracting text …")
    if args.text:
        text = clean_text(Path(args.text).read_text(encoding="utf-8", errors="replace"))
    else:
        text = clean_text(extract_text(local_copy))
    text_file = None
    chunks = []
    if text:
        (ROOT / "text").mkdir(exist_ok=True)
        tf = ROOT / "text" / f"{slug}.txt"
        tf.write_text(text, encoding="utf-8")
        text_file = f"text/{slug}.txt"
        parts = split_chunks(text)
        cdir = ROOT / "chunks" / slug
        cdir.mkdir(parents=True, exist_ok=True)
        for i, part in enumerate(parts, 1):
            (cdir / f"{i:04d}.txt").write_text(part, encoding="utf-8")
            chunks.append(f"chunks/{slug}/{i:04d}.txt")
        print(f"  {len(text):,} characters → {len(parts)} chunk(s)")
    elif ext in IMAGE_EXT:
        print("  image — no text layer")
    else:
        print("  no text could be extracted")

    # 3. upload to the release
    if not args.skip_upload:
        print("• uploading to GitHub release …")
        upload_release(local_copy, asset)

    # 4. metadata
    entry = {
        "slug": slug,
        "title": args.title,
        "title_en": args.title_en,
        "description": args.desc,
        "type": ext.lstrip("."),
        "ext": ext,
        "mime": mime_guess,
        "size": size,
        "sha256": sha256(local_copy),
        "uploaded": date.today().isoformat(),
        "lang": args.lang,
        "tags": [t.strip() for t in args.tags.split(",") if t.strip()],
        "file_name": asset,
        "download_url": f"https://github.com/{OWNER}/{REPO}/releases/download/{TAG}/{asset}",
        "text_file": text_file,
        "chunks": chunks,
    }
    docs = [d for d in docs if d["slug"] != slug] + [entry]
    docs_path.write_text(json.dumps(docs, ensure_ascii=False, indent=2), encoding="utf-8")

    # 5. build + commit
    run([sys.executable, str(ROOT / "build.py")])
    run(["git", "-C", str(ROOT), "add", "-A"])
    run(["git", "-C", str(ROOT), "commit", "-m", f"Add: {args.title}"])
    if not args.no_push:
        run(["git", "-C", str(ROOT), "push", "origin", "HEAD"])
        print("• pushed")

    print(f"\n✓ https://{OWNER}.github.io/{REPO}/docs/{slug}.html")
    print(f"✓ {entry['download_url']}")


if __name__ == "__main__":
    main()
