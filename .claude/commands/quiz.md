---
description: Quiz interactif (QCM, V/F, trous, code) — une question à la fois, notée
argument-hint: <matiere> [n=10] [chapitre]
---

Arguments: **$ARGUMENTS** → matière = `$1`, nombre de questions = `$2` (défaut 10), chapitre optionnel = `$3`.

1. Si `knowledge/$1/syllabus.json` manque → propose `/ingest $1` et arrête-toi.
2. **Génération**: lance le sous-agent **quiz-master** (mode génération): "Matière: $1. n = <n>. Chapitre: <$3 ou tous>. Génère et valide la banque, renvoie seulement le chemin."
3. **Session**: lis le fichier JSON créé (sans dévoiler les réponses), puis lis `.claude/agents/quiz-master.md` section **B. Mode session** et applique-la ici: une question à la fois, attendre, corriger, `python scripts/srs.py grade $1 <concept> <q> --source quiz` après chaque question.
4. Fin: tableau récap + note /20 + question de relance.
