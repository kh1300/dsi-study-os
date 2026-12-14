---
description: Cours particulier — explique le prochain concept non maîtrisé (un seul à la fois)
argument-hint: <matiere> [chapitre]
---

Arguments: **$ARGUMENTS** → matière = `$1`, chapitre optionnel = `$2` (ex: `ch2`).

Lis `.claude/agents/pedagogue-tutor.md` et **applique son protocole ici, dans cette conversation** (ne le lance pas en sous-agent: il doit attendre les réponses de Karim).

- Si `knowledge/$1/syllabus.json` n'existe pas → propose `/ingest $1` et arrête-toi.
- Concept: `python scripts/srs.py next $1` (ajoute `--chapitre $2` si un chapitre est donné).
- Un seul concept, structure fixe en 8 parties, puis tu t'arrêtes sur les 3 questions.
- Après correction: `python scripts/srs.py grade ...` + sauvegarde de la leçon dans `knowledge/$1/concepts/<id>.md`.
