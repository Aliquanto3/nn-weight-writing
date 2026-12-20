---
story: "4-1"
title: Fichier de lot et prédiction scellée
status: review
branch: feat/4-1-prediction-scellee
---

# Story 4-1 : fichier de lot et prédiction scellée (piste 1)

## Objet

Deux choses, qui servent à toutes les stories de l'epic 4 (plan : `docs/PISTES.md`, section « Plan du 2026-12-20 ») :

1. **Fichier de lot** `config/lots/lot-N.toml` : pour chaque nouveau lot, protocole et seuils commités avant la première séance (pré-enregistrement). Il déclare les cases, le budget de passes de chaque case, le plafond facturé du lot et la prédiction de l'expérimentateur par case.
2. **Prédiction de l'agent** : au gel, l'agent donne l'exactitude qu'il attend sur le jeu réservé ; elle est journalisée avant l'événement de gel. Le tableau du lot compare prévisions et mesure.

Source : Garrido-Merchán (score attendu scellé avant chaque construction), `docs/veille-concurrence-2026-12-20.md`.

## Contraintes (ce qui ne bouge pas)

- `config/protocol.toml` : **octets inchangés** (son sha256 est dans les journaux du lot 1).
- Lot sans fichier `config/lots/lot-N.toml` (lot 1, jouet) : comportement, prompt, catalogue d'outils et journal **inchangés**.
- Non-régression : `nnww table --lot 1` rend un `docs/mesures/lot1.md` identique à l'actuel (même entrées → même sortie ; test sur les artefacts de test existants, et pas de nouvelle colonne quand le lot n'a pas de fichier).
- Catalogue d'outils et prompt système identiques quel que soit le pilote (CAP-3) pour un même lot.
- Aucun gradient, aucun score renvoyé à l'agent (une passe renvoie les sorties, jamais un score) ; la prédiction n'ouvre aucun accès au réservé.
- `config.py` reste le seul lecteur des fichiers de `config/` (AD-6).

## Contrat du fichier de lot (fixé, ne pas renommer)

```toml
[lot]
id = 4                     # doit égaler N du nom de fichier et --lot
title = "Compléments juridiques"
cap_usd = 15.0             # plafond facturé du lot ; prime sur lot_caps_usd de protocol.toml pour ce lot

[thresholds]               # table libre, recopiée telle quelle dans le rapport (documentation des seuils)

[[case]]
id = "S-Aprog-1e5-p0"      # unique dans le fichier ; [A-Za-z0-9._-]+
task = "legal_s"
dataset = "train"          # comme --dataset de nnww session
method = "A-program"       # A-program | A-literal | B
model = "sonnet-5.5"       # nom dans models.toml
size = 100000              # optionnel, comme --size
attempts = 3               # entier ≥ 1
pass_budget = 0            # optionnel, entier ≥ 0 ; défaut : pass_budget de protocol.toml
predicted_accuracy = 80.0  # prédiction de l'expérimentateur, en %, 0 à 100
```

- `nnww session --lot N` : si `config/lots/lot-N.toml` existe, `--case ID` est obligatoire ; task, dataset, method, model et size de la ligne de commande doivent coïncider avec la case (sinon refus, code de sortie non nul, message clair) ; `--attempt` ≤ `attempts`. Sans fichier, `--case` est refusé.
- `pass_budget = 0` : l'outil d'exécution reste au catalogue (catalogue identique), toute passe est refusée et journalisée comme une passe au-delà du budget ; le prompt annonce un budget de 0.
- L'événement `open` du journal porte en plus `lot_file_sha256`, `case_id` et le budget de passes effectif.
- Plafond : la réservation d'une séance du lot N se contrôle contre `cap_usd` du fichier ; le plafond projet (`project_cap_usd`) reste contrôlé sur la dépense réelle.

## Prédiction de l'agent

- Pour un lot avec fichier : l'outil de gel exige `predicted_accuracy` (nombre de 0 à 100, exactitude attendue sur le jeu réservé). Absente ou hors bornes : gel refusé avec un code de refus nommé, sans consommer de passe ; une tentative de gel refusée compte comme aujourd'hui dans `max_freeze_attempts`.
- Le harnais écrit un événement `prediction` (valeur, horodatage) **avant** l'événement de gel. Le prompt système du lot dit à l'agent qu'il devra donner cette prédiction au gel.
- Journal : version de schéma 2 pour les lots avec fichier (constante de code, pas dans `protocol.toml`) ; le lecteur accepte 1 et 2.

## Tableau du lot (`nnww table --lot N`)

Seulement si le lot a un fichier : trois colonnes ajoutées à la table des cases, « Prévu (protocole) », « Prévu (agent, moy.) », « Écart mesuré − prévu (agent) », et une section « Prédictions » : par case, prévision de l'expérimentateur, prévision moyenne de l'agent, exactitude mesurée, écarts, et erreur absolue moyenne de chaque prévisionniste. Le `lot<N>.json` porte les mêmes champs.

