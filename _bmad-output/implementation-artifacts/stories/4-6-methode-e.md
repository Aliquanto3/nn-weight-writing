---
story: "4-6"
title: Méthode E sur S (affinage des réseaux écrits)
status: review
branch: feat/4-6-methode-e
---

# Story 4-6 : méthode E sur la tâche juridique S (piste 5)

## Objet

Mesurer si des poids écrits par un LLM font un meilleur départ pour l'entraînement que des poids aléatoires, en moyenne **et en fiabilité** (part des graines qui échouent). Source : travail NTT sur les KAN (`docs/veille-concurrence-2026-12-20.md`) ; répond à la convergence annoncée par Lauritzen. Méthode E de `methodes-et-lots.md` (prévue au lot 2, faite ici sur S, lot 7).

## Décisions (validées par Anaël le 2026-12-20, à ne pas rediscuter)

- Réseaux de départ : les réseaux A **comptés** du lot 1 sur `legal_s`, A-programme 10⁵ (Sonnet t1–t3, Fable t1) et A-littéral 10⁴ (Sonnet t1–t3, Fable t1) : 8 réseaux. Liste et dossiers : tableau des séances A de `docs/experiences/1-10-s-sonnet.md` (même lecture que `scripts/reentrainement.py`, `parse_table`), artefacts dans `.claude/worktrees/1-10s/runs/1/` ; `retrain` vérifie les empreintes (ne jamais lire un dossier rejoué non compté).
- Deux départs par réseau, même architecture (manifeste du réseau gelé) : **E** = poids écrits ; **aléatoire** = initialisation par défaut de `retrain` (témoin « même réseau » du lot 1).
- N = 64, 256, 1 024, 8 192 ; graines 0 à 4 (5). Pour E, la graine ne change que le tirage et l'ordre des exemples ; pour l'aléatoire, aussi l'initialisation.
- Tirage (arbitrage de revue) : N exemples tirés sans remise selon (graine, N) seulement, donc **identiques pour E et l'aléatoire à graine égale** (appariement) ; ordre des lots fonction de la graine. `retrain(sample="seeded")`, défaut `first` (N premiers) inchangé pour le lot 1 ; `run.json` porte `dataset.sample` (mode, graine, N, empreinte SHA-256 des indices).
- Hyperparamètres : ceux de `config/train.toml` pour `legal_s` (adam, lr 0,01, 100 époques, lot 64), **sans réglage** ; section `[e]` éventuelle seulement pour la liste des N et des graines. Réserve à écrire dans le compte rendu : lr non réglé pour l'affinage.
- Échec = exactitude réservée finale < 90 % sur `heldout/legal_s` ; fiabilité = part des graines en échec, avec intervalle de Wilson à 95 %.

## Contraintes

- Aucun résultat gelé du lot 1 modifié : les dossiers de `runs/1/` sont lus, jamais écrits ; sorties sous `runs/7/` et `runs/7/methode-e.jsonl`.
- PyTorch seulement dans `baselines/` (AD-1, AD-13) ; `evaluation/` n'importe pas torch.
- Fichier `config/lots/lot-7.toml` (contrat de 4-1, lot 7 de la méthode E) : prédiction de l'expérimentateur par case E, commité **avant** la première exécution dans un commit à part (`Exp: protocole du lot 7, méthode E`). Les cases E n'ont ni modèle ni séance : utiliser le champ `[thresholds]` et une table `[[e_case]]` (`id`, `start` = `written` | `random`, `method_source`, `n`, `predicted_accuracy`) si 4-1 ne prévoit pas mieux ; documenter.
- Exactitude réservée mesurée par la commande d'évaluation existante (même code que C), pas recalculée ailleurs.

## Livrables

- `baselines/train.py` : `retrain(..., init="random" | "written")` (ou fonction `finetune` voisine) ; manifeste et `run.json` portent `init` et l'empreinte des poids de départ.
- `scripts/methode_e.py` : `run` (boucle réseaux × N × graines × départ, reprise sans refaire ce qui existe) et `table` (moyenne ± é.-t., fiabilité, par réseau et par N, E contre aléatoire, écart apparié par réseau).
- `docs/experiences/4-6-methode-e.md` : protocole, tableau, réserves.
- Tests : `init="written"` part exactement des poids gelés (pas de 0 → sortie identique au réseau gelé) ; empreinte vérifiée ; `table` sur un petit jeu factice.

## Critères d'acceptation

- **Given** un réseau gelé et `init="written"` avec 0 époque **When** on évalue **Then** l'exactitude est celle du lot 1 (contrôle de non-dérive).
- **Given** la boucle complète **When** relancée **Then** aucun entraînement refait (reprise).
- **Given** les résultats **When** `table` **Then** pour chaque (réseau, N) : moyenne, é.-t., échecs/5, Wilson, pour E et aléatoire.

