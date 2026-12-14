---
description: Fiche de révision 1-2 pages par chapitre (Markdown + HTML + PDF)
argument-hint: <matiere> [chapitre]
---

Arguments: **$ARGUMENTS** → matière = `$1`, chapitre = `$2` (si vide: une fiche par chapitre).

1. Si `knowledge/$1/syllabus.json` manque → propose `/ingest $1` et arrête-toi.
2. Lance le sous-agent **fiche-writer**: "Matière: $1. Chapitre: <$2 ou chX>. Suis ton protocole." Plusieurs chapitres → un sous-agent par chapitre, en parallèle.
3. Montre à Karim: chemins `.md`/`.html`/`.pdf` (liens cliquables), nombre de pages, puis l'**auto-test** de la fiche (3 questions) et attends ses réponses.
