"""Export a Markdown revision sheet to styled HTML + PDF.

Usage:
    python scripts/export_fiche.py fiches/uml2/ch1-cas-utilisation.md [--no-pdf]

PDF engines tried in order: weasyprint, headless Chrome/Edge, pandoc.
Mermaid blocks render in the HTML (needs internet the first time); in the PDF they render
when Chrome/Edge is used, otherwise they stay as code.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from common import utf8_console

CSS = """
:root{--bg:#ffffff;--fg:#1b1b1f;--muted:#5f6068;--accent:#1f5fbf;--soft:#eef3fb;--warn:#b3261e;--warnbg:#fdecea;--line:#dcdde3;--code:#f4f4f6}
@media screen and (prefers-color-scheme:dark){:root{--bg:#141417;--fg:#e9e9ee;--muted:#a3a3ad;--accent:#7aa7ff;--soft:#1d2533;--warn:#ff8a80;--warnbg:#3a1f1d;--line:#2f3038;--code:#1f2026}}
@page{size:A4;margin:14mm 13mm}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font:10.5pt/1.45 "Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif;margin:0;padding:20px 16px}
main{max-width:820px;margin:auto}
h1{font-size:19pt;margin:0 0 4px;color:var(--accent);border-bottom:3px solid var(--accent);padding-bottom:4px}
h2{font-size:13pt;margin:16px 0 6px;color:var(--accent);break-after:avoid}
h3{font-size:11pt;margin:12px 0 4px;break-after:avoid}
p,li{margin:3px 0}
table{border-collapse:collapse;width:100%;margin:6px 0;font-size:9.5pt;break-inside:avoid}
th{background:var(--soft);text-align:left}
td,th{border:1px solid var(--line);padding:4px 6px;vertical-align:top}
code{background:var(--code);padding:1px 4px;border-radius:3px;font:9.5pt Consolas,"Cascadia Code",monospace}
pre{background:var(--code);padding:8px 10px;border-radius:6px;overflow-x:auto;break-inside:avoid;border-left:3px solid var(--accent)}
pre code{padding:0;background:none}
blockquote{margin:6px 0;padding:6px 10px;background:var(--soft);border-left:4px solid var(--accent);border-radius:4px}
blockquote.piege{background:var(--warnbg);border-left-color:var(--warn)}
.mermaid{text-align:center;margin:8px 0;break-inside:avoid}
.meta{color:var(--muted);font-size:9pt;margin-bottom:10px}
"""

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "google-chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge", "chrome",
]

MERMAID_JS = ('<script src="https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.min.js"></script>'
              '<script>if(window.mermaid){mermaid.initialize({startOnLoad:true,theme:'
              '(matchMedia("(prefers-color-scheme: dark)").matches?"dark":"default")});}</script>')


def to_html(md_text, title):
    import markdown
    mermaid_blocks = []

    def stash(m):
        mermaid_blocks.append(m.group(1))
        return f"\n\nMERMAIDBLOCK{len(mermaid_blocks) - 1}\n\n"

    md_text = re.sub(r"```mermaid\s*\n(.*?)```", stash, md_text, flags=re.S)
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists", "attr_list"])
    for i, src in enumerate(mermaid_blocks):
        body = body.replace(f"<p>MERMAIDBLOCK{i}</p>", f'<pre class="mermaid">{html.escape(src)}</pre>')
    body = re.sub(r"<blockquote>(\s*<p>\s*(?:⚠️|❌|Piège|PIÈGE|Piege))", r'<blockquote class="piege">\1', body)
    script = MERMAID_JS if mermaid_blocks else ""
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f"<title>{html.escape(title)}</title><style>{CSS}</style>{script}</head>"
            f"<body><main>{body}</main></body></html>"), bool(mermaid_blocks)


def pdf_weasyprint(html_path, pdf_path):
    try:
        from weasyprint import HTML
    except Exception:
        return False
    HTML(filename=str(html_path)).write_pdf(str(pdf_path))
    return True


def pdf_browser(html_path, pdf_path):
    for b in BROWSERS:
        exe = b if Path(b).exists() else shutil.which(b)
        if not exe:
            continue
        with tempfile.TemporaryDirectory() as profile:
            cmd = [exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                   f"--user-data-dir={profile}", "--virtual-time-budget=8000",
                   f"--print-to-pdf={pdf_path}", html_path.resolve().as_uri()]
            try:
                subprocess.run(cmd, capture_output=True, timeout=90)
            except (subprocess.TimeoutExpired, OSError):
                continue
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            return True
    return False


def pdf_pandoc(md_path, pdf_path):
    if not shutil.which("pandoc"):
        return False
    r = subprocess.run(["pandoc", str(md_path), "-o", str(pdf_path)], capture_output=True)
    return r.returncode == 0


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("markdown_file")
    ap.add_argument("--no-pdf", action="store_true")
    args = ap.parse_args()

    md_path = Path(args.markdown_file).resolve()
    if not md_path.exists():
        sys.exit(f"Fichier introuvable: {md_path}")
    text = md_path.read_text(encoding="utf-8")
    m = re.search(r"^#\s+(.+)$", text, flags=re.M)
    page, _ = to_html(text, m.group(1).strip() if m else md_path.stem)
    html_path = md_path.with_suffix(".html")
    html_path.write_text(page, encoding="utf-8")
    print(f"HTML: {html_path}")
    if args.no_pdf:
        return
    pdf_path = md_path.with_suffix(".pdf")
    if pdf_path.exists():
        os.remove(pdf_path)
    for name, fn, src in (("weasyprint", pdf_weasyprint, html_path), ("chrome/edge", pdf_browser, html_path),
                          ("pandoc", pdf_pandoc, md_path)):
        try:
            if fn(src, pdf_path):
                print(f"PDF:  {pdf_path} (via {name})")
                return
        except Exception as exc:
            print(f"   {name} a échoué: {exc}")
    print("PDF non généré: installe Chrome/Edge, weasyprint ou pandoc. Le HTML s'imprime aussi en PDF (Ctrl+P).")
    sys.exit(2)


if __name__ == "__main__":
    main()
