"""Run a TP file and show its output, so tp-coach can check code before showing it.

Usage:
    python scripts/run.py <file> [--db tp-lab/bd/tp1/tp1.db] [--stdin input.txt] [--timeout 20]

    .sql   -> SQLite (Python sqlite3), prints every SELECT as a table. --db keeps the database file,
              otherwise an in-memory DB is used. Several files: python scripts/run.py schema.sql data.sql q.sql
    .java  -> javac + java (class with main = file name)
    .php   -> php
    .sh    -> bash
    .js    -> node
    .py    -> python
Exit code = exit code of the program (SQL: 1 on the first error).
"""
import argparse
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

from common import utf8_console

BASH_FALLBACKS = [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe",
                  r"C:\cygwin64\bin\bash.exe", r"C:\msys64\usr\bin\bash.exe"]
BASH = shutil.which("bash") or next((p for p in BASH_FALLBACKS if Path(p).exists()), "bash")
RUNNERS = {".php": ["php"], ".sh": [BASH], ".js": ["node"], ".py": [sys.executable]}


def print_table(cursor):
    cols = [d[0] for d in cursor.description]
    rows = cursor.fetchall()
    widths = [max(len(str(c)), *(len(str(r[i])) for r in rows)) if rows else len(str(c)) for i, c in enumerate(cols)]
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    print(line)
    print("| " + " | ".join(str(c).ljust(w) for c, w in zip(cols, widths)) + " |")
    print(line)
    for r in rows:
        print("| " + " | ".join(("NULL" if v is None else str(v)).ljust(w) for v, w in zip(r, widths)) + " |")
    print(line)
    print(f"({len(rows)} ligne(s))")


def split_sql(script):
    stmt = ""
    for line in script.splitlines(keepends=True):
        stmt += line
        if sqlite3.complete_statement(stmt):
            if stmt.strip():
                yield stmt.strip()
            stmt = ""
    if stmt.strip() and not all(l.strip().startswith("--") or not l.strip() for l in stmt.splitlines()):
        yield stmt.strip()


def run_sql(files, db):
    con = sqlite3.connect(db or ":memory:")
    con.execute("PRAGMA foreign_keys = ON")
    for f in files:
        print(f"-- {f}")
        for stmt in split_sql(Path(f).read_text(encoding="utf-8")):
            short = " ".join(stmt.split())[:90]
            try:
                cur = con.execute(stmt)
            except sqlite3.Error as exc:
                print(f"❌ ERREUR SQL: {exc}\n   dans: {short}")
                con.close()
                return 1
            if cur.description:
                print(f"\n> {short}")
                print_table(cur)
            elif cur.rowcount and cur.rowcount > 0:
                print(f"ok ({cur.rowcount} ligne(s)) : {short}")
        con.commit()
    con.close()
    return 0


def run_java(path, stdin, timeout):
    if not shutil.which("javac"):
        print("javac introuvable (installe un JDK)")
        return 127
    with tempfile.TemporaryDirectory() as out:
        sources = [str(p) for p in Path(path).parent.glob("*.java")]
        c = subprocess.run(["javac", "-encoding", "UTF-8", "-d", out, *sources], capture_output=True, text=True)
        if c.returncode:
            print("❌ ERREUR DE COMPILATION\n" + c.stderr)
            return c.returncode
        r = subprocess.run(["java", "-Dfile.encoding=UTF-8", "-Dstdout.encoding=UTF-8", "-Dstderr.encoding=UTF-8",
                            "-cp", out, Path(path).stem], input=stdin,
                           capture_output=True, text=True, timeout=timeout, encoding="utf-8")
        print(r.stdout, end="")
        if r.stderr:
            print("STDERR:\n" + r.stderr, end="")
        return r.returncode


def main():
    utf8_console()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="+")
    ap.add_argument("--db")
    ap.add_argument("--stdin")
    ap.add_argument("--timeout", type=int, default=20)
    args = ap.parse_args()
    for f in args.files:
        if not Path(f).exists():
            sys.exit(f"Fichier introuvable: {f}")
    ext = Path(args.files[0]).suffix.lower()
    stdin = Path(args.stdin).read_text(encoding="utf-8") if args.stdin else None
    try:
        if ext == ".sql":
            code = run_sql(args.files, args.db)
        elif ext == ".java":
            code = run_java(args.files[0], stdin, args.timeout)
        elif ext in RUNNERS:
            exe = RUNNERS[ext]
            if not (shutil.which(exe[0]) or Path(exe[0]).exists()):
                print(f"{exe[0]} introuvable sur ce PC")
                sys.exit(127)
            r = subprocess.run([*exe, *args.files], input=stdin, capture_output=True, text=True,
                               timeout=args.timeout, encoding="utf-8", errors="replace")
            print(r.stdout, end="")
            if r.stderr:
                print("STDERR:\n" + r.stderr, end="")
            code = r.returncode
        else:
            sys.exit(f"Extension non gérée: {ext}")
    except subprocess.TimeoutExpired:
        print(f"⏱️ Timeout ({args.timeout}s): boucle infinie ou attente d'une saisie (utilise --stdin)")
        code = 124
    print(f"\n[exit code: {code}]")
    sys.exit(code)


if __name__ == "__main__":
    main()
