---
story: "4-7"
title: Décompilation à l'aveugle
status: review
branch: feat/4-7-decompilation-aveugle
---

# Story 4-7 : décompilation à l'aveugle (variante de la piste 3)

## Objet

Au lot 6, l'agent de décompilation recevait la description de la tâche juridique et le vocabulaire commenté des types d'erreur. Il a réécrit la tâche sans lire les poids (0 passe) : programmes meilleurs que les réseaux, accord réseau 83 à 97 %. La variante à l'aveugle (lot 8, validée par Anaël) retire ces informations et vise l'accord avec le réseau, erreurs comprises : lire les poids devient le seul moyen de réussir.

## Critères

- Case de lot : champ optionnel `blind` (booléen, défaut `false`), admis seulement pour `method = "decompile"` (sinon `ValueError` explicite), exposé sur `LotCase.blind`.
- `task_message(bundle, blind=True)` : ni description, ni nom de tâche, ni descriptions du vocabulaire ; titre « # Réseau à traduire » ; encodeur conservé ; vocabulaire réduit à la liste des labels possibles en sortie (identifiants) ; exemples non annotés conservés (nécessaires à `encode`).
- `system_prompt(..., blind=True)` : texte de méthode propre (accord avec les sorties du réseau sur des exemples inédits, erreurs comprises, pas la justesse ; lire les poids par les passes est le seul moyen de connaître le réseau ; ne pas deviner la tâche). Réservé à `decompile`.
- Sans `blind`, prompt système et message de tâche sont octet pour octet ceux d'avant (test d'empreinte), ainsi que les prompts des autres méthodes.
- Le journal `open` porte `"blind": true` seulement pour une séance aveugle ; aucune clé ajoutée sinon (schéma v2). Le dossier de séance garde le nom de la méthode `decompile`.
- `run_session` lit `blind` sur la case du lot et le passe au prompt.

## Réserve

Les exemples bruts non annotés laissent deviner le domaine (textes juridiques). Risque résiduel accepté : la consigne interdit de deviner la tâche, mais rien ne l'empêche techniquement.

## Hors périmètre

`config/lots/lot-8.toml` : écrit par l'orchestrateur.
