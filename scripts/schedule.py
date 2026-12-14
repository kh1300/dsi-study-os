"""Facts for the study planner: next N days of the Gr1 timetable, TPs to prepare, DS dates, SRS load.

Usage:
    python scripts/schedule.py [--days 7] [--start YYYY-MM-DD] [--json]
    python scripts/schedule.py add-exam <matiere> <YYYY-MM-DD> [--type DS|TP noté|Examen] [--note "ch1-ch3"]

Exam dates are stored in progress/ds_dates.json.
"""
import argparse
import datetime as dt
import json
import sys

from common import (DAYS_FR, DS_DATES_FILE, check_subject, config, load_json, progress_lock, save_json, subject_coef,
                    today, utf8_console)
from srs import due_items, load_progress


def days_view(start, n):
    sched = config()["schedule_gr1"]
    exams = load_json(DS_DATES_FILE, {"exams": []}).get("exams", [])
    prog = load_progress()["subjects"]
    out = []
    for i in range(n):
        d = start + dt.timedelta(days=i)
        name = DAYS_FR[d.weekday()]
        tomorrow = start + dt.timedelta(days=i + 1)
        tmr_sessions = sched[DAYS_FR[tomorrow.weekday()]]
        prepare = sorted({s["matiere"] for s in tmr_sessions if s["kind"] == "TP"},
                         key=lambda m: -subject_coef(m))
        out.append({
            "date": d.isoformat(), "jour": name,
            "cours": [f"{s['slot']} {s['module']} ({s['kind']})" for s in sched[name]],
            "preparer_tp_de_demain": prepare,
            "exams_ce_jour": [e for e in exams if e["date"] == d.isoformat()],
            "exams_dans_3_jours": [e for e in exams
                                   if 0 < (dt.date.fromisoformat(e["date"]) - d).days <= 3],
            "srs_dus": len(due_items(d)),
        })
    coefs = {m: subject_coef(m) for m in config()["subjects"]}
    mastery = {}
    for m in coefs:
        c = [v["mastery"] for v in prog.get(m, {}).get("concepts", {}).values() if not v.get("orphan")]
        mastery[m] = round(sum(c) / len(c)) if c else None
    return {"start": start.isoformat(), "days": out, "coefs": coefs, "mastery_moyenne": mastery,
            "exams": sorted(exams, key=lambda e: e["date"])}


def cmd_add_exam(args):
    m = check_subject(args.matiere)
    dt.date.fromisoformat(args.date)
    data = load_json(DS_DATES_FILE, {"exams": []})
    data["exams"] = [e for e in data["exams"] if not (e["matiere"] == m and e["date"] == args.date)]
    data["exams"].append({"matiere": m, "date": args.date, "type": args.type, **({"note": args.note} if args.note else {})})
    data["exams"].sort(key=lambda e: e["date"])
    save_json(DS_DATES_FILE, data)
    print(f"Ajouté: {args.type} {m} le {args.date}")


def main():
    utf8_console()
    if len(sys.argv) > 1 and sys.argv[1] == "add-exam":
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd"); ap.add_argument("matiere"); ap.add_argument("date")
        ap.add_argument("--type", default="DS"); ap.add_argument("--note")
        with progress_lock():
            return cmd_add_exam(ap.parse_args())
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--start")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    view = days_view(today(args.start), args.days)
    if args.json:
        print(json.dumps(view, ensure_ascii=False, indent=2))
        return
    print("| Date | Jour | Cours Gr1 | Préparer (TP demain) | DS/TP noté | SRS dus |\n|---|---|---|---|---|---|")
    for d in view["days"]:
        ex = ", ".join(f"{e['type']} {e['matiere']}" for e in d["exams_ce_jour"]) or "-"
        print(f"| {d['date']} | {d['jour']} | {'<br>'.join(d['cours']) or 'libre'} | "
              f"{', '.join(d['preparer_tp_de_demain']) or '-'} | {ex} | {d['srs_dus']} |")


if __name__ == "__main__":
    main()
