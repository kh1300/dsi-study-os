"""Technical self-test of every script, in a throw-away sandbox (your real data is never touched).

Usage:
    python scripts/selftest.py [--keep]
"""
import argparse
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
RESULTS = []


def run(env, *args, expect=0):
    r = subprocess.run([sys.executable, *args], cwd=env["DSI_ROOT"], env=env, capture_output=True,
                       text=True, encoding="utf-8", errors="replace", timeout=180)
    return r.returncode == expect, (r.stdout + r.stderr).strip()


def check(name, ok, detail=""):
    RESULTS.append((name, ok, detail if not ok else ""))


def make_courses(root):
    import pymupdf
    from PIL import Image
    from pptx import Presentation
    import docx

    (root / "cours/lpic1").mkdir(parents=True)
    (root / "cours/uml2").mkdir(parents=True)
    (root / "cours/bd").mkdir(parents=True)
    doc = pymupdf.open()
    doc.new_page().insert_text((50, 60), "chmod 640 fichier : u=rw-, g=r--, o=--- . ls -l affiche les droits.")
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), "white").save(buf, "PNG")
    doc.new_page().insert_image(pymupdf.Rect(0, 0, 400, 300), stream=buf.getvalue())
    doc.save(root / "cours/lpic1/test.pdf")
    prs = Presentation()
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Acteur"
    s.placeholders[1].text_frame.text = "Un acteur est un rôle joué par une entité externe au système."
    prs.save(root / "cours/uml2/test.pptx")
    d = docx.Document()
    d.add_heading("Clé primaire", 1)
    d.add_paragraph("La clé primaire identifie de façon unique chaque ligne d'une table.")
    d.save(root / "cours/bd/test.docx")


def fixture_syllabus(root):
    syl = {
        "matiere": "lpic1", "title": "LPIC1", "type": "system", "generated": "2026-10-17",
        "sources": ["cours/lpic1/test.pdf"],
        "chapters": [{"id": "ch1", "title": "Permissions", "concepts": [
            {"id": "lpic1.ch1.ls-l", "title": "ls -l", "summary": "Lister avec droits.", "difficulty": 1,
             "prerequisites": [], "likely_ds": {"value": True, "reason": "base"},
             "likely_tp": {"value": True, "reason": "TP1"}, "source_refs": ["test.pdf p.1"], "order": 1},
            {"id": "lpic1.ch1.chmod-octal", "title": "chmod octal", "summary": "Notation 640.", "difficulty": 2,
             "prerequisites": ["lpic1.ch1.ls-l"], "likely_ds": {"value": True, "reason": "exo type DS"},
             "likely_tp": {"value": True, "reason": "TP1"}, "source_refs": ["test.pdf p.1"], "order": 2},
        ]}],
    }
    k = root / "knowledge/lpic1"
    (k / "concepts").mkdir(parents=True, exist_ok=True)
    (k / "syllabus.json").write_text(json.dumps(syl, ensure_ascii=False), encoding="utf-8")
    for c in syl["chapters"][0]["concepts"]:
        (k / "concepts" / f"{c['id']}.md").write_text(f"# {c['title']}\n", encoding="utf-8")
    quiz = {"matiere": "lpic1", "created": "2026-10-17", "questions": [
        {"id": "q1", "concept": "lpic1.ch1.chmod-octal", "type": "qcm", "question": "rw-r----- ?",
         "choices": ["644", "640", "604", "460"], "answer": "B", "explanation": "6-4-0"},
        {"id": "q2", "concept": "lpic1.ch1.ls-l", "type": "vf", "question": "ls -l montre les droits",
         "answer": True, "explanation": "oui"}]}
    (root / "quiz").mkdir(exist_ok=True)
    (root / "quiz/lpic1-test.json").write_text(json.dumps(quiz), encoding="utf-8")


