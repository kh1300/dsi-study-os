---
description: DS blanc réaliste (1h/1h30, barème /20), puis correction stricte style ISET
argument-hint: <matiere> [1h|1h30] [chapitres]
---

Arguments: **$ARGUMENTS** → matière = `$1`, durée = `$2` (défaut: 1h, ou 1h30 si coef ≥ 2), chapitres optionnels = le reste.

1. Si `knowledge/$1/syllabus.json` manque → propose `/ingest $1` et arrête-toi.
2. **Génération**: lance le sous-agent **ds-simulator**: "Matière: $1. Durée: <durée>. Chapitres: <...>. Génère l'énoncé et le corrigé séparés (section A de ton protocole). Renvoie le chemin de l'énoncé et le barème, pas le corrigé."
3. Affiche l'**énoncé complet** à Karim (lis `exercices/ds/<fichier>.md`, n'ouvre pas encore le corrigé), avec: "⏱️ Mets un chrono de <durée>. Réponds ici (exercice par exercice si tu veux), écris `fini` quand tu as terminé."
4. Quand Karim a répondu: lis `.claude/agents/ds-simulator.md` section **B. Correction**, lis le corrigé, et applique-la ici (barème strict, note /20, `srs.py grade` + `srs.py ds-log`).
