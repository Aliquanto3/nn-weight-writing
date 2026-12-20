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

## Revue

### Passe 1 (2026-12-20, SHA revu 24593d5, CI absente)

Branche rebasée sur origin/main 473490c (1 commit, aucun perdu). Pas de CI de branche avant l'ouverture de la PR (CI sur `pull_request`) : suite complète jouée en local.

- Important · medium · second avis (filter.py:257) · corrigé · AD-19 laisse passer 512 nombres + 8 Kio de bytes : `decompile-check` écrit `literal_payload` (nombres, octets de chaînes/bytes, équivalent nombres à 4 octets par nombre) et `literal_payload_flag` au-delà de 512 ; signalé, sans refus, AD-19 inchangé (`filter.literal_counts` compte comme `check`).
- Important · medium · second avis (cli.py) · corrigé · `--threshold` remplaçait le seuil scellé : refusé (code 2) s'il diffère de `[thresholds].decompile_exact_agreement` ; `decompile.json` écrit `threshold_source`.
- Important · medium · second avis (cli.py, run.py) · corrigé · source non pré-enregistrée : champ de case `source_run` (nom de dossier, sans chemin), obligatoire pour `decompile`, interdit sinon ; `nnww session` (`_case_mismatch`), `run_session` et `decompile-check` refusent une autre source ; `decompile-check` refuse aussi une séance sans case quand le lot a un fichier.
- Nit · low · second avis (decompile.py:78) · corrigé · `None == None` comptait comme accord : une sortie `None` n'est jamais un accord (accord et matrice).
- Nit · low · second avis (decompile.py:175) · corrigé · règles B indexées par nom de fichier : clé = chemin tel que passé (doublon refusé), `rules_sha256` écrit.
- Nit · low · second avis (session/decompile.py:60) · corrigé · source au gel non valide ou sans manifeste : refus nommé (`invalid_freeze`, « pas un réseau ») dans `load_source` et dans `decompile-check`, avant toute lecture du réservé.
- Revue propre : aucune fuite trouvée (manifeste réduit à `encoder` et `layers`, script générateur et journal source jamais chargés, table `encode` limitée aux exemples non annotés du paquet, aucun chemin dans la charge utile), passe sans score, log de passe journalisé dans `tool_call` ; A, B et lot 1 inchangés (catalogue de B partagé par `tool_family`). Complexité : 0 constat.

### Passe 2 (2026-12-20, SHA revu e7d897c, CI verte)

Branche à jour d'origin/main (aucun rebase nécessaire). Relecture limitée au correctif de la passe 1.

- Les six correctifs tiennent : `literal_counts` compte exactement comme `check` (AD-19 inchangé), drapeau > 512 ; `--threshold` différent du seuil scellé refusé, `threshold_source` écrit ; `source_run` obligatoire pour `decompile`, interdit sinon, nom sans chemin, contrôlé par `_case_mismatch`, `run_session` et `decompile-check` ; `None` jamais un accord ; règles B par chemin avec `rules_sha256` ; source au gel non valide refusée avant le réservé.
- Nit · low · reviewer (tests) · corrigé · refus de `run_session` sur une source autre que celle de la case non testé directement (la CLI refuse avant) : test `test_run_session_refuses_a_source_other_than_the_one_of_the_case`.
- Nit · low · reviewer (evaluation/decompile.py) · rejeté · les clés de `rules_sha256` gardent le chemin tel que passé (absolu possible) : `decompile.json` reste sous `runs/`, ignoré par git. Complexité : 0 constat.
