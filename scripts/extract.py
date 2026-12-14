"""Extract raw text from course files into knowledge/<matiere>/raw.md.

Usage:
    python scripts/extract.py <matiere|all>
    python scripts/extract.py --check          # show which extractors / OCR engines are available

Supported: PDF (pymupdf), PPTX (python-pptx), DOCX (python-docx), images (OCR),
TXT/MD and source code files. Pages that cannot be read are flagged, never guessed.

No OCR engine? Unreadable pages / diagrams are saved as PNG in knowledge/<m>/_images/.
The course-ingestor agent reads them (vision) and writes knowledge/<m>/vision.md:
    ## knowledge/<m>/_images/<name>.png
    <verbatim transcription>
Re-running this script merges vision.md into raw.md.
"""
import argparse
import datetime as dt
import hashlib
import io
import shutil
import sys
from pathlib import Path

from common import COURS, KNOWLEDGE, ROOT, check_subject, save_json, subjects, utf8_console

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".gif"}
TEXT_EXT = {".txt", ".md"}
CODE_EXT = {
    ".sh": "bash", ".bash": "bash", ".sql": "sql", ".java": "java", ".php": "php",
    ".js": "javascript", ".ts": "typescript", ".html": "html", ".css": "css",
    ".py": "python", ".json": "json", ".xml": "xml", ".c": "c", ".cpp": "cpp",
}
LEGACY_EXT = {".ppt", ".doc", ".odt", ".odp", ".rtf", ".xls", ".xlsx"}
MIN_TEXT_CHARS = 25