## Critères d'acceptation

- **Given** `config/lots/lot-9.toml` valide (fixture de test) **When** on charge la config **Then** cases, plafond et seuils sont lus ; un fichier invalide (id en double, `pass_budget` négatif, `predicted_accuracy` hors 0–100, `[lot].id` ≠ N) est refusé avec un message qui nomme le champ.
- **Given** une séance du pilote factice sur un lot avec fichier et `pass_budget = 0` **When** l'agent demande une passe **Then** elle est refusée et journalisée, et le gel avec prédiction réussit.
- **Given** un gel sans `predicted_accuracy` sur un lot avec fichier **Then** refus nommé, aucun événement de gel ; avec prédiction **Then** l'événement `prediction` précède le gel dans le journal.
- **Given** un lot sans fichier **When** séance factice **Then** catalogue, prompt et journal sont ceux d'avant (tests existants verts sans modification de leurs attentes).
- **Given** des artefacts de test d'un lot avec fichier **When** `nnww table --lot N` **Then** les colonnes et la section « Prédictions » apparaissent, avec les bons écarts.

## Tests à réaligner ou à étendre

`tests/test_config.py`, `tests/test_tools.py`, `tests/test_service.py`, `tests/test_cli_session.py`, `tests/test_claude_code.py` (première requête), `tests/test_api_driver.py`, `tests/test_report_table.py`, les tests de journal. Les attentes existantes pour un lot sans fichier ne changent pas.

## Hors périmètre

Les fichiers des lots 2, 4, 5 (stories 4.2 à 4.6). Aucune séance réelle.

## Décisions d'implémentation (là où la spec laissait du jeu)

- Lecture : `config.load_lot(lot, lots_dir=None, models=None, protocol=None)` renvoie `None` sans fichier ; champs inconnus d'une case refusés ; `model` vérifié contre `models.toml` ; 0 < `cap_usd` ≤ `project_cap_usd` ; 0 ≤ `pass_budget` ≤ `pass_budget` de `protocol.toml` (20). Pas de contrôle de somme des `cap_usd` entre fichiers : le plafond projet reste contrôlé sur la dépense réelle à chaque réservation.
- Unicité : `run_session` refuse (`CaseAlreadyFrozen`, `nnww session` en code 3) d'ouvrir une séance si une séance gelée existe déjà pour le même lot, la même case et la même tentative ; une séance en erreur se rejoue.
- Budget nul : aucune « dernière passe », donc soumissions et déclarations restent permises (le refus `mutation_after_budget` ne joue que pour un budget > 0) ; toute passe est refusée en `pass_budget_exhausted` (« budget de 0 passe : aucune passe permise »). Le prompt ajoute alors un paragraphe « Budget de cette séance : 0 passe ».
- Prédiction : le schéma de freeze du lot déclare `predicted_accuracy` (`number`, 0–100, requis) pour le modèle, mais le service la juge lui-même dans freeze, après décompte de la tentative : codes `prediction_missing` (absente ou `null`) et `prediction_invalid` (non numérique, booléen, non fini, hors bornes, entier géant compris). La **première prédiction valide reçue** est scellée aussitôt (événement `prediction`, avant toute autre vérification du gel) et fait foi même si ce gel échoue ensuite ; les suivantes restent exigées et valides mais ne figurent que dans `tool_call`. Un lot sans fichier garde le refus `invalid_arguments` (« argument inconnu : predicted_accuracy »).
- Journal : `lot_file_sha256` et `case_id` sont omis de `open` quand ils valent `None` (`Event.OMIT_IF_NONE`), donc un journal de lot sans fichier est octet pour octet celui d'avant ; version 2 = constante `LOT_FILE_SCHEMA_VERSION` ; le lecteur refuse toute version hors {1, 2}.
- CLI : `nnww session --case ID --lots-dir DIR` et `nnww table --lots-dir DIR` (défaut `config/lots/`) ; refus en code 2.
- Tableau : valeurs de prévision en points de % (`*_pct`) ; mesure = exactitude principale après décisions ; prévision de l'agent = moyenne des prédictions scellées des séances comptées après décisions (`agent_n`) ; écart de l'agent apparié séance par séance sur les seules séances comptées gelées et évaluées (`agent_paired_n`), colonne « Écart mesuré − prévu (agent, gelées) » ; l'écart du protocole reste calculé sur l'exactitude principale (non gelées comptées 0) ; section « 1 bis. Prédictions » (sans renuméroter les sections) avec les seuils du fichier ; plafond du lot pris dans `cap_usd`. Plusieurs cases du fichier dans une même case du tableau : avertissement, prévision du protocole non comparée.
- Non-régression du lot 1 : vérifiée par les tests (sortie identique avec ou sans dossier de lots, aucune colonne ni section) ; les artefacts réels `runs/1/` ne sont pas dans le worktree, la comparaison avec `docs/mesures/lot1.md` n'a pas été rejouée.

