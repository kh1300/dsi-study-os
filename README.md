<div align="center">

# 🎓 DSI Study OS

**A multi-agent study system built on Claude Code, made for ISET students (DSI 2.2).**
9 agents and 10 slash commands turn your course PDFs into lessons, guided labs, quizzes, mock exams and revision sheets, with spaced repetition.

![Claude Code](https://img.shields.io/badge/Claude_Code-agents_%2B_commands-d97757?logo=anthropic&logoColor=white)
![Python](https://img.shields.io/badge/Python-scripts-3776ab?logo=python&logoColor=white)
![SM-2](https://img.shields.io/badge/spaced_repetition-SM--2-6c5ce7)
![Language](https://img.shields.io/badge/explanations-FR_%2B_EN_%2B_Darija-0aa)

| Résumé expliqué (generated) | Pack DS (generated) |
|---|---|
| <img src="media/resume-bd-p1.png" width="400" alt="Generated databases revision sheet"> | <img src="media/pack-uml2-p1.png" width="400" alt="Generated UML exam pack"> |

</div>

## In English, in short

I joined my DSI 2.2 year late, with every subject graded by continuous assessment. So I built a study OS that catches me up fast:

- **`/ingest`** reads your course files (PDF, PPTX, DOCX, photos). Scanned pages are read by Claude's vision, so no OCR is needed.
- **`/learn`** gives one-concept private lessons with a diagram, an example, traps, a Darija line and 3 check questions.
- **`/tp`** runs guided labs: your code is executed, with 3-level hints.
- **`/quiz`** and **`/ds`** run quizzes and mock exams marked out of 20 with a strict marking scheme.
- **`/fiche`** writes revision sheets as Markdown, HTML and PDF. Every section names its source file.
- **`/review`**, **`/plan`** and **`/status`** handle spaced repetition (SM-2), a 7-day plan and a mastery dashboard.

Interactive agents (tutor, lab coach, quiz) run in the main thread. Batch agents (ingest, sheets, planning) run as sub-agents.
Progress is written only through `scripts/srs.py`, with a file lock, so parallel agents never corrupt it.

> Course material is **not** included. Drop your own files in `cours/<subject>/` and run `/ingest all`.

---

## 🇫🇷 Guide complet

Ton système de révision multi-agents pour la DSI 2.2 (ISET Sousse, Gr1). Tout tourne en local dans Claude Code.

## Démarrage (5 minutes)

1. Ouvre ce dossier (`dsi-study`) dans Claude Code.
2. Dépose tes fichiers dans `cours/<matière>/` (PDF, PPTX, DOCX, photos de TD, énoncés de TP):

| Dossier | Matière |
|---|---|
| `cours/lpic1/` | Atelier LPIC1 (TP) + Préparation LPIC1 (cours) |
| `cours/uml2/` | Modélisation Objet UML2 |
| `cours/poo/` | Programmation Objet + Atelier POO |
| `cours/bd/` | Bases de Données + Atelier BD |
| `cours/web-serveur/` | Atelier Développement côté serveur |
| `cours/framework-client/` | Atelier Framework côté client |
| `cours/droit/` · `cours/english/` · `cours/communication/` | Droit · High Tech English · Communication |

3. Tape `/ingest all` puis `/catchup DS uml2 2026-10-21, DS bd 2026-10-22` (avec tes vraies dates).

## Les commandes

| Commande | Ce que ça fait | Exemple |
|---|---|---|
| `/ingest <m\|all>` | Lit tes cours → texte brut, chapitres, concepts, prérequis, "tombe en DS ?" | `/ingest all` |
| `/learn <m> [ch]` | Cours particulier: **1 concept**, schéma, exemple, pièges, darija, 3 questions | `/learn uml2 ch1` |
| `/tp <m> [sujet]` | TP guidé style ISET, ton code est exécuté, indices en 3 niveaux | `/tp bd jointures` |
| `/quiz <m> [n]` | Quiz QCM / V-F / trous / code, une question à la fois, noté | `/quiz lpic1 10` |
| `/ds <m> [durée]` | DS blanc /20 avec barème, correction stricte | `/ds uml2 1h30` |
| `/fiche <m> [ch]` | Fiche 1-2 pages → `fiches/` en .md, .html, .pdf | `/fiche lpic1 ch1` |
| `/plan [dates DS]` | Planning 7 jours (max 3 blocs/jour, TP préparé la veille) | `/plan DS poo 2026-10-23` |
| `/review` | Révisions espacées du jour (ce que tu risques d'oublier) | `/review` |
| `/status` | Tableau de bord: maîtrise par matière, points faibles | `/status` |
| `/catchup` | Mode urgence: le chemin le plus rapide pour la semaine | `/catchup` |

## Routine conseillée (chaque jour)

| Moment | Commande | Durée |
|---|---|---|
| Début | `/review` | 10 min |
| Bloc 1 | `/tp <matière du TP de demain>` | 2 × 25 min |
| Bloc 2 | `/learn <matière prioritaire>` | 2 × 25 min |
| Bloc 3 (optionnel) | `/quiz` ou `/fiche` | 25 min |
| Fin | `/status` | 1 min |

## Où sont mes fichiers ?

| Dossier | Contenu |
|---|---|
| `knowledge/<m>/` | `raw.md` (texte du cours), `syllabus.json` (plan), `concepts/` (1 fichier par notion + tes leçons) |
| `fiches/<m>/` | Fiches de révision (.md / .html / .pdf) |
| `exercices/<m>/` · `exercices/<m>/solutions/` | Exercices et leurs solutions séparées |
| `exercices/ds/` | DS blancs + corrigés |
| `quiz/` | Banques de quiz (JSON) |
| `tp-lab/<m>/` | TP exécutables (énoncé, indices, solution testée) |
| `progress/` | Ta progression, planning, `dashboard.html` |

## Bon à savoir

- **Tout vient de tes cours.** Ce qui n'y est pas est marqué *hors cours*.
- **Pas d'OCR installé**: les pages scannées et les schémas sont lus par Claude (vision) pendant `/ingest`. Pour un OCR local en plus: `winget install UB-Mannheim.TesseractOCR`.
- **Fichiers .ppt / .doc**: ouvre-les et enregistre-les en .pptx / .docx (ou PDF).
- **LPIC1**: ce PC est sous Windows. Les commandes de base (ls, grep, chmod, scripts) sont testées ici; celles qui demandent un vrai Linux (useradd, systemctl...) sont marquées *à tester sur la VM du TP*.
- **SQL**: testé sur SQLite. Si ton prof utilise MySQL/Oracle, les différences sont signalées.
- Les scripts marchent aussi sans Claude: `python scripts/dashboard.py`, `python scripts/srs.py due`, `python scripts/schedule.py`.
- Test technique des scripts: `python scripts/selftest.py` (n'utilise pas tes données).