class OCR:
    def __init__(self):
        self.engine = None
        self.detail = "aucun moteur OCR"
        self._rapid = None
        self._try_tesseract() or self._try_rapidocr()

    def _try_tesseract(self):
        try:
            import pytesseract
        except ImportError:
            return False
        candidates = [shutil.which("tesseract"),
                      r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                      r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"]
        for exe in filter(None, candidates):
            if Path(exe).exists():
                pytesseract.pytesseract.tesseract_cmd = exe
                try:
                    langs = set(pytesseract.get_languages(config=""))
                except Exception:
                    langs = {"eng"}
                self.lang = "+".join(l for l in ("fra", "eng") if l in langs) or "eng"
                self.engine = "tesseract"
                self.detail = f"tesseract ({self.lang})"
                return True
        return False

    def _try_rapidocr(self):
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:
            return False
        self._rapid = RapidOCR()
        self.engine = "rapidocr"
        self.detail = "rapidocr-onnxruntime"
        return True

    def image_bytes(self, data):
        if not self.engine:
            return None
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            if self.engine == "tesseract":
                import pytesseract
                return pytesseract.image_to_string(img, lang=self.lang).strip()
            result, _ = self._rapid(data)
            return "\n".join(r[1] for r in (result or [])).strip()
        except Exception:
            return None


def meaningful(text):
    return len("".join(text.split())) >= MIN_TEXT_CHARS


def load_vision(out_dir):
    """Transcriptions written by the course-ingestor agent (knowledge/<m>/vision.md), keyed by image path."""
    path = out_dir / "vision.md"
    if not path.exists():
        return {}
    found, key, buf = {}, None, []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## ") and "_images/" in line:
            if key:
                found[key] = "\n".join(buf).strip()
            key, buf = line[3:].strip().strip("`"), []
        elif key:
            buf.append(line)
    if key:
        found[key] = "\n".join(buf).strip()
    return {k: v for k, v in found.items() if v}


class Sink:
    """Saves images that could not be read so Claude can transcribe them by vision."""
    MIN_BYTES = 6000
    READABLE = {"png", "jpg", "jpeg", "gif", "webp"}

    def __init__(self, out_dir, vision):
        self.dir = out_dir / "_images"
        self.vision = vision
        self.seen = {}
        self.source = "x"

    def reset(self):
        if self.dir.exists():
            for f in self.dir.iterdir():
                if f.is_file():
                    f.unlink()
        self.dir.mkdir(parents=True, exist_ok=True)

    def save(self, data, where, ext="png", min_bytes=None):
        ext = ext.lower().lstrip(".")
        if len(data) < (self.MIN_BYTES if min_bytes is None else min_bytes):
            return None
        digest = hashlib.sha1(data).hexdigest()
        if digest in self.seen:
            return self.seen[digest]
        if ext not in self.READABLE:
            try:
                from PIL import Image
                buf = io.BytesIO()
                Image.open(io.BytesIO(data)).convert("RGB").save(buf, "PNG")
                data, ext = buf.getvalue(), "png"
            except Exception:
                return None
        name = f"{self.source}-{where}.{ext}".replace(" ", "_")
        (self.dir / name).write_bytes(data)
        rel = (self.dir / name).relative_to(ROOT).as_posix()
        self.seen[digest] = rel
        return rel

    def marker(self, rel, reason, issues, where, kind):
        """Text for raw.md: the vision transcription if there is one, otherwise a flag."""
        if rel and rel in self.vision:
            return f"**[vision: {rel}]**\n{self.vision[rel]}"
        issues.append({"where": where, "reason": reason, "kind": kind, **({"image": rel} if rel else {})})
        icon = "⚠️ ILLISIBLE" if kind == "unreadable" else "🖼️ FIGURE NON LUE"
        return f"> {icon}: {reason}" + (f" → `{rel}`" if rel else "")


def extract_pdf(path, ocr, sink):
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz
    parts, issues = [], []
    with fitz.open(path) as doc:
        for i, page in enumerate(doc, 1):
            text = page.get_text("text").strip()
            if meaningful(text):
                parts.append(f"## Page {i}\n\n{text}")
                continue
            if page.get_images() or page.get_drawings():
                png = page.get_pixmap(dpi=150).tobytes("png")
                ocr_text = ocr.image_bytes(png)
                if ocr_text and meaningful(ocr_text):
                    parts.append(f"## Page {i} (OCR)\n\n{ocr_text}")
                    continue
                rel = sink.save(png, f"p{i}", min_bytes=0)
                reason = "scan/image sans texte" + ("" if ocr.engine else " (OCR indisponible)")
                parts.append(f"## Page {i}\n\n" + sink.marker(rel, reason, issues, f"p.{i}", "unreadable"))
            else:
                parts.append(f"## Page {i}\n\n> (page vide)")
        count = len(doc)
    return parts, issues, count


def extract_pptx(path, ocr, sink):
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    prs = Presentation(path)
    parts, issues = [], []

    def walk(shapes):
        for shape in shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                yield from walk(shape.shapes)
            else:
                yield shape

    for i, slide in enumerate(prs.slides, 1):
        lines, figures = [], []
        for shape in walk(slide.shapes):
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    t = "".join(r.text for r in para.runs).strip()
                    if t:
                        lines.append(t if not lines else "  " * para.level + "- " + t)
            if getattr(shape, "has_table", False) and shape.has_table:
                rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in shape.table.rows]
                if rows:
                    lines.append("| " + " | ".join(rows[0]) + " |")
                    lines.append("|" + "---|" * len(rows[0]))
                    lines += ["| " + " | ".join(r) + " |" for r in rows[1:]]
            if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
                blob = shape.image.blob
                t = ocr.image_bytes(blob)
                if t and meaningful(t):
                    lines.append(f"**[OCR image]**\n{t}")
                else:
                    figures.append(sink.save(blob, f"slide{i}-{len(figures) + 1}", shape.image.ext))
        notes = slide.notes_slide.notes_text_frame.text.strip() if slide.has_notes_slide else ""
        body = "\n".join(lines)
        if notes:
            body += f"\n\n**Notes:** {notes}"
        has_text = meaningful(body)
        for rel in filter(None, figures):
            kind = "figure" if has_text else "unreadable"
            reason = "schéma/image sur la slide" if has_text else "slide sans texte (image)"
            body += "\n\n" + sink.marker(rel, reason, issues, f"slide {i}", kind)
        parts.append(f"## Slide {i}\n\n{body.strip() or '> (slide vide)'}")
    return parts, issues, len(prs.slides)


