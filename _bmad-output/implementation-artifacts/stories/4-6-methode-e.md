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