## Revue

### Passe 1 (2026-12-20, SHA revu 2997ba8, CI absente)

CI de branche : déclenchée par la PR seulement, branche non poussée (consigne de l'orchestrateur) ; ruff et suite complète locales à la place. Base : `origin/main` 4d19d21, à jour.

- Important · medium · second avis 1 · corrigé · `math.isfinite(10**400)` levait `OverflowError` hors `ToolRefusal` (séance en erreur) ; `isfinite` ne s'applique plus qu'aux flottants, refus `prediction_invalid` ; test `test_huge_integer_prediction_refused_not_error`.
- Important · medium · second avis 2 · corrigé · mesure (non gelées à 0) contre prévision de l'agent (gelées) : écart de l'agent désormais apparié par séance gelée et évaluée, `agent_paired_n`, colonnes renommées ; test du lot 9 étendu (séance non gelée avec prédiction : comptée dans la moyenne, pas dans l'écart).
- Important · medium · second avis 3 · corrigé · rien n'empêchait une seconde séance gelée pour la même case et tentative : `frozen_case_session` + `CaseAlreadyFrozen` ; tests CLI (code 3, rien d'ouvert) et unitaire (séance en erreur, journal tronqué, autre tentative).
- Important · medium · second avis 4 · corrigé · `pass_budget` sans borne haute : ≤ `pass_budget` de `protocol.toml` ; test paramétré.
- Important · medium · second avis 5 · corrigé · `cap_usd` ≤ `project_cap_usd` à la lecture, plafond projet toujours contrôlé à la réservation ; test `test_reserve_uses_lot_file_cap_and_keeps_project_cap`.
- Nit · low · second avis 6 · rejeté (couvert) · non-régression du lot 1 vérifiée par l'orchestrateur sur les artefacts réels : `lot1.md` et `lot1.json` identiques octet pour octet.
- Important · low · second avis 7 · corrigé · prédiction scellée au premier gel valide, même si ce gel échoue ; test `test_first_valid_prediction_sealed_even_if_freeze_fails`.
- Nit · low · second avis 8 · corrigé par 7 · la prédiction est écrite avant `_write_frozen` ; journal relu par `read_records` dans le test de 7.
- Nit · low · second avis (MCP) · corrigé · le catalogue servi par MCP au faux `claude` est comparé à `catalogue("B", prediction=True)`.
- Important · low · revue · corrigé · prompt à budget 0 : « Après la dernière passe, seul freeze reste permis » pouvait faire croire que seul freeze était permis ; le paragraphe précise que les autres outils restent permis (piste 6).
- Nit · low · revue · reporté · le contrôle d'unicité n'est pas atomique : deux lancements simultanés de la même case et tentative passent tous deux ; sans objet tant que les séances d'une case sont lancées en série.
- Pre-existing · low · revue · reporté · `test_timeout_after_freeze_keeps_frozen` (et, dans la suite complète, `test_session_timeout_kills_process_tree`) échoue sur ce poste chargé, aussi sur `main` 4d19d21 : avec un délai de séance de 3 s, le faux `claude` n'atteint pas le premier outil (journal `open`, `end`) ; test de délai sensible à la charge, à revoir hors story (délai plus large ou départ du chrono après l'init).
- Complexité : 0 constat (le contrôle d'unicité lit la première ligne de chaque journal du lot, une fois par ouverture).

Protocole vérifié : aucun score renvoyé (freeze renvoie `{"frozen": true}`, refus de prédiction sans mesure), aucune passe à budget 0, `config/protocol.toml` inchangé, lot sans fichier inchangé (journal v1, prompt, catalogue).

### Passe 2 (2026-12-20, SHA revu 4799c2b, CI verte)

Relecture limitée au correctif de la passe 1 (`2997ba8..4799c2b`) ; base `origin/main` 4d19d21, à jour. CI de PR verte sur les trois OS.

- (a) vérifié : `_check_prediction` lève avant le scellement (prédiction absente ou invalide, dont 10**400 et booléens), et l'épuisement des tentatives de gel est contrôlé avant ; seule la première prédiction valide est écrite, `collect` n'en lit donc qu'une.
- (b) vérifié : `frozen_case_session` ne fait que lire (`open` en lecture), ignore les séances sans `freeze` (rejouables), les autres cases et tentatives, et les lignes tronquées.
- (c) vérifié : `load_lot` rend `None` avant toute lecture de `protocol.toml`, contrôle d'unicité, prédiction et colonnes de rapport conditionnés au fichier de lot ; le paragraphe budget 0 n'apparaît que pour `pass_budget == 0`, impossible sans fichier de lot.
- Nit · low · revue · rejeté · la ligne Complexité de la passe 1 dit « première ligne » : pour la case cherchée, le journal est lu jusqu'au `freeze` ; reste linéaire, une fois par ouverture, sans impact.
- Complexité : 0 constat.
