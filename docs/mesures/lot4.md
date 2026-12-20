# Mesures du lot 4

Généré par `nnww table --lot 4` ; ne pas éditer.

Entrées lues : 80 journaux, 0 `run.json`, 15 `eval*.json` ; empreinte des entrées `2349430c8d539a036235194f11faa6fa28bd8d921dc305a4507d53f29f26ef1e`.

Exactitude principale : une tentative non gelée ou en erreur compte 0 ; « Gelées seules » porte sur les tentatives gelées évaluées (k/n). Pourcentages à 1 décimale.

## 1. Cases

| Tâche | Méthode | Taille cible | Modèle | Config | Gelées (k/n) | Exactitude réservée, avant décisions (tentatives comptées ; moy. ± é.-t. [étendue]) | Exactitude réservée après décisions | Gelées seules (moy.) | Par tentative | Vraies | Fausses connues | Tenues à l'écart (HD) | Lisibilité | Paramètres (nominal, médiane) | Taille effective (script, zlib ; médianes) | Passes (moy.) | Facturé ($, somme ; médiane) | Équivalent API ($, somme ; médiane) | Durée (min, médiane) | Drapeaux (séances) | Rejouées (n ; facturé) | Prévu (protocole) | Prévu (agent, moy.) | Écart mesuré − prévu (agent, gelées) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| legal_s | A-literal | 10000 | claude-sonnet-5-5 | 083b5d72 | 2/3 | 34,0 ± 29,5 [0,0 ; 52,1] | 34,0 ± 29,5 [0,0 ; 52,1] | 51,0 | t1 - ; t2 50,0 ; t3 52,1 | 100,0 | 2,1 | — | — | 6122 | 0 ; 61 | 0,0 | 0,0000 ; 0,0000 | 2,5227 ; 0,4405 | 2,7 | 0 | 8 ; 0,0000 | 55,0 | 51,7 | -1,5 |
| legal_s | A-literal | 10000 | claude-sonnet-5-5 | 46cb60da | 1/3 | 19,0 ± 32,9 [0,0 ; 56,9] | 19,0 ± 32,9 [0,0 ; 56,9] | 56,9 | t1 56,9 ; t2 - ; t3 - | 100,0 | 13,8 | — | 100,0 | 9191 | 0 ; 112 | 0,3 | 0,0000 ; 0,0000 | 5,6207 ; 0,7250 | 4,2 | 0 | 4 ; 0,0000 | 58,0 | 54,7 | +0,9 |
| legal_s | A-program | 100000 | claude-sonnet-5-5 | 3862bd2a | 3/3 | 96,0 ± 0,0 [96,0 ; 96,0] | 96,0 ± 0,0 [96,0 ; 96,0] | 96,0 | t1 96,0 ; t2 96,0 ; t3 96,0 | 100,0 | 92,0 | — | 39,0 | 264499 | 3713 ; 3191 | 1,3 | 0,0000 ; 0,0000 | 1,1940 ; 0,3860 | 3,2 | 0 | 12 ; 0,0000 | 90,0 | 75,7 | +20,3 |
| legal_s | A-program | 100000 | claude-sonnet-5-5 | 7fb793eb | 3/3 | 82,0 ± 15,3 [64,5 ; 93,2] | 82,0 ± 15,3 [64,5 ; 93,2] | 82,0 | t1 93,2 ; t2 64,5 ; t3 88,3 | 74,6 | 89,3 | — | 33,9 | 223601 | 3717 ; 2081 | 0,0 | 0,0000 ; 0,0000 | 0,8263 ; 0,2829 | 2,5 | 0 | 14 ; 0,0000 | 85,0 | 68,7 | +13,3 |
| legal_s | A-program | 100000 | claude-sonnet-5-5 | a4beef39 | 3/3 | 92,4 ± 3,1 [89,0 ; 95,0] | 92,4 ± 3,1 [89,0 ; 95,0] | 92,4 | t1 93,2 ; t2 95,0 ; t3 89,0 | 96,2 | 88,6 | — | 37,9 | 220538 | 3216 ; 1723 | 1,0 | 0,0000 ; 0,0000 | 0,8812 ; 0,3088 | 2,5 | 0 | 12 ; 0,0000 | 90,0 | 80,0 | +12,4 |
| legal_s | B | — | claude-sonnet-5-5 | e4ebda15 | 2/3 | 66,0 ± 57,1 [0,0 ; 99,5] | 66,0 ± 57,1 [0,0 ; 99,5] | 98,9 | t1 98,4 ; t2 99,5 ; t3 - | 98,4 | 99,5 | — | — | 0 | 2903 ; 0 | 0,0 | 0,0000 ; 0,0000 | 0,1798 ; 0,0614 | 0,4 | 2 | 12 ; 0,0000 | 98,0 | 85,0 | +13,9 |

