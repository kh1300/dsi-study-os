---
description: Révisions espacées du jour (SM-2) — questions sur les concepts dus
argument-hint: [matiere] [max=10]
---

Arguments: **$ARGUMENTS** (matière optionnelle, nombre max optionnel, défaut 10).

1. `python scripts/srs.py due --json` (ajoute `--matiere <m>` si une matière est donnée).
2. Rien de dû → dis-le, montre les concepts les plus faibles (`python scripts/dashboard.py`) et propose `/learn <m>`. Stop.
3. Prends les N premiers concepts (déjà triés par priorité coef × manque). Pour chacun, pose **1 question** de rappel actif (de préférence ouverte: "Explique...", "Donne la commande...", "Qu'affiche..."), fondée sur `knowledge/<m>/concepts/<id>.md`. **Une question à la fois**, attends la réponse.
4. Après chaque réponse: ✅/❌ + correction en 1-2 lignes + `python scripts/srs.py grade <m> <id> <q> --source review`.
5. Fin: `| Concept | q | Prochaine révision |` + question de relance ("On revoit <concept raté> en profondeur avec /learn ?").
