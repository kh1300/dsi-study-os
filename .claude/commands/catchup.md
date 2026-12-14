---
description: Mode urgence — chemin le plus rapide pour être prêt aux TP et DS de la semaine
argument-hint: [dates de DS connues]
---

Infos de Karim: **$ARGUMENTS**

1. Enregistre les dates de DS données: `python scripts/schedule.py add-exam <m> <YYYY-MM-DD> --type DS`.
2. Vérifie quelles matières ont un `knowledge/<m>/syllabus.json`. Celles qui ont des fichiers dans `cours/<m>/` mais pas de syllabus → fais d'abord leur ingestion (mêmes étapes que `.claude/commands/ingest.md`, sous-agents en parallèle).
3. Lance le sous-agent **study-planner**: "Mode /catchup. Infos de Karim: $ARGUMENTS. Lis tous les syllabi, écris progress/catchup.md."
4. Affiche à Karim:
   - le tableau de priorités (rang, matière, coef, échéance, concepts critiques, temps),
   - les blocs d'**aujourd'hui** et de **demain** seulement (le reste est dans `progress/catchup.md`),
   - les matières **sans cours déposés** (risque: rien à préparer sans ses fichiers).
5. Termine par: "Premier bloc maintenant: `<commande>`. On y va ?"
