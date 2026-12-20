---
story: "4-4"
title: Décompiler les réseaux écrits en Python
status: review
branch: feat/4-4-decompilation
---

# Story 4-4 : décompilation des réseaux écrits (piste 3)

## Objet

Montrer, réseau par réseau, si « le réseau est ce programme » : un agent traduit en Python les poids d'un réseau A gelé du lot 1, puis on mesure l'accord programme / réseau et programme / règles B. Source : Goworek et al. § 2.1.1 (deux agents traduisent Breakout en Python sans rien exécuter, accord 100 % sur 49 189 états), pipec. Argument de fond pour le témoin B.

## Décisions (validées par Anaël le 2026-12-20)

- Réseaux : les 4 A-programme 10⁵ comptés du lot 1 sur `legal_s` (Sonnet t1–t3, Fable t1 ; tableau des séances A de `docs/experiences/1-10-s-sonnet.md`, artefacts `.claude/worktrees/1-10s/runs/1/`). Décompilés par Sonnet 5.5 (abonnement), 1 séance par réseau.
- L'agent voit **les poids seuls** : manifeste (architecture, `encoder_id`) et tableaux de poids, description de la tâche, vocabulaire des types. Jamais le script générateur ni les règles déclarées au gel, ni le journal de la séance d'origine.
- Traduction **exacte** si accord ≥ 99 % avec le réseau sur le jeu réservé `heldout/legal_s` (seuil scellé dans `config/lots/lot-6.toml`).

## Conception (contrainte : réutiliser le harnais, pas de second harnais)

- Nouvelle méthode de séance `decompile` (`session/tools.py`, `Method`) : même déroulé que B (l'agent soumet un programme Python `predict(raw) -> label`, évalué par le chemin de B), avec en plus le réseau source passé par `--source-run runs/1/<dossier>` (empreintes vérifiées comme dans `retrain`).
- Le bac à sable de l'agent reçoit les poids et une fonction `encode(raw)` (le codec du réseau) dans sa charge utile ; jamais de chemin de fichier vers `data/`, `heldout/` ni `runs/`. Exécuter du code (sur les poids seuls ou sur les exemples non annotés) est une passe ; budget de passes et prédiction au gel (`predicted_accuracy`) selon la case du fichier de lot (contrat de 4-1).
- Prompt : description de la tâche + consigne « traduire ce réseau en un programme lisible qui donne la même sortie que lui ; préférer des règles nommées à une recopie des poids ». Le refus des littéraux > 512 nombres (AD-19) s'applique : il empêche de recopier les poids.
- Nouvelle commande `nnww decompile-check <dossier de séance gelé> --heldout-root …`, à part et après gel (comme `evaluate`) : exactitude du programme, accord avec le réseau source, accord avec chacune des 3 règles B Sonnet du lot 1 (`docs/rapport-lot1/b/legal_s-B-sonnet-5.5-t*.py`), et matrice d'accord par type d'erreur. Écrit `decompile.json` à côté de `eval.json`.

## Contraintes

- Aucun résultat gelé du lot 1 modifié ; sorties sous `runs/6/`.
- Lot sans fichier et méthodes existantes : catalogue, prompt, journal inchangés (tests existants verts sans changer leurs attentes).
- `evaluation/` reste sans torch.

## Critères d'acceptation

- **Given** une séance factice `decompile` **When** l'agent soumet un programme **Then** le bac à sable n'a reçu que poids, codec et exemples non annotés (test sur la charge utile) ; aucun chemin de fichier.
- **Given** un programme qui recopie exactement le réseau (fixture jouet) **When** `decompile-check` **Then** accord 100 % et « exacte » ; un programme constant donne l'accord attendu.
- **Given** un dossier source dont l'empreinte diffère du journal **Then** refus.
- **Given** `--method decompile` sans `--source-run` **Then** refus.

## Exécution (orchestrateur, après revue)

`config/lots/lot-6.toml` complété (cases `decompile`, prédictions) et commité avant la première séance ; 4 séances Sonnet (0 $ facturé, 4 à 8 $ d'équivalent API) ; `docs/experiences/4-4-decompilation.md` : tableau par réseau (exactitude réseau, exactitude programme, accord, exacte oui/non, accord avec B, longueur du programme contre taille effective du réseau) et lecture des programmes.
