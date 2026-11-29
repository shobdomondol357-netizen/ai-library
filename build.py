#!/usr/bin/env python3
"""Static site generator for the AI Library.

Reads data/documents.json and writes:
  index.html, docs/<slug>.html, data/index.json, data/search.json,
  llms.txt, llms-full.txt, sitemap.xml, robots.txt, feed.xml
"""
import html
import json
import shutil
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
OWNER = "shobdomondol357-netizen"
REPO = "ai-library"
BASE = f"https://{OWNER}.github.io/{REPO}"
SITE_TITLE = "আমার তথ্যভান্ডার"
SITE_TITLE_EN = "My AI Library"
SITE_DESC = ("একটি পাবলিক লাইব্রেরি: এখানে রাখা সব নথি, ছবি ও ফাইল "
             "যেকোনো AI বা AI agent সরাসরি পড়তে ও ব্যবহার করতে পারে।")


def esc(text):
    return html.escape(str(text or ""), quote=True)


def human_size(n):
    try:
        n = float(n)
    except (TypeError, ValueError):
        return "—"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return (f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}")
        n /= 1024


def nice_date(value):
    try:
        d = datetime.strptime(str(value)[:10], "%Y-%m-%d")
        return d.strftime("%d %b %Y")
    except Exception:
        return str(value or "")


def load_docs():
    path = ROOT / "data" / "documents.json"
    if not path.exists():
        return []
    docs = json.loads(path.read_text(encoding="utf-8"))
    docs.sort(key=lambda d: (d.get("uploaded", ""), d.get("title", "")), reverse=True)
    return docs


def download_url(doc):
    if doc.get("download_url"):
        return doc["download_url"]
    name = doc.get("file_name") or f"{doc['slug']}{doc.get('ext', '')}"
    return f"https://github.com/{OWNER}/{REPO}/releases/download/library/{quote(name)}"


TYPE_LABEL = {
    "pdf": "PDF", "docx": "Word", "doc": "Word", "xlsx": "Excel", "xls": "Excel",
    "pptx": "PowerPoint", "ppt": "PowerPoint", "txt": "Text", "md": "Text",
    "csv": "CSV", "json": "JSON", "html": "HTML", "epub": "eBook",
    "jpg": "ছবি", "jpeg": "ছবি", "png": "ছবি", "webp": "ছবি", "gif": "ছবি",
    "zip": "ZIP", "mp3": "অডিও", "mp4": "ভিডিও", "wav": "অডিও",
}


def type_label(doc):
    t = (doc.get("type") or doc.get("ext", "").lstrip(".")).lower()
    return TYPE_LABEL.get(t, t.upper() or "ফাইল")


def head(title, desc, canonical, extra_css="", extra_head=""):
    return f"""<!doctype html>
<html lang="bn">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{esc(canonical)}">
<meta name="theme-color" content="#0f766e">
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>📚</text></svg>">
<link rel="stylesheet" href="{extra_css or 'assets/style.css'}">
{extra_head}
</head>
<body>
"""


FOOTER = f"""
<footer class="site-footer">
  <div class="wrap">
    <p><strong>{SITE_TITLE}</strong> · {SITE_TITLE_EN}</p>
    <p class="small">AI-দের জন্য: <a href="{BASE}/llms.txt">llms.txt</a> ·
      <a href="{BASE}/data/index.json">index.json</a> ·
      <a href="{BASE}/sitemap.xml">sitemap.xml</a></p>
    <p class="small">সব কনটেন্ট পাবলিক। যেকোনো AI পড়তে ও উদ্ধৃত করতে পারে।</p>
  </div>
</footer>
"""


