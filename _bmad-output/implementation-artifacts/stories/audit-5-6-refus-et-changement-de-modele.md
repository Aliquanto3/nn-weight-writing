---
title: Résistance du harnais aux refus et aux changements de modèle (Claude 5.5 et 5.6)
status: review
---

## Demande

Appliquer au harnais les points P0 et P1 de l'audit Claude 5.6 : les refus et les changements de
modèle ne doivent ni passer pour un résultat de l'agent ni passer inaperçus.

## Fait

- Pilote API `anthropic` : les blocs `content` bruts de la réponse (`thinking` signés compris)
  repartent dans leur ordre au tour suivant, sans point de cache ; le journal ne change pas. Seuls
  sont écartés les champs de sortie à `None` et les blocs de texte vides.
- Pilote API : `refusal` et `content_filter` finissent en `error` (« refus du modèle (...) »), sans
  exécuter d'outil, coût compté, avant le plafond de séance. `model_context_window_exceeded` est
  une réponse tronquée.
- Pilote Claude Code : `switchModelsOnFlag: false` dans `--settings` ; un message servi par un autre
  modèle que le demandé, ou un refus annoncé, finit en `error`.

## Reports

- La forme réelle du flux de `claude -p` sur un refus n'a pas été observée (aucun appel) : à
  vérifier à la prochaine séance.
- Un `freeze` émis par le message d'un autre modèle peut être exécuté avant sa lecture par le
  pilote : la séance finit en `error`, les poids restent écrits dans le dossier de séance.
