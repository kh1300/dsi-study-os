"""Progress dashboard (Markdown to stdout, optional HTML file).

Usage:
    python scripts/dashboard.py [--date YYYY-MM-DD] [--html]
"""
import argparse
import datetime as dt
import html

from common import DS_DATES_FILE, KNOWLEDGE, PROGRESS, load_json, subject_coef, subjects, today, utf8_console
from srs import MASTERED, due_items, load_progress


def bar(value, width=10):
    full = round(value / 100 * width)
    return "█" * full + "░" * (width - full)


def collect(on):
    prog = load_progress()["subjects"]
    rows, weak = [], []
    for m, info in subjects().items():
        coef = subject_coef(m)
        concepts = {k: v for k, v in prog.get(m, {}).get("concepts", {}).items() if not v.get("orphan")}
        ingested = (KNOWLEDGE / m / "syllabus.json").exists()
        n = len(concepts)
        avg = round(sum(v["mastery"] for v in concepts.values()) / n) if n else 0
        ds = prog.get(m, {}).get("ds_history", [])
        rows.append({
            "matiere": m, "title": info["title"], "coef": coef, "ingested": ingested, "n": n,
            "seen": sum(1 for v in concepts.values() if v["attempts"]),
            "mastered": sum(1 for v in concepts.values() if v["mastery"] >= MASTERED),
            "avg": avg, "priority": round(coef * (100 - avg)),
            "last_ds": ds[-1]["note"] if ds else None,
        })
        for k, v in concepts.items():
            if v["mastery"] < MASTERED:
                score = coef * (100 - v["mastery"]) * (1.5 if v.get("likely_ds") else 1)
                weak.append({"id": k, "matiere": m, "title": v["title"], "mastery": v["mastery"],
                             "attempts": v["attempts"], "likely_ds": v.get("likely_ds"), "score": score})
    rows.sort(key=lambda r: -r["priority"])
    weak.sort(key=lambda w: (-(w["attempts"] > 0), -w["score"]))
    exams = sorted((e for e in load_json(DS_DATES_FILE, {"exams": []}).get("exams", [])
                    if dt.date.fromisoformat(e["date"]) >= on), key=lambda e: e["date"])
    return rows, weak[:7], due_items(on), exams


def markdown(on, rows, weak, due, exams):
    total_coef = sum(r["coef"] for r in rows)
    weighted = round(sum(r["avg"] * r["coef"] for r in rows) / total_coef) if total_coef else 0
    out = [f"# 📊 Tableau de bord — {on.isoformat()}", "",
           f"**Maîtrise globale pondérée (coef): {weighted}/100** {bar(weighted)}", "",
           "| Priorité | Matière | Coef | Maîtrise | Concepts maîtrisés | Dernier DS |", "|---|---|---|---|---|---|"]
    for i, r in enumerate(rows, 1):
        if not r["ingested"]:
            out.append(f"| {i} | {r['title']} | {r['coef']} | — pas encore ingéré | — | — |")
            continue
        ds = f"{r['last_ds']}/20" if r["last_ds"] is not None else "—"
        out.append(f"| {i} | {r['title']} | {r['coef']} | {bar(r['avg'])} {r['avg']} | {r['mastered']}/{r['n']} | {ds} |")
    out += ["", "## 🎯 Concepts les plus faibles", ""]
    if weak:
        out += ["| Matière | Concept | Maîtrise | DS probable |", "|---|---|---|---|"]
        out += [f"| {w['matiere']} | {w['title']} | {w['mastery']}{'' if w['attempts'] else ' (jamais vu)'} | "
                f"{'oui' if w['likely_ds'] else '-'} |" for w in weak]
    else:
        out.append("Aucun concept suivi pour l'instant.")
    out += ["", f"## 🔁 À réviser aujourd'hui: {len(due)}", ""]
    out += [f"- {d['matiere']}: {d['title']} (maîtrise {d['mastery']})" for d in due[:10]] or ["Rien ✅"]
    out += ["", "## 📅 Prochains DS / TP notés", ""]
    out += [f"- {e['date']}: {e['matiere']} ({e.get('type', 'DS')}) — J-{(dt.date.fromisoformat(e['date']) - on).days}"
            for e in exams] or ["Aucune date enregistrée (donne-les à /plan)."]
    return "\n".join(out)


def write_html(rows, on, weak, due):
    cards = "".join(
        f"<tr><td>{html.escape(r['title'])}</td><td>{r['coef']}</td>"
        f"<td><div class='bar'><span style='width:{r['avg']}%'></span></div> {r['avg'] if r['ingested'] else '—'}</td>"
        f"<td>{r['mastered']}/{r['n']}</td></tr>" for r in rows)
    weak_li = "".join(f"<li><b>{html.escape(w['matiere'])}</b> {html.escape(w['title'])} — {w['mastery']}</li>" for w in weak)
    due_li = "".join(f"<li>{html.escape(d['matiere'])}: {html.escape(d['title'])}</li>" for d in due) or "<li>Rien ✅</li>"
    page = f"""<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Dashboard DSI</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>
:root{{--bg:#f7f7f5;--fg:#1d1d1f;--muted:#6b6b70;--card:#fff;--accent:#2f6fde;--line:#e4e4e7}}
@media (prefers-color-scheme:dark){{:root{{--bg:#151517;--fg:#ececf1;--muted:#a0a0aa;--card:#1f1f23;--accent:#6c9cff;--line:#2e2e34}}}}
body{{background:var(--bg);color:var(--fg);font:15px/1.5 system-ui,Segoe UI,sans-serif;margin:0;padding:24px 16px}}
main{{max-width:860px;margin:auto}} h1{{font-size:22px}} .muted{{color:var(--muted)}}
table{{width:100%;border-collapse:collapse;background:var(--card)}} td,th{{padding:8px;border-bottom:1px solid var(--line);text-align:left}}
.bar{{display:inline-block;width:120px;height:8px;background:var(--line);border-radius:4px;vertical-align:middle}}
.bar span{{display:block;height:100%;background:var(--accent);border-radius:4px}}
</style></head><body><main>
<h1>📊 Tableau de bord DSI — {on.isoformat()}</h1>
<table><tr><th>Matière</th><th>Coef</th><th>Maîtrise</th><th>Maîtrisés</th></tr>{cards}</table>
<h2>🎯 Plus faibles</h2><ul>{weak_li or '<li class="muted">—</li>'}</ul>
<h2>🔁 À réviser aujourd'hui</h2><ul>{due_li}</ul>
</main></body></html>"""
    path = PROGRESS / "dashboard.html"
    path.write_text(page, encoding="utf-8")
    return path


def main():
    utf8_console()
    ap = argparse.ArgumentParser()
    ap.add_argument("--date")
    ap.add_argument("--html", action="store_true")
    args = ap.parse_args()
    on = today(args.date)
    rows, weak, due, exams = collect(on)
    print(markdown(on, rows, weak, due, exams))
    if args.html:
        print(f"\nHTML: {write_html(rows, on, weak, due)}")


if __name__ == "__main__":
    main()
