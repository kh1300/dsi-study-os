"""Mastery tracking + SM-2 spaced repetition.

Usage:
    python scripts/srs.py init <matiere|all>               # sync concepts from syllabus.json into progress.json
    python scripts/srs.py grade <matiere> <concept_id> <q> [--source learn|quiz|ds|tp|review] [--note "..."]
                                                            # q = 0..5 (0 blackout, 3 correct with effort, 5 perfect)
    python scripts/srs.py next <matiere> [--chapitre ch2] [--n 1]   # next unmastered concept(s), JSON
                                                            # (concepts already worked on today go last)
    python scripts/srs.py due [--date YYYY-MM-DD] [--matiere m] [--json]
    python scripts/srs.py show <matiere>
    python scripts/srs.py ds-log <matiere> <note_sur_20> [--file path] [--weak id1,id2]

Mastery (0-100) moves toward q*20 after every answer (50% the first time, then 40%).
Mastered = mastery >= 70.
"""
import argparse
import datetime as dt
import json
import sys

from common import (DS_DATES_FILE, KNOWLEDGE, PROGRESS_FILE, QUEUE_FILE, check_subject, load_json, progress_lock,
                    save_json, subject_coef, subjects, today, utf8_console)

MASTERED = 70
PREREQ_OK = 50


def load_progress():
    return load_json(PROGRESS_FILE, {"version": 1, "updated": None, "subjects": {}})


def load_queue():
    return load_json(QUEUE_FILE, {"version": 1, "updated": None, "items": {}})


def stamp(data):
    data["updated"] = dt.datetime.now().isoformat(timespec="seconds")
    return data


def load_syllabus(m):
    syl = load_json(KNOWLEDGE / m / "syllabus.json")
    if syl is None:
        sys.exit(f"knowledge/{m}/syllabus.json introuvable: lance d'abord /ingest {m}")
    return syl


def iter_concepts(syl):
    for ch in syl.get("chapters", []):
        for c in ch.get("concepts", []):
            yield ch, c


def cmd_init(args):
    targets = list(subjects()) if args.matiere == "all" else [check_subject(args.matiere)]
    prog = load_progress()
    for m in targets:
        path = KNOWLEDGE / m / "syllabus.json"
        syl = load_json(path)
        if syl is None:
            if args.matiere != "all":
                sys.exit(f"{path} introuvable")
            continue
        subj = prog["subjects"].setdefault(m, {"concepts": {}, "ds_history": []})
        seen = set()
        for ch, c in iter_concepts(syl):
            cid = c["id"]
            seen.add(cid)
            entry = subj["concepts"].setdefault(cid, {"mastery": 0, "attempts": 0, "last_seen": None, "history": []})
            entry.update({
                "title": c["title"], "chapter": ch["id"], "chapter_title": ch["title"],
                "order": c.get("order", 0), "difficulty": c.get("difficulty", 3),
                "likely_ds": bool(c.get("likely_ds", {}).get("value")),
                "likely_tp": bool(c.get("likely_tp", {}).get("value")),
                "prerequisites": c.get("prerequisites", []),
            })
            entry.pop("orphan", None)
        for cid, entry in subj["concepts"].items():
            if cid not in seen:
                entry["orphan"] = True
        print(f"[{m}] {len(seen)} concepts synchronisés")
    save_json(PROGRESS_FILE, stamp(prog))


def find_concept(subj, m, cid):
    if cid in subj["concepts"]:
        return cid
    matches = [k for k in subj["concepts"] if k.endswith("." + cid) or k.split(".")[-1] == cid]
    if len(matches) == 1:
        return matches[0]
    hint = f" (ambigu: {matches})" if matches else ""
    sys.exit(f"Concept '{cid}' introuvable dans {m}{hint}. Lance: python scripts/srs.py show {m}")


