---
description: Plan d'étude des 7 prochains jours (coefs, emploi du temps Gr1, DS, révisions SRS)
argument-hint: [dates de DS, ex: "DS uml2 2026-10-22, DS bd 2026-10-23"]
---

Infos de Karim: **$ARGUMENTS**

1. Si des dates de DS/TP notés sont données: enregistre chacune avec `python scripts/schedule.py add-exam <m> <YYYY-MM-DD> --type DS` (convertis "mercredi prochain" etc. en date réelle d'après la date du jour).
2. Lance le sous-agent **study-planner**: "Mode /plan. Infos de Karim: $ARGUMENTS. Écris progress/plan.md."
3. Affiche le tableau du plan (lis `progress/plan.md`), puis: "Ton bloc de maintenant: `<commande>`. On commence ?"
4. S'il n'y a aucune date de DS enregistrée (`progress/ds_dates.json` vide ou absent), demande-les à la fin en une ligne.
