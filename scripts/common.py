"""Shared helpers for the DSI Study OS scripts."""
import contextlib
import datetime as dt
import time
import json
import os
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = Path(os.environ.get("DSI_ROOT", SCRIPTS.parent)).resolve()

COURS = ROOT / "cours"
KNOWLEDGE = ROOT / "knowledge"
PROGRESS = ROOT / "progress"
PROGRESS_FILE = PROGRESS / "progress.json"
QUEUE_FILE = PROGRESS / "review_queue.json"
DS_DATES_FILE = PROGRESS / "ds_dates.json"

DAYS_FR = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]


def utf8_console():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def load_json(path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


@contextlib.contextmanager
def progress_lock(timeout=30):
    """Serialize read-modify-write of progress files (parallel subagents call srs.py at the same time)."""
    PROGRESS.mkdir(parents=True, exist_ok=True)
    lock = PROGRESS / ".lock"
    deadline = time.time() + timeout
    while True:
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            break
        except FileExistsError:
            if time.time() - lock.stat().st_mtime > 120:
                lock.unlink(missing_ok=True)
                continue
            if time.time() > deadline:
                sys.exit("progress/.lock bloqué: supprime-le si aucun script ne tourne")
            time.sleep(0.1)
    try:
        yield
    finally:
        os.close(fd)
        lock.unlink(missing_ok=True)


def config():
    return load_json(SCRIPTS / "subjects.json")


def subjects():
    return config()["subjects"]


def subject_coef(key):
    return sum(m["coef"] for m in subjects()[key]["modules"])


def check_subject(key):
    if key not in subjects():
        valid = ", ".join(subjects())
        sys.exit(f"Matière inconnue: '{key}'. Valeurs possibles: {valid}")
    return key


def today(override=None):
    if override:
        return dt.date.fromisoformat(override)
    return dt.date.today()
