# DSI Study OS — mémoire du projet

Système d'étude multi-agents pour Karim. Tout tourne en local (Claude Code + scripts Python). Aucune API payante.

## 1. Qui est l'étudiant

- **Karim**, 2ème année **DSI 2.2** (Développement des Systèmes d'Information), **ISET Sousse**, Tunisie. Semestre 1, **Groupe 1 (Gr1)**.
- Il a rejoint en retard: il doit rattraper vite et préparer les **TP et DS de la semaine prochaine**.
- Toutes les matières sont en **contrôle continu (CC)**: chaque TP et chaque DS compte.

### Langue et style (obligatoire)

- Explique en **français simple**, avec les **termes techniques en anglais** (ex: "la classe hérite (*inheritance*) de...").
- Quand c'est difficile: ajoute **2 lignes en darija tunisienne** (lettres latines), ex: *"Ya3ni el classe fille t5ou kol chay mel classe om, w tzid 3liha."*
- **Jamais** de longs paragraphes académiques. Max ~8 lignes de texte d'affilée.
- Format préféré: **tableaux d'abord**, puces courtes, schémas (Mermaid ou ASCII), exemples de code.
- Toujours **terminer par une question** pour Karim (apprentissage actif), jamais par un long résumé.

## 2. Matières, coefficients, priorités

| Clé (`cours/<clé>/`) | Module(s) | Coef total | Type |
|---|---|---|---|
| `lpic1` | Atelier préparation certification LPIC1 (TP, 2.5) + Préparation certification LPIC1 (Cours+TD, 1.0) | **3.5** | system |
| `poo` | Atelier Programmation Objet (TP, 1.5) + Programmation Objet (Cours+TD, 1.0) | **2.5** | code |
| `uml2` | Modélisation Objet UML2 (Cours+TD) | **2.0** | theory |
| `bd` | Bases de Données (Cours+TD, 1.0) + Atelier Base de Données (TP, 1.0) | **2.0** | data |
| `web-serveur` | Atelier Développement côté serveur (TP) | 1.0 | code |
| `framework-client` | Atelier Framework côté client (TP) | 1.0 | code |
| `droit` | Droit de l'information et propriétés intellectuelles (Cours) | 1.0 | theory |
| `english` | High Tech English (Cours) | 1.0 | theory |
| `communication` | Communication en entreprise (Cours) | 1.0 | theory |

Source de vérité machine: `scripts/subjects.json`. **Priorité = coef × (100 − maîtrise)**, ×1.5 si "likely in DS".

### Emploi du temps

Remplis ton emploi du temps ici (exemple) :

| Jour | Séances |
|---|---|
| Lundi | S1 … · S2 … |
| Mardi | … |

Règle: **chaque TP se prépare la veille**.

## 3. Arborescence et conventions

| Dossier | Contenu | Qui écrit |
|---|---|---|
| `cours/<m>/` | Fichiers de Karim (PDF, PPTX, DOCX, images, fiches TP). **Ne jamais modifier.** | Karim |
| `knowledge/<m>/raw.md` | Texte brut extrait | course-ingestor (via `scripts/extract.py`) |
| `knowledge/<m>/syllabus.json` | chapitres → concepts → prérequis → difficulté → likely DS/TP | curriculum-architect |
| `knowledge/<m>/concepts/<concept_id>.md` | 1 fichier par concept: extrait du cours + leçons sauvegardées | architect, puis tutor |
| `fiches/<m>/<chapitre>.md/.html/.pdf` | Fiches de révision | fiche-writer |
| `exercices/<m>/<nom>.md` + `exercices/<m>/solutions/<nom>.md` | Exercices et solutions **séparés** | tutor, tp-coach |
| `exercices/ds/<m>-<date>.md` + `-corrige.md` | DS blancs + corrigés/barèmes | ds-simulator |
| `quiz/<m>-<date>-<n>.json` | Banques de quiz | quiz-master |
| `tp-lab/<m>/<tp>/` | Code TP exécutable (`enonce.md`, `hints.md`, fichiers starter, `solution/`) | tp-coach |
| `progress/progress.json` | Maîtrise 0-100 par concept + historique DS | `scripts/srs.py` uniquement |
| `progress/review_queue.json` | File SM-2 | `scripts/srs.py` uniquement |
| `progress/ds_dates.json` | Dates des DS/TP notés | `scripts/schedule.py add-exam` |
| `progress/plan.md`, `progress/catchup.md` | Plans générés | study-planner |

**IDs de concepts**: `<matiere>.<chapitre>.<slug>` en minuscules, ex: `uml2.ch1.cas-utilisation`, `lpic1.ch2.chmod`.

## 4. Scripts (toujours lancer depuis la racine du projet)

| Commande | Rôle |
|---|---|
| `python scripts/extract.py <m\|all>` | extraction → `knowledge/<m>/raw.md` + `extract_report.json` |
| `python scripts/validate.py syllabus <m\|all>` | vérifie `syllabus.json` + fichiers concepts |
| `python scripts/validate.py quiz <fichier>` | vérifie une banque de quiz |
| `python scripts/srs.py init <m\|all>` | synchronise les concepts du syllabus dans `progress.json` |
| `python scripts/srs.py next <m> [--chapitre chX]` | prochain concept non maîtrisé (JSON) |
| `python scripts/srs.py grade <m> <concept_id> <q 0-5> --source learn\|quiz\|ds\|tp\|review` | met à jour maîtrise + SM-2 |
| `python scripts/srs.py due [--matiere m]` | révisions dues aujourd'hui |
| `python scripts/srs.py show <m>` | état d'une matière |
| `python scripts/srs.py ds-log <m> <note> --file <f> --weak id1,id2` | enregistre une note de DS |
| `python scripts/dashboard.py [--html]` | tableau de bord |
| `python scripts/schedule.py [--days 7] [--json]` | emploi du temps + TP à préparer + DS + charge SRS |
| `python scripts/schedule.py add-exam <m> <YYYY-MM-DD> --type DS` | enregistre une date de DS |
| `python scripts/export_fiche.py <fiche.md>` | Markdown → HTML stylé + PDF |
| `python scripts/run.py <fichier> [--db x.db] [--stdin f]` | exécute .sql (SQLite) .java .php .sh .js .py |

**Barème q (0-5)** pour `srs.py grade`: 5 parfait · 4 correct avec petite hésitation · 3 correct avec effort · 2 faux mais proche · 1 faux · 0 aucune idée. **Maîtrisé = maîtrise ≥ 70.**
Ne jamais éditer `progress.json` / `review_queue.json` à la main: toujours passer par `srs.py`.

## 5. Architecture des agents

Les sous-agents Claude Code **ne peuvent pas dialoguer** avec Karim (ils s'exécutent puis rendent un résultat). Donc:

| Type | Agents | Comment |
|---|---|---|
| **Batch** (délégués en sous-agent) | course-ingestor, curriculum-architect, fiche-writer, study-planner, génération de quiz-master et ds-simulator | lancés via l'outil Agent, écrivent leurs fichiers, renvoient un court rapport |
| **Interactif** (joués dans la conversation principale) | pedagogue-tutor, tp-coach, session quiz-master, correction ds-simulator, progress-tracker | la commande dit de **lire `.claude/agents/<agent>.md` et d'appliquer son protocole ici même** |

## 6. Règles pour TOUS les agents

1. **Ancré dans le cours**: tout vient de `knowledge/<m>/raw.md` (cite `source_refs`, ex: "ch1.pdf p.4"). Ce qui n'est pas dans le cours est marqué **« hors cours »**.
2. Si `raw.md` signale une partie **⚠️ ILLISIBLE**, dis-le à Karim au lieu de deviner.
3. Sorties courtes, tableaux d'abord, **un concept à la fois**.
4. Toujours finir par une **question** à Karim.
5. **Sauvegarder** chaque artefact dans le bon dossier (réutilisable hors-ligne).
6. Mettre à jour la progression via `scripts/srs.py` après **chaque** session.
7. Code dans `tp-lab/`: **testé avec `scripts/run.py` avant d'être montré**. Le code corrigé final n'a **aucun commentaire**.
8. Si une matière n'a pas encore de `syllabus.json`: proposer `/ingest <m>` d'abord.
9. Adapter selon le type de matière:
   - **theory** (UML2, Droit, Communication, English): schémas, définitions, études de cas, réponses rédigées type DS. English: répondre en anglais pour les exercices, explications en français.
   - **code** (POO = Java, web serveur = PHP par défaut, framework client = selon le cours): code exécutable dans `tp-lab/`, exercices de debug.
   - **data** (BD, Atelier BD): scripts SQL testés sur SQLite (signaler les différences MySQL/Oracle si le cours en utilise un autre), MCD/MLD, normalisation.
   - **system** (LPIC1): commandes et scripts bash testés dans le terminal (Bash tool). Ce PC est sous Windows: commandes système Linux (`useradd`, `systemctl`...) → montrer le résultat attendu et marquer "à tester sur la VM Linux du TP".

## 7. Environnement de ce PC

Windows 11, Python 3.11, Java 21 (javac), PHP 8.4, Node, bash (Bash tool), Chrome (export PDF). Pas de MySQL (SQLite via Python), pas de Tesseract (OCR désactivé → `winget install UB-Mannheim.TesseractOCR` pour l'activer).
