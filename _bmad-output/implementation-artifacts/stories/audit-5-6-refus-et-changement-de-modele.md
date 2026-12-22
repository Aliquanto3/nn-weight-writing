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
  sont écartés les champs de sortie à `None` et les blocs de texte vides ou blancs.
- Pilote API : `refusal` et `content_filter` finissent en `error` (« refus du modèle (...) »), sans
  exécuter d'outil, coût compté, avant le plafond de séance. `model_context_window_exceeded` est
  une réponse tronquée.
- Pilote Claude Code : `switchModelsOnFlag: false` dans `--settings` ; un message servi par un autre
  modèle que le demandé, ou un refus annoncé sans gel ensuite, finit en `error`. Un gel obtenu du
  modèle demandé reste `frozen` ; le refus ou le changement de modèle survenu à côté est noté dans
  `end.detail`.
- Un `freeze` suivi d'une fin `error` ne compte pas comme gel : évaluation, rapport, source de
  `decompile` et rejeu de la case le traitent comme une séance non gelée.
- Pilote API, modèle servi : `ChatResponse.model` (champ `model` de la réponse, `anthropic` et
  `openrouter`) passe par `same_model` (`session/served_model.py`, commun aux deux pilotes). Un
  autre modèle finit en `error`, les deux noms dans `end.detail`, coût compté, sans exécuter
  d'outil ; avant le refus et le plafond de séance. Sans champ `model`, aucune décision. Journal
  inchangé.
- Faux positifs écartés : seuls les Claude et les alias de famille sont contrôlés (MiMo et les
  autres ne le sont pas) ; préfixe de fournisseur, variante `:free` ou `:nitro`, date, formes
  pointée et à tirets, ordre des mots, `fast`, `thinking` et `latest` sont sans effet ; un alias
  sans numéro de version ne compare que la famille.

## Reports

- La forme réelle du flux de `claude -p` sur un refus n'a pas été observée (aucun appel) : à
  vérifier à la prochaine séance.
- Un `freeze` émis par le message d'un autre modèle peut être exécuté avant sa lecture par le
  pilote : la séance finit en `error`, les poids restent écrits dans le dossier de séance mais ne
  comptent pas.
- Pilote API : les noms réellement renvoyés par OpenRouter et Anthropic pour un Claude n'ont pas
  été observés (aucun appel) : à vérifier à la prochaine séance facturée.
- Le modèle servi n'est pas journalisé par le pilote API hors du détail de fin (journal inchangé).

## Revue

### Passe 1 (2026-12-22, SHA revu 996fed7, CI absente)

Branche locale non poussée, à jour de `origin/main` local (4a52e1c, sans `git fetch`).

- Important, high, revue, corrigé : un `freeze` exécuté pour un autre modèle laissait un événement
  `freeze` que tous les lecteurs du journal comptaient malgré la fin `error` (évaluation, tableau,
  source de `decompile`, rejeu de la case refusé). Règle unique `freeze_counts` dans
  `journal/reader.py`.
- Important, medium, second avis 1, corrigé : refus annoncé puis `freeze`. Le gel obtenu du modèle
  demandé est une fin normale (AD-6) : `frozen` gardé, refus noté dans `end.detail`, docstring et
  test alignés.
- Nit, low, second avis 2, corrigé : `same_model` ignore le préfixe `anthropic/` et tient les formes
  pointée et à tirets pour égales.
- Nit, low, second avis 3, corrigé pour le changement de modèle (`_kill_tree`, séance déjà close).
- Pre-existing, low, second avis 3 : la contamination garde `process.kill()` seul, plus rapide tant
  que la séance est ouverte ; un petit-enfant peut survivre.
- Nit, low, second avis 4, corrigé : changement de modèle après un gel qui compte noté dans
  `end.detail`, fin inchangée.
- Nit, low, revue, corrigé : blocs de texte blancs (`"\n\n"`) écartés comme les vides ; ordre et
  blocs `thinking` intacts (test). Refus de l'API sur ces blocs non rejoué.
- Pre-existing, low, revue : `test_ancestor_memory_files_follows_logical_and_resolved_paths` échoue
  aussi sur 4a52e1c, à cause de `~/.claude/CLAUDE.md` au-dessus du dossier temporaire de ce PC.
- Complexité : 0 constat.

### Passe 2 (2026-12-22, SHA revu 3219d33, CI non attendue)

Delta `996fed7..3219d33`. Aucun constat Important, aucun changement de code.

- Résultats publiés : inchangés. `docs/mesures/lot{1,2,4}.json` liste 179 séances ; les 84 qui ont
  un gel finissent toutes en `frozen`, les 89 fins `error` et les 6 `pass_budget` n'en ont aucun.
  Archive `runs-lot1` (48 Mo) non téléchargée.
- Anciens journaux, par construction : dans toutes les versions des pilotes jusqu'à 4a52e1c, un gel
  acquis donne `frozen`, avant contamination, délai ou erreur. Fin absente : le gel compte.
- Nit, low, revue, reporté : délai de séance atteint pendant un `freeze` du bon modèle qui dure plus
  de 10 s (attente de l'arrêt du serveur MCP) : `freeze` puis fin `error`, comme avant, mais le gel
  ne compte plus. Séance à rejouer, aucun cas publié.
- Nit, low, revue, reporté : gel acquis du bon modèle, puis `freeze` redemandé par un autre modèle :
  fin `error`, le gel acquis est perdu. Choix prudent, séance à rejouer.
- Complexité : 0 constat.