def lab_files(root):
    lab = root / "tp-lab/test"
    (lab / "java").mkdir(parents=True)
    (lab / "t.sql").write_text(
        "CREATE TABLE classe(id INTEGER PRIMARY KEY, libelle TEXT);\n"
        "CREATE TABLE etudiant(id INTEGER PRIMARY KEY, nom TEXT, id_classe INTEGER REFERENCES classe(id));\n"
        "INSERT INTO classe VALUES (1,'DSI 2.2');\nINSERT INTO etudiant VALUES (1,'Karim',1),(2,'Sana',1);\n"
        "SELECT e.nom, c.libelle FROM etudiant e JOIN classe c ON e.id_classe = c.id ORDER BY e.nom;\n",
        encoding="utf-8")
    (lab / "bad.sql").write_text("SELEC * FROM x;\n", encoding="utf-8")
    (lab / "java/Main.java").write_text(
        'public class Main { public static void main(String[] a) { System.out.println(new Point(2, 3)); } }\n',
        encoding="utf-8")
    (lab / "java/Point.java").write_text(
        'public class Point { private final int x, y; Point(int x, int y) { this.x = x; this.y = y; }\n'
        ' public String toString() { return "(" + x + "," + y + ")"; } }\n', encoding="utf-8")
    (lab / "t.php").write_text('<?php echo "Bonjour " . strtoupper("dsi") . "\\n";', encoding="utf-8")
    (lab / "t.sh").write_text('for f in a b; do echo "fichier $f"; done\n', encoding="utf-8")
    (lab / "t.js").write_text('console.log([1,2,3].map(x => x * 2).join(","))\n', encoding="utf-8")
    fiche = root / "fiches/lpic1"
    fiche.mkdir(parents=True)
    (fiche / "ch1.md").write_text(
        "# LPIC1 — ch1 Permissions\n\n| Droit | Valeur |\n|---|---|\n| r | 4 |\n| w | 2 |\n\n"
        "```bash\nchmod 640 f\n```\n\n> ⚠️ Piège: 640 ≠ 604\n\n```mermaid\ngraph LR; A-->B\n```\n",
        encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    root = Path(tempfile.mkdtemp(prefix="dsi-selftest-"))
    env = {**os.environ, "DSI_ROOT": str(root), "PYTHONIOENCODING": "utf-8"}
    S = lambda name: str(SCRIPTS / name)
    try:
        make_courses(root)
        ok, out = run(env, S("extract.py"), "all")
        check("extract all (pdf/pptx/docx)", ok and "[lpic1]" in out and "[uml2]" in out and "[bd]" in out, out)
        raw = (root / "knowledge/lpic1/raw.md").read_text(encoding="utf-8")
        check("extract: texte PDF", "chmod 640" in raw, raw[:300])
        check("extract: page scannée signalée + image sauvée", "ILLISIBLE" in raw and any((root / "knowledge/lpic1/_images").iterdir()), raw[:500])
        check("extract: pptx", "acteur" in (root / "knowledge/uml2/raw.md").read_text(encoding="utf-8").lower())
        check("extract: docx", "Clé primaire" in (root / "knowledge/bd/raw.md").read_text(encoding="utf-8"))
        img = next((root / "knowledge/lpic1/_images").iterdir()).relative_to(root).as_posix()
        (root / "knowledge/lpic1/vision.md").write_text(f"## {img}\nEx1: ls -a /etc\n", encoding="utf-8")
        ok, out = run(env, S("extract.py"), "lpic1")
        raw = (root / "knowledge/lpic1/raw.md").read_text(encoding="utf-8")
        check("extract: fusion vision.md", ok and "ls -a /etc" in raw and "vision: 1" in out, out)

        fixture_syllabus(root)
        ok, out = run(env, S("validate.py"), "syllabus", "lpic1")
        check("validate syllabus", ok, out)
        ok, out = run(env, S("validate.py"), "quiz", "quiz/lpic1-test.json")
        check("validate quiz", ok, out)
        ok, out = run(env, S("srs.py"), "init", "lpic1")
        check("srs init", ok and "2 concepts" in out, out)
        ok, out = run(env, S("srs.py"), "next", "lpic1")
        check("srs next = concept sans prérequis", ok and json.loads(out)["next"][0]["id"] == "lpic1.ch1.ls-l", out)
        ok, out = run(env, S("schedule.py"), "add-exam", "lpic1", "2026-10-21", "--type", "DS")
        check("schedule add-exam", ok, out)
        ok, out = run(env, S("srs.py"), "grade", "lpic1", "ls-l", "5", "--source", "learn", "--date", "2026-10-17")
        check("srs grade (id court)", ok and "0 -> 50" in out, out)
        run(env, S("srs.py"), "grade", "lpic1", "ls-l", "5", "--date", "2026-10-18")
        ok, out = run(env, S("srs.py"), "grade", "lpic1", "lpic1.ch1.ls-l", "5", "--date", "2026-10-19")
        check("srs maîtrisé après 3 bonnes réponses", ok and "maîtrisé" in out, out)
        check("srs révision plafonnée à la veille du DS", '"2026-10-20"' in (root / "progress/review_queue.json").read_text(encoding="utf-8"))
        run(env, S("srs.py"), "grade", "lpic1", "chmod-octal", "1", "--date", "2026-10-17")
        ok, out = run(env, S("srs.py"), "due", "--date", "2026-10-18", "--json")
        due = json.loads(out)["due"] if ok else []
        check("srs due (concept raté dû demain)", any(d["id"] == "lpic1.ch1.chmod-octal" for d in due), out)
        ok, out = run(env, S("srs.py"), "ds-log", "lpic1", "12.5", "--weak", "lpic1.ch1.chmod-octal")
        check("srs ds-log", ok, out)
        procs = [subprocess.Popen([sys.executable, S("srs.py"), "grade", "lpic1", cid, "4", "--source", "quiz"],
                                  cwd=root, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                 for cid in ["ls-l", "chmod-octal"] * 4]
        for p in procs:
            p.wait()
        prog = json.loads((root / "progress/progress.json").read_text(encoding="utf-8"))
        n = sum(len([h for h in c["history"] if h["source"] == "quiz"]) for c in prog["subjects"]["lpic1"]["concepts"].values())
        check("srs: 8 notes en parallèle, aucune perdue (lock)", n == 8, f"{n}/8 enregistrées")
        ok, out = run(env, S("schedule.py"), "--start", "2026-10-19", "--json")
        days = json.loads(out)["days"] if ok else []
        check("schedule: lundi → préparer TP de mardi (poo, web-serveur)",
              bool(days) and set(days[0]["preparer_tp_de_demain"]) == {"poo", "web-serveur"}, out[:400])
        ok, out = run(env, S("dashboard.py"), "--date", "2026-10-18", "--html")
        check("dashboard + html", ok and "Tableau de bord" in out and (root / "progress/dashboard.html").exists(), out)

        lab_files(root)
        ok, out = run(env, S("run.py"), "tp-lab/test/t.sql")
        check("run.py SQL (SQLite + jointure)", ok and "Karim" in out and "DSI 2.2" in out, out)
        ok, out = run(env, S("run.py"), "tp-lab/test/bad.sql", expect=1)
        check("run.py SQL erreur détectée", ok and "ERREUR SQL" in out, out)
        for f, expected in (("java/Main.java", "(2,3)"), ("t.php", "Bonjour DSI"), ("t.sh", "fichier b"), ("t.js", "2,4,6")):
            ok, out = run(env, S("run.py"), f"tp-lab/test/{f}")
            check(f"run.py {Path(f).suffix}", ok and expected in out, out)
        ok, out = run(env, S("export_fiche.py"), "fiches/lpic1/ch1.md")
        html = (root / "fiches/lpic1/ch1.html")
        check("export_fiche HTML", html.exists() and "<table>" in html.read_text(encoding="utf-8")
              and 'class="mermaid"' in html.read_text(encoding="utf-8"), out)
        check("export_fiche PDF", (root / "fiches/lpic1/ch1.pdf").exists(), out)
    except Exception as exc:
        check("exception", False, repr(exc))
    finally:
        if args.keep:
            print(f"Sandbox gardée: {root}")
        else:
            shutil.rmtree(root, ignore_errors=True)

    width = max(len(n) for n, _, _ in RESULTS)
    for name, ok, detail in RESULTS:
        print(f"{'✅' if ok else '❌'} {name.ljust(width)}")
        if not ok:
            print("   " + detail.replace("\n", "\n   ")[:1500])
    failed = sum(1 for _, ok, _ in RESULTS if not ok)
    print(f"\n{len(RESULTS) - failed}/{len(RESULTS)} tests OK")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