def extract_docx(path, ocr, sink):
    import docx
    from docx.oxml.ns import qn
    d = docx.Document(path)
    out, issues = [], []
    for child in d.element.body.iterchildren():
        if child.tag == qn("w:p"):
            p = docx.text.paragraph.Paragraph(child, d)
            t = p.text.strip()
            if not t:
                continue
            style = (p.style.name or "").lower() if p.style is not None else ""
            if style.startswith(("heading", "titre")):
                digits = "".join(ch for ch in style if ch.isdigit())
                out.append("#" * min(int(digits or 1) + 1, 6) + " " + t)
            elif style == "title":
                out.append("## " + t)
            elif "list" in style or "liste" in style:
                out.append("- " + t)
            else:
                out.append(t)
        elif child.tag == qn("w:tbl"):
            table = docx.table.Table(child, d)
            rows = [[c.text.strip().replace("\n", " ") for c in r.cells] for r in table.rows]
            if rows:
                table_md = ["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])]
                table_md += ["| " + " | ".join(r) + " |" for r in rows[1:]]
                out.append("\n".join(table_md))
    has_text = any(meaningful(x) for x in out)
    images = [r for r in d.part.rels.values() if "image" in r.reltype]
    for n, rel in enumerate(images, 1):
        blob = rel.target_part.blob
        t = ocr.image_bytes(blob)
        if t and meaningful(t):
            out.append(f"**[OCR image {n}]**\n{t}")
            continue
        saved = sink.save(blob, f"img{n}", Path(str(rel.target_part.partname)).suffix)
        if saved:
            kind = "figure" if has_text else "unreadable"
            out.append(sink.marker(saved, "image intégrée", issues, f"image {n}", kind))
    if not has_text and not images:
        issues.append({"where": "document", "reason": "aucun texte extrait", "kind": "unreadable"})
    return ["\n\n".join(out)], issues, 1


def extract_image(path, ocr, sink):
    data = Path(path).read_bytes()
    t = ocr.image_bytes(data)
    if t and meaningful(t):
        return [f"## Image (OCR)\n\n{t}"], [], 1
    rel = sink.save(data, "image", Path(path).suffix, min_bytes=0)
    issues = []
    reason = "image sans texte lisible" if ocr.engine else "image (OCR indisponible)"
    return [sink.marker(rel, reason, issues, "image", "unreadable")], issues, 1


def extract_text(path, ocr, sink):
    return [Path(path).read_text(encoding="utf-8", errors="replace").strip()], [], 1


def extract_code(path, ocr, sink):
    lang = CODE_EXT[Path(path).suffix.lower()]
    code = Path(path).read_text(encoding="utf-8", errors="replace").rstrip()
    return [f"```{lang}\n{code}\n```"], [], 1


EXTRACTORS = {".pdf": ("pdf", extract_pdf), ".pptx": ("pptx", extract_pptx), ".docx": ("docx", extract_docx)}


def extract_file(path, ocr, sink):
    ext = path.suffix.lower()
    if ext in EXTRACTORS:
        kind, fn = EXTRACTORS[ext]
        return kind, fn(path, ocr, sink)
    if ext in IMAGE_EXT:
        return "image", extract_image(path, ocr, sink)
    if ext in TEXT_EXT:
        return "texte", extract_text(path, ocr, sink)
    if ext in CODE_EXT:
        return "code", extract_code(path, ocr, sink)
    if ext in LEGACY_EXT:
        reason = f"format {ext} non supporté: enregistre-le en .pdf/.pptx/.docx"
        return ext[1:], ([f"> ⚠️ ILLISIBLE: {reason}"], [{"where": "fichier", "reason": reason, "kind": "unreadable"}], 0)
    return None, None


def course_files(matiere):
    folder = COURS / matiere
    if not folder.exists():
        return []
    return sorted(p for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith(("~$", ".")))


def ingest(matiere, ocr):
    files = course_files(matiere)
    out_dir = KNOWLEDGE / matiere
    (out_dir / "concepts").mkdir(parents=True, exist_ok=True)
    sink = Sink(out_dir, load_vision(out_dir))
    sink.reset()
    title = subjects()[matiere]["title"]
    now = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    report = {"matiere": matiere, "generated": now, "ocr": ocr.detail, "files": [], "issues": [],
              "vision_used": 0}
    sections = []
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        sink.source = path.relative_to(COURS / matiere).with_suffix("").as_posix().replace("/", "_")
        try:
            kind, result = extract_file(path, ocr, sink)
        except Exception as exc:
            kind, result = path.suffix[1:], ([f"> ⚠️ ILLISIBLE: erreur d'extraction ({exc})"],
                                              [{"where": "fichier", "reason": f"erreur: {exc}", "kind": "unreadable"}], 0)
        if kind is None:
            report["files"].append({"file": rel, "type": "ignoré", "units": 0, "unreadable": 0, "figures": 0})
            continue
        parts, issues, units = result
        for it in issues:
            report["issues"].append({"file": rel, **it})
        text = "\n\n".join(parts)
        report["vision_used"] += text.count("**[vision: ")
        report["files"].append({"file": rel, "type": kind, "units": units,
                                "unreadable": sum(1 for i in issues if i["kind"] == "unreadable"),
                                "figures": sum(1 for i in issues if i["kind"] == "figure")})
        sections.append(f"<!-- source: {rel} -->\n# 📄 {rel}\n\n{text}")

    unreadable = [u for u in report["issues"] if u["kind"] == "unreadable"]
    figures = [u for u in report["issues"] if u["kind"] == "figure"]
    lines = [f"# raw — {title} (`{matiere}`)", "",
             f"> Généré par `scripts/extract.py` le {now}. Texte brut extrait des fichiers, non modifié. "
             f"OCR: {report['ocr']}. Transcriptions vision intégrées: {report['vision_used']}.",
             "", "## Sources", "", "| Fichier | Type | Pages/Slides | Illisibles | Figures non lues |", "|---|---|---|---|---|"]
    lines += [f"| {f['file']} | {f['type']} | {f['units']} | {f['unreadable']} | {f['figures']} |" for f in report["files"]]
    if unreadable:
        lines += ["", "## ⚠️ Parties illisibles (à transcrire dans vision.md ou vérifier à la main)", ""]
        lines += [f"- `{u['file']}` {u['where']}: {u['reason']}" + (f" → `{u['image']}`" if u.get("image") else "")
                  for u in unreadable]
    if figures:
        lines += ["", f"## 🖼️ Figures non lues: {len(figures)} (schémas à décrire dans vision.md si utiles)", ""]
    if not files:
        lines += ["", "> Aucun fichier dans `cours/" + matiere + "/`."]
    lines += ["", "---", ""]
    (out_dir / "raw.md").write_text("\n".join(lines) + "\n\n".join(sections) + "\n", encoding="utf-8")
    save_json(out_dir / "extract_report.json", report)
    return report


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matiere", nargs="?", help="matière (ex: uml2) ou 'all'")
    ap.add_argument("--check", action="store_true", help="vérifier les dépendances")
    args = ap.parse_args()

    ocr = OCR()
    if args.check:
        for mod in ("pymupdf", "pptx", "docx", "PIL", "markdown"):
            try:
                __import__(mod)
                print(f"OK   {mod}")
            except ImportError:
                print(f"MISS {mod}  -> pip install -r requirements.txt")
        print(f"OCR: {ocr.detail}" + ("" if ocr.engine else " (fallback: transcription vision par l'agent)"))
        return
    if not args.matiere:
        ap.error("matière requise (ou 'all')")

    if args.matiere == "all":
        targets = [m for m in subjects() if course_files(m)]
        if not targets:
            print("Aucun fichier dans cours/*/. Dépose tes PDF/PPTX/DOCX puis relance.")
            return
    else:
        targets = [check_subject(args.matiere)]

    for m in targets:
        r = ingest(m, ocr)
        ok = sum(1 for f in r["files"] if f["type"] != "ignoré")
        unread = [u for u in r["issues"] if u["kind"] == "unreadable"]
        figs = [u for u in r["issues"] if u["kind"] == "figure"]
        print(f"[{m}] {ok} fichier(s) -> knowledge/{m}/raw.md | illisibles: {len(unread)} | "
              f"figures non lues: {len(figs)} | vision: {r['vision_used']} | OCR: {r['ocr']}")
        for u in unread + figs:
            icon = "⚠️" if u["kind"] == "unreadable" else "🖼️"
            print(f"   {icon} {u['file']} {u['where']}: {u['reason']}" + (f" -> {u['image']}" if u.get("image") else ""))


if __name__ == "__main__":
    sys.exit(main())