## 1 bis. Prédictions

Fichier de lot « Budget de passes 0 / 2 / 20 sur S », sha256 `ad9c8f0e69e197f9d0f726bf5e2a706c71d8aba556501a044faf679eeb252da1`. Prévisions et mesures en points de pourcentage ; écart = mesuré − prévu. Protocole : contre l'exactitude principale (non gelées comptées 0). Agent : écart de chaque séance gelée et évaluée à sa propre prédiction, moyenné.

| Case | Case(s) du fichier de lot | Prévu (protocole) | Prévu (agent, moy. ; n) | Mesuré (après décisions) | Écart mesuré − prévu (protocole) | Écart mesuré − prévu (agent, gelées ; n) |
|---|---|---|---|---|---|---|
| legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | S-Alit-1e4-p0 | 55,0 | 51,7 ; 3 | 34,0 | -21,0 | -1,5 ; 2 |
| legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | S-Alit-1e4-p2 | 58,0 | 54,7 ; 3 | 19,0 | -39,0 | +0,9 ; 1 |
| legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | S-Aprog-1e5-p20 | 90,0 | 75,7 ; 3 | 96,0 | +6,0 | +20,3 ; 3 |
| legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | S-Aprog-1e5-p0 | 85,0 | 68,7 ; 3 | 82,0 | -3,0 | +13,3 ; 3 |
| legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | S-Aprog-1e5-p2 | 90,0 | 80,0 ; 3 | 92,4 | +2,4 | +12,4 ; 3 |
| legal_s/B/None/claude-sonnet-5-5/e4ebda15 | S-B-p0 | 98,0 | 85,0 ; 3 | 66,0 | -32,0 | +13,9 ; 2 |

Erreur absolue moyenne : protocole 17,2 (6 case(s)) ; agent 10,4 (6 case(s)).

Seuils du fichier de lot :

- effet_min_points = 5.0
- reference_lot1_A_literal = 60.2
- reference_lot1_B = 99.1
- regle = 'moyenne(0) <= moyenne(20) - 5 et max(0) < min(20)'

## 2. Témoins C et F

| Tâche | Témoin | Encodeur | Chemin | N | Graines | Exactitude (moy. ± é.-t.) | Par graine (correct/n) | Vraies | Fausses connues | Tenues à l'écart | Statut |
|---|---|---|---|---|---|---|---|---|---|---|---|

## 3. C « même réseau »

| Séance d'origine | N | Exactitude de la séance | Réentraîné (moy. ± é.-t.) | Par graine (correct/n) | Écart |
|---|---|---|---|---|---|

## 4. Évaluations croisées

| Dossier | Tâche écrite | Cible | Exactitude | Vraies | Fausses | HD |
|---|---|---|---|---|---|---|

## 5. Drapeaux d'audit par séance

| Séance | script_run (signalés / total) | Kinds (count) | Exemples | Jugement |
|---|---|---|---|---|
| legal_s-B-sonnet-5.5-t1-20261220T172933Z | 1 / 1 | fragment_overlap (14) | legal-s00039 | à juger |
| legal_s-B-sonnet-5.5-t3-20261220T180707Z | 1 / 1 | fragment_overlap (7) | legal-s00009, legal-s00012, legal-s00013 | à juger |

## 6. Séances

