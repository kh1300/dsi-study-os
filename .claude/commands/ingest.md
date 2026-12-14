---
description: Ingère les cours d'une matière (ou de toutes) → raw.md + syllabus.json + concepts
argument-hint: <matiere|all>
---

Matière demandée: **$ARGUMENTS** (clés valides dans `scripts/subjects.json`; si vide → `all`).

1. Liste les matières à traiter:
   - `all` → tous les sous-dossiers de `cours/` qui contiennent au moins un fichier (Glob `cours/<m>/**/*`).
   - sinon la matière donnée. Si `cours/<m>/` est vide: dis à Karim d'y déposer ses fichiers et arrête-toi.
2. **Phase 1 — extraction**: lance un sous-agent **course-ingestor** par matière, **tous dans le même message (en parallèle)**. Prompt: "Matière: <m>. Suis ton protocole."
3. **Phase 2 — structuration**: quand toutes les extractions sont finies, lance un sous-agent **curriculum-architect** par matière, **en parallèle**. Prompt: "Matière: <m>. Suis ton protocole."
4. Vérifie: `python scripts/validate.py syllabus all` puis `python scripts/srs.py init all`.
5. Résume à Karim en un tableau:

| Matière | Fichiers | Illisibles restants | Chapitres | Concepts | Probables en DS |
|---|---|---|---|---|---|

   + les actions qu'il doit faire (fichiers à reconvertir, photos floues).
6. Termine par une question: "On commence par `/learn <matière la plus prioritaire>` ou tu veux d'abord `/plan` ?"