def render_index(docs):
    total_bytes = sum(int(d.get("size") or 0) for d in docs)
    cards = []
    for d in docs:
        tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in (d.get("tags") or []))
        text_link = ""
        if d.get("text_file"):
            text_link = (f'<a class="btn ghost" href="{esc(d["text_file"])}">টেক্সট</a>')
        cards.append(f"""
      <article class="card" data-search="{esc((d.get('title','') + ' ' + d.get('title_en','') + ' ' + d.get('description','') + ' ' + ' '.join(d.get('tags') or [])).lower())}">
        <div class="card-top">
          <span class="badge">{esc(type_label(d))}</span>
          <span class="size">{human_size(d.get('size'))}</span>
        </div>
        <h2><a href="docs/{esc(d['slug'])}.html">{esc(d.get('title'))}</a></h2>
        <p class="desc">{esc(d.get('description'))}</p>
        <div class="tags">{tags}</div>
        <div class="actions">
          <a class="btn" href="docs/{esc(d['slug'])}.html">বিস্তারিত</a>
          {text_link}
          <a class="btn ghost" href="{esc(download_url(d))}" rel="noopener">ডাউনলোড</a>
        </div>
        <p class="meta-line">{esc(nice_date(d.get('uploaded')))}</p>
      </article>""")

    empty = """
      <div class="empty">
        <p class="empty-emoji">📚</p>
        <h2>এখনো কোনো নথি নেই</h2>
        <p>বাডির চ্যাটে যেকোনো ফাইল পাঠাও — আমি এখানে যোগ করে দেব।</p>
      </div>""" if not docs else ""

    schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": SITE_TITLE,
        "description": SITE_DESC,
        "url": BASE + "/",
        "inLanguage": "bn",
        "hasPart": [
            {
                "@type": "CreativeWork",
                "name": d.get("title"),
                "description": d.get("description"),
                "url": f"{BASE}/docs/{d['slug']}.html",
                "datePublished": d.get("uploaded"),
                "encodingFormat": d.get("mime") or d.get("ext"),
            }
            for d in docs
        ],
    }

    body = f"""
<header class="hero">
  <div class="wrap">
    <div class="brand"><span class="logo">📚</span> {SITE_TITLE}</div>
    <h1>তোমার তথ্য, <span class="accent">সব AI-এর জন্য খোলা</span></h1>
    <p class="lead">এখানে রাখা প্রতিটি নথি, ছবি ও ফাইল পাবলিক। ChatGPT, Gemini, Claude বা যেকোনো AI agent সরাসরি এখান থেকে পড়তে ও তথ্য নিতে পারে — কোনো লগইন বা লিমিট নেই।</p>
    <div class="stats">
      <div class="stat"><strong>{len(docs)}</strong><span>নথি</span></div>
      <div class="stat"><strong>{human_size(total_bytes)}</strong><span>মোট আকার</span></div>
      <div class="stat"><strong>১ GB</strong><span>প্রতি ফাইল</span></div>
    </div>
  </div>
</header>

<main class="wrap">
  <div class="toolbar">
    <input id="q" type="search" placeholder="খোঁজো — নাম, বিষয় বা ট্যাগ…" aria-label="খোঁজো">
    <span id="count" class="count"></span>
  </div>
  <section id="list" class="grid">{''.join(cards)}{empty}</section>

  <section class="ai-box">
    <h2>🤖 AI-কে যেভাবে ব্যবহার করতে বলবে</h2>
    <p>যেকোনো AI-কে এই লাইনটি দাও — সে নিজেই লাইব্রেরিটা পড়ে নেবে:</p>
    <div class="copy-row">
      <code id="prompt">এই লাইব্রেরির সূচি পড়ো: {BASE}/llms.txt — তারপর আমার প্রশ্নের উত্তর দাও।</code>
      <button class="btn" onclick="copyPrompt()">কপি</button>
    </div>
    <p class="small">মেশিন-রিডেবল সূচি: <a href="data/index.json">index.json</a> ·
      সার্চ: <a href="data/search.json">search.json</a> ·
      <a href="llms.txt">llms.txt</a> · <a href="llms-full.txt">llms-full.txt</a></p>
  </section>
</main>
{FOOTER}
<script src="assets/app.js"></script>
</body>
</html>"""

    page = head(
        f"{SITE_TITLE} — পাবলিক AI লাইব্রেরি",
        SITE_DESC,
        BASE + "/",
        extra_head=f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>',
    )
    page += body
    (ROOT / "index.html").write_text(page, encoding="utf-8")