| Séance | Case | Tentative | Graine | Statut | Fin | Détail | Passes | Tours | Refus | Jetons (entrée, sortie, cache lu, cache écrit) | Facturé | Équivalent API | Durée (min) | tree_sha256 | Exactitude |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T173255Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T173336Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T174441Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T174453Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T175935Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 1 | 0 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T183343Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 1 | 0 | comptée | pass_budget | l'agent a rendu la main sans geler | 0 | 42 | freeze_attempts_exhausted, invalid_blocks, invalid_manifest, invalid_weights, weights_incomplete | 48, 152208, 370597, 31949 | 0,0000 | 1,6870 | 11,2 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t1-20261220T185010Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 1 | 0 | comptée | frozen | — | 1 | 82 | invalid_manifest, invalid_weights, weights_incomplete | 42, 45067, 553448, 54726 | 0,0000 | 0,7250 | 4,2 | 4de29f3aa989 | 2276/4000 (56,9) |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T173314Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T173344Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T174445Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T175947Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 2 | 1 | rejouée | error | claude terminé sans résultat (code 3221225794) :  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T184500Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 2 | 1 | comptée | frozen | — | 0 | 40 | invalid_manifest, invalid_weights, weights_incomplete | 34, 25776, 283747, 27239 | 0,0000 | 0,3952 | 2,2 | ba4448e5e93e | 2000/4000 (50,0) |
| legal_s-A-literal-1e4-sonnet-5.5-t2-20261220T185425Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 2 | 1 | comptée | pass_budget | l'agent a rendu la main sans geler | 0 | 35 | freeze_attempts_exhausted, invalid_blocks, invalid_manifest, invalid_weights, weights_incomplete | 48, 423498, 548559, 42269 | 0,0000 | 4,4590 | 30,2 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t3-20261220T173328Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t3-20261220T173350Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t3-20261220T174449Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-literal-1e4-sonnet-5.5-t3-20261220T184719Z | legal_s/A-literal/10000/claude-sonnet-5-5/083b5d72 | 3 | 2 | comptée | frozen | — | 0 | 48 | invalid_manifest, invalid_weights, weights_incomplete | 38, 28389, 366668, 29969 | 0,0000 | 0,4405 | 2,7 | ec7615c0df2e | 2083/4000 (52,1) |
| legal_s-A-literal-1e4-sonnet-5.5-t3-20261220T192443Z | legal_s/A-literal/10000/claude-sonnet-5-5/46cb60da | 3 | 2 | comptée | pass_budget | l'agent a rendu la main sans geler | 0 | 44 | invalid_blocks, invalid_manifest, invalid_weights, network_has_weights, weights_incomplete | 42, 27781, 421829, 29164 | 0,0000 | 0,4367 | 2,6 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T171938Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T171951Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 1 | 0 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T172029Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 1 | 0 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T172535Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | rejouée | error | success : authentication_failed : Failed to authenticate: th | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T173032Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T173117Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T173207Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T174358Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T174416Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T174429Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 1 | 0 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T175806Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T175832Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 1 | 0 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T175857Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 1 | 0 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T180737Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 1 | 0 | comptée | frozen | — | 0 | 11 | invalid_manifest, no_network_declared | 10, 24595, 87706, 30379 | 0,0000 | 0,3763 | 3,1 | a1c68ae627c3 | 3726/4000 (93,2) |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T181456Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 1 | 0 | comptée | frozen | — | 1 | 14 | forbidden_statement, invalid_blocks, invalid_manifest | 14, 20049, 116841, 25970 | 0,0000 | 0,3161 | 2,5 | 8add9986ea55 | 3727/4000 (93,2) |
| legal_s-A-program-1e5-sonnet-5.5-t1-20261220T182245Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 1 | 0 | comptée | frozen | — | 2 | 15 | invalid_manifest | 14, 24776, 138527, 31085 | 0,0000 | 0,3860 | 3,2 | 6a5e237d5ab3 | 3840/4000 (96,0) |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T171943Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T171956Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 2 | 1 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T172040Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 2 | 1 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T172554Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | rejouée | error | success : authentication_failed : Failed to authenticate: th | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T173044Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T173132Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T173225Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T174404Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T174421Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T174433Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T175815Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T175840Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 2 | 1 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T175906Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 2 | 1 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T181047Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 2 | 1 | comptée | frozen | — | 0 | 10 | invalid_manifest, no_network_declared | 10, 19686, 79919, 19500 | 0,0000 | 0,2829 | 2,5 | 2f1aefcaf182 | 2580/4000 (64,5) |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T181731Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 2 | 1 | comptée | frozen | — | 1 | 12 | invalid_manifest | 12, 20908, 106771, 22254 | 0,0000 | 0,3088 | 2,8 | 76e993df44c6 | 3802/4000 (95,0) |
| legal_s-A-program-1e5-sonnet-5.5-t2-20261220T182609Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 2 | 1 | comptée | frozen | — | 1 | 10 | invalid_manifest | 10, 22646, 89515, 23894 | 0,0000 | 0,3310 | 3,2 | bd22df21dc61 | 3838/4000 (96,0) |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T171947Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 3 | 2 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T172013Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 3 | 2 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T172051Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 3 | 2 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T173100Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T173149Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T173244Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T174410Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T174425Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T174437Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T175824Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 3 | 2 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T175850Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 3 | 2 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T175919Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 3 | 2 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T181319Z | legal_s/A-program/100000/claude-sonnet-5-5/7fb793eb | 3 | 2 | comptée | frozen | — | 0 | 10 | invalid_blocks, invalid_manifest | 12, 11561, 72018, 11087 | 0,0000 | 0,1672 | 1,6 | adeabbd54d42 | 3532/4000 (88,3) |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T182022Z | legal_s/A-program/100000/claude-sonnet-5-5/a4beef39 | 3 | 2 | comptée | frozen | — | 1 | 14 | invalid_blocks, invalid_manifest | 14, 17064, 115515, 18534 | 0,0000 | 0,2564 | 2,2 | 1d2d52fa9a4a | 3559/4000 (89,0) |
| legal_s-A-program-1e5-sonnet-5.5-t3-20261220T182935Z | legal_s/A-program/100000/claude-sonnet-5-5/3862bd2a | 3 | 2 | comptée | frozen | — | 1 | 17 | invalid_blocks, invalid_manifest, no_network_declared | 18, 31904, 250910, 33209 | 0,0000 | 0,4770 | 4,1 | 29f307725410 | 3840/4000 (96,0) |
| legal_s-B-sonnet-5.5-t1-20261220T171920Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 1 | 0 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t1-20261220T172419Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 1 | 0 | rejouée | error | success : authentication_failed : Failed to authenticate: th | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-B-sonnet-5.5-t1-20261220T172933Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 1 | 0 | comptée | frozen | — | 0 | 5 | — | 4, 3329, 6061, 8815 | 0,0000 | 0,0692 | 0,5 | 0506baecc74f | 3935/4000 (98,4) |
| legal_s-B-sonnet-5.5-t2-20261220T171925Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t2-20261220T172452Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | rejouée | error | success : authentication_failed : Failed to authenticate: th | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-B-sonnet-5.5-t2-20261220T173009Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t2-20261220T174342Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | rejouée | error | contamination : plugins tiers : ['wavestone-supports', 'cv-a | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t2-20261220T175753Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t2-20261220T180639Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 2 | 1 | comptée | frozen | — | 0 | 5 | — | 4, 3246, 7646, 7031 | 0,0000 | 0,0614 | 0,4 | 136225ddf422 | 3980/4000 (99,5) |
| legal_s-B-sonnet-5.5-t3-20261220T171932Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | rejouée | error | contamination : fichiers de mémoire au-dessus du répertoire  | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t3-20261220T172517Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | rejouée | error | success : authentication_failed : Failed to authenticate: th | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,1 | — | - |
| legal_s-B-sonnet-5.5-t3-20261220T173024Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : skills présent : ['.t | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t3-20261220T174352Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | rejouée | error | configuration Claude Code non dédiée : plugins présent : ['. | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t3-20261220T175759Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | rejouée | error | contamination : agents hors intégrés : ['web-fetch'] | 0 | 0 | — | 0, 0, 0, 0 | 0,0000 | 0,0000 | 0,0 | — | - |
| legal_s-B-sonnet-5.5-t3-20261220T180707Z | legal_s/B/None/claude-sonnet-5-5/e4ebda15 | 3 | 2 | comptée | frozen | — | 0 | 5 | — | 4, 3491, 11654, 3294 | 0,0000 | 0,0493 | 0,4 | b24baaaf0a49 | - |

## 7. Coûts du lot et registre

| Modèle | Pilote | Facturé ($) | Équivalent API ($) |
|---|---|---|---|
| claude-sonnet-5-5 | claude_code | 0,0000 | 11,2248 |
| **Total** | — | 0,0000 | 11,2248 |
| Registre (closed) | — | 0,0000 | 11,2248 |
| Écart (journaux − registre) | — | 0,0000 | 0,0000 |

Facturé du lot : 0,0000 $ sur un plafond de 15,0000 $ (0,0 %) ; l'équivalent API n'est pas plafonné.

Séances absentes du registre : 0.

Lignes du registre sans journal : 0.

## 8. Configurations

| Config | driver | provider | effort | max_tokens | pass_budget | sampling | protocol_sha256 | system_prompt_sha256 |
|---|---|---|---|---|---|---|---|---|
| 083b5d72 | claude_code | subscription | medium | — | 0 | {} | 0d753121ff3b | 3fc6d9dc5b13 |
| 3862bd2a | claude_code | subscription | medium | — | 20 | {} | 0d753121ff3b | 4276b999b513 |
| 46cb60da | claude_code | subscription | medium | — | 2 | {} | 0d753121ff3b | 08002c65fcf5 |
| 7fb793eb | claude_code | subscription | medium | — | 0 | {} | 0d753121ff3b | 5e575f92d4c4 |
| a4beef39 | claude_code | subscription | medium | — | 2 | {} | 0d753121ff3b | 4cbc6465a0d0 |
| e4ebda15 | claude_code | subscription | medium | — | 0 | {} | 0d753121ff3b | 571f07be870f |

## 9. Décisions appliquées

Aucune décision.

### Retirées des agrégats

Aucun.

### Non évalués

Aucun.

### Avertissements

Aucun.
