"""Validate generated JSON files so agents can self-check their output.

Usage:
    python scripts/validate.py syllabus <matiere|all>
    python scripts/validate.py quiz <quiz/file.json>
"""
import sys
from pathlib import Path

from common import KNOWLEDGE, ROOT, load_json, subjects, utf8_console

QUIZ_TYPES = {"qcm", "vf", "trou", "code"}


def validate_syllabus(m):
    errs = []
    path = KNOWLEDGE / m / "syllabus.json"
    syl = load_json(path)
    if syl is None:
        return [f"{path} introuvable"]
    for key in ("matiere", "title", "type", "chapters"):
        if key not in syl:
            errs.append(f"clé manquante: {key}")
    ids, orders = {}, []
    for ch in syl.get("chapters", []):
        for key in ("id", "title", "concepts"):
            if key not in ch:
                errs.append(f"chapitre sans '{key}': {ch.get('id')}")
        for c in ch.get("concepts", []):
            cid = c.get("id", "?")
            for key in ("id", "title", "summary", "difficulty", "prerequisites", "likely_ds", "likely_tp", "order", "source_refs"):
                if key not in c:
                    errs.append(f"{cid}: clé manquante '{key}'")
            if not str(cid).startswith(f"{m}."):
                errs.append(f"{cid}: l'id doit commencer par '{m}.'")
            if cid in ids:
                errs.append(f"{cid}: id en double")
            ids[cid] = c.get("order", 0)
            orders.append(c.get("order", 0))
            if not 1 <= int(c.get("difficulty", 0)) <= 5:
                errs.append(f"{cid}: difficulty hors 1-5")
            for flag in ("likely_ds", "likely_tp"):
                v = c.get(flag, {})
                if not isinstance(v, dict) or "value" not in v or not v.get("reason"):
                    errs.append(f"{cid}: {flag} doit être {{value: bool, reason: str}}")
            if not c.get("source_refs") and not c.get("hors_cours"):
                errs.append(f"{cid}: aucune source_refs (si absent du cours: hors_cours=true)")
            concept_file = KNOWLEDGE / m / "concepts" / f"{cid}.md"
            if not concept_file.exists():
                errs.append(f"{cid}: fichier concepts/{cid}.md manquant")
    for ch in syl.get("chapters", []):
        for c in ch.get("concepts", []):
            for p in c.get("prerequisites", []):
                if p not in ids:
                    errs.append(f"{c['id']}: prérequis inconnu {p}")
                elif ids[p] >= c.get("order", 0):
                    errs.append(f"{c['id']}: prérequis {p} doit venir avant (order)")
    if len(set(orders)) != len(orders):
        errs.append("valeurs 'order' en double")
    return errs


def validate_quiz(path):
    errs = []
    q = load_json(path)
    if q is None:
        return [f"{path} introuvable"]
    m = q.get("matiere")
    syl = load_json(KNOWLEDGE / str(m) / "syllabus.json", {"chapters": []})
    known = {c["id"] for ch in syl["chapters"] for c in ch.get("concepts", [])}
    if not q.get("questions"):
        errs.append("aucune question")
    for i, item in enumerate(q.get("questions", []), 1):
        tag = item.get("id", f"#{i}")
        for key in ("id", "concept", "type", "question", "answer", "explanation"):
            if key not in item:
                errs.append(f"{tag}: clé manquante '{key}'")
        t = item.get("type")
        if t not in QUIZ_TYPES:
            errs.append(f"{tag}: type '{t}' invalide ({sorted(QUIZ_TYPES)})")
        if t == "qcm":
            ch = item.get("choices", [])
            letters = [chr(65 + k) for k in range(len(ch))]
            if len(ch) < 3:
                errs.append(f"{tag}: qcm avec moins de 3 choix")
            if item.get("answer") not in letters:
                errs.append(f"{tag}: answer doit être une lettre parmi {letters}")
        if t == "vf" and not isinstance(item.get("answer"), bool):
            errs.append(f"{tag}: vf -> answer true/false")
        if t == "trou" and not isinstance(item.get("answer"), list):
            errs.append(f"{tag}: trou -> answer = liste de réponses acceptées")
        if known and item.get("concept") not in known:
            errs.append(f"{tag}: concept inconnu {item.get('concept')}")
    return errs


def main():
    utf8_console()
    if len(sys.argv) < 3 or sys.argv[1] not in ("syllabus", "quiz"):
        sys.exit(__doc__)
    kind, target = sys.argv[1], sys.argv[2]
    if kind == "syllabus":
        targets = [m for m in subjects() if (KNOWLEDGE / m / "syllabus.json").exists()] if target == "all" else [target]
        results = {m: validate_syllabus(m) for m in targets}
    else:
        p = Path(target)
        results = {target: validate_quiz(p if p.is_absolute() else ROOT / p)}
    bad = 0
    for name, errs in results.items():
        if errs:
            bad += 1
            print(f"❌ {name}: {len(errs)} problème(s)")
            for e in errs[:40]:
                print(f"   - {e}")
        else:
            print(f"✅ {name}: valide")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