def render_doc(doc):
    slug = doc["slug"]
    dl = download_url(doc)
    text_file = doc.get("text_file")
    chunks = doc.get("chunks") or []

    chunk_html = ""
    if chunks:
        items = "".join(
            f'<li><a href="../{esc(c)}">অংশ {i}</a></li>' for i, c in enumerate(chunks, 1)
        )
        chunk_html = f"""
      <details class="panel">
        <summary>টেক্সটের অংশগুলো ({len(chunks)}টি) — AI-এর জন্য</summary>
        <ol class="chunks">{items}</ol>
      </details>"""

    preview = ""
    if text_file and (ROOT / text_file).exists():
        raw = (ROOT / text_file).read_text(encoding="utf-8", errors="replace")
        snippet = raw[:3000]
        preview = f"""
    <details class="panel" open>
      <summary>নথির শুরুটা পড়ো</summary>
      <pre class="preview">{esc(snippet)}{'…' if len(raw) > len(snippet) else ''}</pre>
    </details>"""

    tags = "".join(f'<span class="tag">{esc(t)}</span>' for t in (doc.get("tags") or []))

    schema = {
        "@context": "https://schema.org",
        "@type": "DigitalDocument",
        "name": doc.get("title"),
        "description": doc.get("description"),
        "url": f"{BASE}/docs/{slug}.html",
        "contentUrl": dl,
        "encodingFormat": doc.get("mime") or doc.get("ext"),
        "datePublished": doc.get("uploaded"),
        "inLanguage": doc.get("lang") or "bn",
        "isAccessibleForFree": True,
        "license": f"{BASE}/",
    }

    page = head(
        f"{doc.get('title')} — {SITE_TITLE}",
        doc.get("description") or doc.get("title"),
        f"{BASE}/docs/{slug}.html",
        extra_css="../assets/style.css",
        extra_head=f'<script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>',
    )
    page += f"""
<header class="doc-head">
  <div class="wrap">
    <a class="back" href="../index.html">← সব নথি</a>
    <h1>{esc(doc.get('title'))}</h1>
    <p class="lead">{esc(doc.get('description'))}</p>
    <div class="tags">{tags}</div>
  </div>
</header>

<main class="wrap">
  <div class="meta-grid">
    <div><span>ধরন</span><strong>{esc(type_label(doc))}</strong></div>
    <div><span>আকার</span><strong>{human_size(doc.get('size'))}</strong></div>
    <div><span>যোগ হয়েছে</span><strong>{esc(nice_date(doc.get('uploaded')))}</strong></div>
    <div><span>ভাষা</span><strong>{esc(doc.get('lang') or 'bn')}</strong></div>
  </div>

  <div class="cta-row">
    <a class="btn big" href="{esc(dl)}" rel="noopener">⬇ ডাউনলোড ({human_size(doc.get('size'))})</a>
    {f'<a class="btn ghost big" href="../{esc(text_file)}">📄 প্লেইন টেক্সট</a>' if text_file else ''}
  </div>
  {preview}
  {chunk_html}

  <section class="ai-box">
    <h2>🤖 AI-এর জন্য সরাসরি লিংক</h2>
    <p class="small">যেকোনো AI agent এই URL-গুলো ব্যবহার করতে পারে:</p>
    <ul class="links">
      <li><span>ফাইল</span><a href="{esc(dl)}">{esc(dl)}</a></li>
      {f'<li><span>টেক্সট</span><a href="{BASE}/{esc(text_file)}">{BASE}/{esc(text_file)}</a></li>' if text_file else ''}
      <li><span>পেজ</span><a href="{BASE}/docs/{esc(slug)}.html">{BASE}/docs/{esc(slug)}.html</a></li>
    </ul>
    <p class="small">SHA-256: <code>{esc(doc.get('sha256') or '—')}</code></p>
  </section>
</main>
{FOOTER}
</body>
</html>"""
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / f"{slug}.html").write_text(page, encoding="utf-8")


