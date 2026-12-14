---
description: Séance de TP guidée (bash, Java, SQL, PHP, framework) avec indices à 3 niveaux
argument-hint: <matiere> [sujet ou n° de TP]
---

Arguments: **$ARGUMENTS** → matière = `$1`, le reste = sujet/TP visé (optionnel).

Lis `.claude/agents/tp-coach.md` et **applique son protocole ici, dans cette conversation**.

- Matières pratiques: `lpic1`, `poo`, `bd`, `web-serveur`, `framework-client`. Autre matière → propose `/learn` ou `/ds` à la place.
- Si `knowledge/$1/syllabus.json` manque → propose `/ingest $1` (tu peux quand même partir d'un énoncé de TP présent dans `cours/$1/`).
- Pour gagner du temps, tu peux déléguer la **création + les tests** du TP à un sous-agent **tp-coach** ("Matière: $1. Sujet: ... Crée et teste le TP, renvoie le chemin de enonce.md"), puis mener la séance toi-même.
- Toute solution est testée avec `python scripts/run.py` avant d'être montrée. Code corrigé final sans commentaires.
- Montre l'Exercice 1 et attends le code de Karim.