## Exécution (orchestrateur, après revue)

Locale, CPU, 0 $ : 8 réseaux × 4 N × 5 graines × 2 départs = 320 entraînements.

## Revue

### Passe 1 (2026-12-20, SHA revu b1dd2da, CI absente)

Branche rebasée sur origin/main (473490c), un commit, aucun perdu. Pas de CI de branche (branche non poussée avant la revue) : tests locaux.

- Important · medium · second avis · corrigé · `examples[:n]` donnait le même sous-ensemble pour toutes les graines, contre la décision validée : `sample="seeded"` (tirage par graine, apparié E / aléatoire, écrit dans `run.json`), défaut inchangé pour le lot 1 ; test `test_seeded_sample_depends_on_the_seed_and_is_paired`.
- Important · low · second avis · corrigé · reprise : réseau gelé sans ligne jsonl → `FileExistsError` ; désormais mesuré sans réentraînement (`seconds` vide), tirage vérifié ; test `test_run_measures_a_frozen_cell_without_a_line`.
- Nit · low · second avis · corrigé · `table` exigeait PyTorch : imports paresseux, `read_jsonl` local ; vérifié avec `torch` bloqué.
- Nit · low · second avis · corrigé · écart-type de population → écart-type d'échantillon (n − 1), doc à jour ; oracle du test recalculé à la main.
- Important · low · second avis · corrigé · critère « 0 époque = lot 1 » non vérifiable sur les vrais réseaux : sous-commande `check-start` (dossier temporaire, rien sous `runs/`) ; exécutée sur les 8 réseaux du lot 1 : 8/8 identiques (3797, 3430, 3722, 2318, 2651, 2254, 3935, 3517 sur 4 000) ; test `test_check_start_matches_the_lot_1_accuracy`.
- Vérifié sans constat : sélection des 8 réseaux sur le vrai tableau 1-10 (dossiers présents), départ écrit exact (poids identiques à 0 époque), réservé jamais lu pour l'entraînement (garde `heldout`, mesure après gel), Wilson (0/5 → [0, 0,4345] connu), `runs/1` lu seulement (empreintes vérifiées, aucune écriture).
- Nit · low · relecteur · reporté · `config/lots/lot-7.toml` (prédictions, commit `Exp:` à part) absent de la branche : à commiter par l'orchestrateur avant le premier `run`, comme prévu par la spec.

### Passe 2 (2026-12-20, SHA revu 9297ee2, CI verte après correctif 390a44b)

Base à jour (origin/main 1e7c556 ancêtre de HEAD). Relu : correctifs de 1500a57 seulement ; 9297ee2 (`lot-7.toml`) non modifié. CI de 9297ee2 rouge sur les trois OS, cause hors du code de la story : corrigée dans 390a44b, CI verte.

- Important · medium · CI · corrigé · `tests/test_config.py::test_lot_without_file_is_none` exigeait qu'aucun `config/lots/lot-*.toml` n'existe (hypothèse d'une story antérieure) : rouge dès l'ajout de `lot-7.toml`. Assertion remplacée par « `[lot].id` de chaque fichier réel = son nom ». À noter : `lot-7.toml` n'a pas de `[[case]]`, donc `load_lot(7)` lève `au moins une [[case]]` (session ou table `--lot 7` refusées, sans effet : le lot 7 n'a pas de séance).
- Nit · low · relecteur · corrigé · reprise : `_frozen_sample` ne vérifiait que le mode du tirage ; vérifie maintenant (mode, N, graine) contre la cellule, refus prouvé sur un `run.json` d'une autre graine ou sans tirage.
- Vérifié sans constat : (1) tirage `seeded` sans remise par `default_rng(graine)`, indépendant du départ (E et aléatoire appariés), ordre des lots par `torch.Generator` de la graine, empreinte des indices dans `run.json` ; défaut `first` : `examples[:n]`, `dataset` sans clé `sample`, `test_train.py` vert ; (2) reprise : `run.json` écrit en dernier et atomiquement (`freeze_run`), un dossier sans `run.json` est réentraîné, un réseau gelé sans ligne est mesuré seul (`seconds` nul, poids inchangés, test), une ligne JSONL tronquée lève à la lecture ; (3) `check-start` : `runs_root` et config dans un dossier temporaire, `measure` n'écrit rien ; (4) `table` tourne avec `torch` bloqué, écart-type `statistics.stdev` (n − 1), `n/a` pour une seule valeur.