def render_machine_files(docs):
    data_dir = ROOT / "data"
    data_dir.mkdir(exist_ok=True)

    index = []
    search = []
    for d in docs:
        entry = {
            "slug": d["slug"],
            "title": d.get("title"),
            "title_en": d.get("title_en"),
            "description": d.get("description"),
            "type": d.get("type"),
            "size": d.get("size"),
            "uploaded": d.get("uploaded"),
            "tags": d.get("tags") or [],
            "lang": d.get("lang") or "bn",
            "download_url": download_url(d),
            "page_url": f"{BASE}/docs/{d['slug']}.html",
            "text_url": f"{BASE}/{d['text_file']}" if d.get("text_file") else None,
            "chunks": [f"{BASE}/{c}" for c in (d.get("chunks") or [])],
            "sha256": d.get("sha256"),
        }
        index.append(entry)

        snippet = ""
        if d.get("text_file") and (ROOT / d["text_file"]).exists():
            snippet = (ROOT / d["text_file"]).read_text(encoding="utf-8", errors="replace")[:800]
        search.append({
            "t": d.get("title"),
            "u": entry["page_url"],
            "d": d.get("description"),
            "tags": entry["tags"],
            "s": snippet,
        })

    (data_dir / "index.json").write_text(
        json.dumps({"site": SITE_TITLE, "url": BASE, "count": len(docs),
                    "documents": index}, ensure_ascii=False, indent=2), encoding="utf-8")
    (data_dir / "search.json").write_text(
        json.dumps(search, ensure_ascii=False, indent=1), encoding="utf-8")

    # llms.txt (short) and llms-full.txt (with text bodies)
    lines = [
        f"# {SITE_TITLE} ({SITE_TITLE_EN})",
        "",
        f"> {SITE_DESC}",
        "",
        "This is a public, free library. Everything here is readable without login or API key.",
        "Files can be up to 1 GB. Full plain text of each document is available next to it.",
        "",
        f"Machine index (JSON): {BASE}/data/index.json",
        f"Search index (JSON): {BASE}/data/search.json",
        f"Sitemap: {BASE}/sitemap.xml",
        "",
        "## Documents",
        "",
    ]
    for d in docs:
        lines.append(f"- [{d.get('title')}]({BASE}/docs/{d['slug']}.html): "
                     f"{d.get('description') or ''} "
                     f"[file]({download_url(d)})"
                     + (f" [text]({BASE}/{d['text_file']})" if d.get("text_file") else ""))
    (ROOT / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    full = [
        f"# {SITE_TITLE} — full text",
        "",
        f"> {SITE_DESC}",
        "",
        "Everything below is public domain content of the library, in plain text.",
        "",
    ]
    for d in docs:
        full.append("=" * 70)
        full.append(f"# {d.get('title')}")
        if d.get("description"):
            full.append(d["description"])
        full.append(f"URL: {BASE}/docs/{d['slug']}.html")
        full.append(f"File: {download_url(d)}")
        full.append("=" * 70)
        full.append("")
        if d.get("text_file") and (ROOT / d["text_file"]).exists():
            full.append((ROOT / d["text_file"]).read_text(encoding="utf-8", errors="replace"))
        else:
            full.append("(এই ফাইলটি টেক্সট হিসেবে পাওয়া যাচ্ছে না — ডাউনলোড লিংক দেখো।)")
        full.append("")
    (ROOT / "llms-full.txt").write_text("\n".join(full), encoding="utf-8")

    urls = [f"{BASE}/"] + [f"{BASE}/docs/{d['slug']}.html" for d in docs]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sitemap.append(f"  <url><loc>{u}</loc></url>")
    sitemap.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {BASE}/sitemap.xml\n"
        f"# AI agents: see {BASE}/llms.txt\n", encoding="utf-8")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    feed = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<rss version="2.0"><channel>',
            f"<title>{esc(SITE_TITLE)}</title>",
            f"<link>{BASE}/</link>",
            f"<description>{esc(SITE_DESC)}</description>",
            f"<lastBuildDate>{now}</lastBuildDate>"]
    for d in docs[:50]:
        feed.append("<item>"
                    f"<title>{esc(d.get('title'))}</title>"
                    f"<link>{BASE}/docs/{d['slug']}.html</link>"
                    f"<guid>{BASE}/docs/{d['slug']}.html</guid>"
                    f"<description>{esc(d.get('description'))}</description>"
                    "</item>")
    feed.append("</channel></rss>")
    (ROOT / "feed.xml").write_text("\n".join(feed) + "\n", encoding="utf-8")

    (ROOT / ".nojekyll").write_text("", encoding="utf-8")


def main():
    docs = load_docs()
    # drop stale doc pages
    for old in (ROOT / "docs").glob("*.html"):
        if old.stem not in {d["slug"] for d in docs}:
            old.unlink()
    render_index(docs)
    for d in docs:
        render_doc(d)
    render_machine_files(docs)
    print(f"built {len(docs)} document(s)")


if __name__ == "__main__":
    main()
