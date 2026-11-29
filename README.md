# AI Library / আমার তথ্যভান্ডার

A free, public document library that any AI can read.

- **Site:** https://shobdomondol357-netizen.github.io/ai-library/
- **For AI agents:** https://shobdomondol357-netizen.github.io/ai-library/llms.txt
- **Machine index:** https://shobdomondol357-netizen.github.io/ai-library/data/index.json

## How it works

| Part | What it does |
| --- | --- |
| `build.py` | Generates the static site from `data/documents.json` |
| `add_doc.py` | Extracts text, uploads the file to the `library` release, updates metadata, builds, commits, pushes |
| `data/documents.json` | Source of truth: one entry per document |
| `text/` | Plain-text version of every document (what AI reads) |
| `chunks/` | The same text split into ~20k-character pieces |
| `docs/` | One HTML page per document |
| `llms.txt`, `llms-full.txt` | AI-oriented indexes |
| `data/index.json`, `data/search.json` | JSON indexes |

## Add a document

```bash
python3 add_doc.py myfile.pdf --title "শিরোনাম" --desc "ছোট বিবরণ" --tags "বই,শিক্ষা"
```

Files go to the GitHub release tagged `library` (up to 2 GB each), so they never
bloat the git history. Text is extracted with `pdftotext` / unzip for Office and
EPUB formats.

## Rebuild only

```bash
python3 build.py
```

No server, no database, no cost: GitHub Pages serves the site and GitHub
Releases stores the files.
