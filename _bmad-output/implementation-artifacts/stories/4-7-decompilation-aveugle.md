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

## Revue

### Passe 1 (2026-12-20, SHA revu bbf574e, CI absente)

Branche rebasée sur `origin/main` (50d71c8, story 4-6) sans conflit ; CI de dépôt seulement sur PR (branche non publiée en PR) : état `absente`, suite complète locale à la place.

- **Important** high (second avis 1) — corrigé : en aveugle, « Labels possibles en sortie » listait le vocabulaire des types d'erreur (t01…) au lieu des classes du décodeur (`real`, `fake` pour legal_s). `task_message(bundle, blind=True, labels=…)` reçoit désormais `task.codec.class_ids` depuis `run_session` (`class_ids` ajouté au protocole `Codec`, déjà porté par `ToyTask` et `LegalTask`) ; `labels` obligatoires en aveugle, refusés sinon. Test sur la vraie tâche legal_s.
- **Important** medium (second avis 2) — corrigé : l'identifiant `legal.chars@1` révélait la tâche dans le message et dans le MANIFEST d'exploration. Identifiant neutre (`chars@1`, `neutral_encoder_id`) dans le message et dans le MANIFEST vu par le code de passe (`sandbox_payload(..., blind=True)`) ; MANIFEST non aveugle inchangé ; `ToolService` refuse `blind` hors decompile. Tests (service et bout en bout, journal de passe).
- **Nit** low (second avis 3) — corrigé : en aveugle, le texte commun dit « la description du réseau » au lieu de « la description de tâche » ; texte non aveugle octet pour octet identique (empreinte de `_COMMON` ajoutée aux tests).
- **Nit** low (second avis 4) — corrigé : test bout en bout sur la capture du faux `claude` (message, prompt système, descriptions d'outils) : ni description de tâche, ni descriptions ou identifiants du vocabulaire, ni famille d'encodeur ; classes présentes ; le journal `open` garde la vraie tâche.
- **Nit** low (revue) — reporté à l'orchestrateur : en aveugle, l'ajout `_PREDICTION` demande toujours « l'exactitude » sur le jeu réservé alors que la consigne dit que le programme est jugé sur l'accord avec le réseau, pas sur la justesse. Choix de protocole pour le lot 8 : soit garder l'exactitude (prédiction peu informée, l'agent ignore la sémantique des labels), soit préciser dans la variante aveugle ce que mesure `predicted_accuracy`. Non changé ici (la mesure comparée par `nnww table` est hors story).
- Autres voies de fuite vérifiées sans constat : descriptions d'outils (neutres), messages de refus du parcours decompile, erreurs du bac à sable (`encode` : message neutre ; erreurs du codec avalées par `encoding_table`), paquet `bundle/task.json` (non lisible : Claude Code sans outil intégré, cwd temporaire vide), chemins de séance (jamais transmis au modèle). Risque résiduel accepté par la spec : les exemples bruts laissent deviner le domaine.
- `decompile-check` sur une séance aveugle : vérifié par test (champ `blind` du journal sans effet sur la mesure ; tâche lue dans le journal, non masquée).

### Passe 2 (2026-12-20, SHA revu 5db9077, CI absente)

Relecture limitée au correctif de la passe 1 (`bbf574e..5db9077`) ; branche à jour de `origin/main`. CI de dépôt seulement sur PR : état `absente`, tests ciblés locaux à la place.

- Correctifs de la passe 1 confirmés : labels = `codec.class_ids` (`real`, `fake` pour legal_s, ordre du décodeur) ; `labels` obligatoires en aveugle, refusés sinon ; encodeur neutre dans le message et le MANIFEST de passe seulement en aveugle ; `_COMMON` non aveugle inchangé (empreinte) ; pas d'autre voie du nom ou de la description de tâche vers l'agent (cwd temporaire, résultats d'outils sans chemin ni nom de tâche) ; `decompile-check` mesure une séance aveugle.
- **Important** medium (revue, point reporté en passe 1, décision de l'orchestrateur) — corrigé : en aveugle, la consigne de prédiction (`_PREDICTION_BLIND`) et la description de `freeze` (`catalogue(..., blind=True)`, passé par le pilote API et le serveur MCP via `service.blind`) demandent « l'accord prévu (en %, de 0 à 100) entre ton programme et le réseau sur des exemples inédits », dans le même champ `predicted_accuracy`. `decompile-check` écrit `predicted_accuracy` (événement `prediction` du journal, `null` sinon) et `prediction_target` : `agreement_network` pour une séance aveugle, `accuracy` sinon. Consigne et catalogue non aveugles octet pour octet identiques (empreinte de `_PREDICTION`, égalité au catalogue de B). Tests.
- **Nit** low (revue) — reporté : `nnww table` (`_case_prediction`) compare toujours la prédiction de l'agent à l'exactitude de `eval.json` ; pour une case aveugle du lot 8, il faudra lire `prediction_target` et l'accord de `decompile.json`. Hors story (rapport).