def ds_deadline(m, start):
    dates = load_json(DS_DATES_FILE, {"exams": []}).get("exams", [])
    upcoming = sorted(dt.date.fromisoformat(e["date"]) for e in dates
                      if e.get("matiere") == m and dt.date.fromisoformat(e["date"]) > start)
    return upcoming[0] if upcoming else None


def sm2(item, q, on):
    ef, reps, interval = item.get("ef", 2.5), item.get("reps", 0), item.get("interval", 0)
    if q < 3:
        reps, interval = 0, 1
    else:
        reps += 1
        interval = 1 if reps == 1 else 3 if reps == 2 else max(1, round(interval * ef))
    ef = max(1.3, ef + 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
    item.update({"ef": round(ef, 3), "reps": reps, "interval": interval,
                 "due": (on + dt.timedelta(days=interval)).isoformat(), "last_q": q})
    return item


def cmd_grade(args):
    m = check_subject(args.matiere)
    q = args.q
    if not 0 <= q <= 5:
        sys.exit("q doit être entre 0 et 5")
    on = today(args.date)
    prog, queue = load_progress(), load_queue()
    subj = prog["subjects"].get(m)
    if not subj:
        sys.exit(f"{m} pas encore initialisé: python scripts/srs.py init {m}")
    cid = find_concept(subj, m, args.concept)
    e = subj["concepts"][cid]
    alpha = 0.5 if e["attempts"] == 0 else 0.4
    before = e["mastery"]
    e["mastery"] = round(before + (q * 20 - before) * alpha)
    e["attempts"] += 1
    e["last_seen"] = on.isoformat()
    e["history"].append({"date": on.isoformat(), "q": q, "source": args.source, **({"note": args.note} if args.note else {})})
    e["history"] = e["history"][-30:]

    item = queue["items"].setdefault(cid, {"matiere": m, "title": e["title"]})
    sm2(item, q, on)
    deadline = ds_deadline(m, on)
    if deadline and dt.date.fromisoformat(item["due"]) >= deadline:
        item["due"] = max(on + dt.timedelta(days=1), deadline - dt.timedelta(days=1)).isoformat()
        item["capped_by_ds"] = deadline.isoformat()
    save_json(PROGRESS_FILE, stamp(prog))
    save_json(QUEUE_FILE, stamp(queue))
    status = "✅ maîtrisé" if e["mastery"] >= MASTERED else "🔁 à revoir"
    print(f"{cid}: mastery {before} -> {e['mastery']} ({status}) | prochaine révision: {item['due']}")


def ordered(subj):
    return sorted(((k, v) for k, v in subj["concepts"].items() if not v.get("orphan")),
                  key=lambda kv: (kv[1].get("order", 0), kv[0]))


def cmd_next(args):
    m = check_subject(args.matiere)
    subj = load_progress()["subjects"].get(m)
    if not subj:
        sys.exit(f"{m} pas encore initialisé: python scripts/srs.py init {m}")
    concepts = ordered(subj)
    if args.chapitre:
        concepts = [kv for kv in concepts if kv[1]["chapter"] == args.chapitre]
    todo = [kv for kv in concepts if kv[1]["mastery"] < MASTERED]
    on = today(args.date).isoformat()
    todo.sort(key=lambda kv: kv[1].get("last_seen") == on)
    mastery = {k: v["mastery"] for k, v in subj["concepts"].items()}
    ready = [kv for kv in todo if all(mastery.get(p, 100) >= PREREQ_OK for p in kv[1]["prerequisites"])]
    pick = (ready or todo)[: args.n]
    out = [{"id": k, "title": v["title"], "chapter": v["chapter"], "mastery": v["mastery"],
            "difficulty": v["difficulty"], "attempts": v["attempts"], "likely_ds": v["likely_ds"],
            "missing_prereqs": [p for p in v["prerequisites"] if mastery.get(p, 100) < PREREQ_OK]}
           for k, v in pick]
    print(json.dumps({"matiere": m, "remaining": len(todo), "next": out}, ensure_ascii=False, indent=2))


def due_items(on, matiere=None):
    queue = load_queue()["items"]
    prog = load_progress()["subjects"]
    rows = []
    for cid, it in queue.items():
        if matiere and it["matiere"] != matiere:
            continue
        if dt.date.fromisoformat(it["due"]) <= on:
            mastery = prog.get(it["matiere"], {}).get("concepts", {}).get(cid, {}).get("mastery", 0)
            rows.append({"id": cid, "matiere": it["matiere"], "title": it["title"], "due": it["due"],
                         "mastery": mastery, "priority": round(subject_coef(it["matiere"]) * (100 - mastery), 1)})
    return sorted(rows, key=lambda r: (-r["priority"], r["due"]))


def cmd_due(args):
    on = today(args.date)
    rows = due_items(on, args.matiere)
    if args.json:
        print(json.dumps({"date": on.isoformat(), "due": rows}, ensure_ascii=False, indent=2))
        return
    if not rows:
        print(f"Rien à réviser le {on.isoformat()} ✅")
        return
    print(f"| # | Matière | Concept | Mastery | Dû le |\n|---|---|---|---|---|")
    for i, r in enumerate(rows, 1):
        print(f"| {i} | {r['matiere']} | {r['title']} (`{r['id']}`) | {r['mastery']} | {r['due']} |")


def cmd_show(args):
    m = check_subject(args.matiere)
    subj = load_progress()["subjects"].get(m)
    if not subj:
        sys.exit(f"{m} pas encore initialisé")
    queue = load_queue()["items"]
    print("| Ordre | Chapitre | Concept | ID | Diff | DS | Mastery | Prochaine rév. |\n|---|---|---|---|---|---|---|---|")
    for k, v in ordered(subj):
        due = queue.get(k, {}).get("due", "-")
        print(f"| {v['order']} | {v['chapter']} | {v['title']} | `{k}` | {v['difficulty']} | "
              f"{'oui' if v['likely_ds'] else '-'} | {v['mastery']} | {due} |")
    for d in subj.get("ds_history", []):
        print(f"\nDS {d['date']}: {d['note']}/20 ({d.get('file', '')})")


def cmd_ds_log(args):
    m = check_subject(args.matiere)
    prog = load_progress()
    subj = prog["subjects"].setdefault(m, {"concepts": {}, "ds_history": []})
    subj.setdefault("ds_history", []).append({
        "date": today(args.date).isoformat(), "note": args.note, "file": args.file,
        "weak": [w for w in (args.weak or "").split(",") if w]})
    save_json(PROGRESS_FILE, stamp(prog))
    print(f"DS {m} enregistré: {args.note}/20")


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("matiere"); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("grade"); p.add_argument("matiere"); p.add_argument("concept"); p.add_argument("q", type=int)
    p.add_argument("--source", default="learn"); p.add_argument("--note"); p.add_argument("--date"); p.set_defaults(fn=cmd_grade)
    p = sub.add_parser("next"); p.add_argument("matiere"); p.add_argument("--chapitre"); p.add_argument("--n", type=int, default=1)
    p.add_argument("--date")
    p.set_defaults(fn=cmd_next)
    p = sub.add_parser("due"); p.add_argument("--date"); p.add_argument("--matiere"); p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_due)
    p = sub.add_parser("show"); p.add_argument("matiere"); p.set_defaults(fn=cmd_show)
    p = sub.add_parser("ds-log"); p.add_argument("matiere"); p.add_argument("note", type=float)
    p.add_argument("--file"); p.add_argument("--weak"); p.add_argument("--date"); p.set_defaults(fn=cmd_ds_log)
    args = ap.parse_args()
    if args.cmd in ("init", "grade", "ds-log"):
        with progress_lock():
            args.fn(args)
    else:
        args.fn(args)


if __name__ == "__main__":
    main()
