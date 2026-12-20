# Mesures du lot 2

Généré par `nnww table --lot 2` ; ne pas éditer.

Entrées lues : 12 journaux, 20 `run.json`, 31 `eval*.json` ; empreinte des entrées `bce5283ef9128b3637823f94eb21ac3007f76279792acbb98972d6c24c4e25d5`.

Exactitude principale : une tentative non gelée ou en erreur compte 0 ; « Gelées seules » porte sur les tentatives gelées évaluées (k/n). Pourcentages à 1 décimale.

## 1. Cases

| Tâche | Méthode | Taille cible | Modèle | Config | Gelées (k/n) | Exactitude réservée, avant décisions (tentatives comptées ; moy. ± é.-t. [étendue]) | Exactitude réservée après décisions | Gelées seules (moy.) | Par tentative | Vraies | Fausses connues | Tenues à l'écart (HD) | Lisibilité | Paramètres (nominal, médiane) | Taille effective (script, zlib ; médianes) | Passes (moy.) | Facturé ($, somme ; médiane) | Équivalent API ($, somme ; médiane) | Durée (min, médiane) | Drapeaux (séances) | Rejouées (n ; facturé) | Prévu (protocole) | Prévu (agent, moy.) | Écart mesuré − prévu (agent, gelées) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mnist | A-literal | 10000 | claude-sonnet-5-5 | cf55aadc | 2/3 | 11,0 ± 10,8 [0,0 ; 21,5] | 11,0 ± 10,8 [0,0 ; 21,5] | 16,4 | t1 - ; t2 11,3 ; t3 21,5 | — | — | — | 50,0 | 3190 | 0 ; 150 | 0,3 | 0,0000 ; 0,0000 | 0,6189 ; 0,1901 | 1,2 | 0 | 0 ; 0,0000 | 30,0 | 23,3 | -13,6 |
| mnist | A-program | 10000 | claude-sonnet-5-5 | 8794bb01 | 3/3 | 41,1 ± 0,9 [40,4 ; 42,0] | 41,1 ± 0,9 [40,4 ; 42,0] | 41,1 | t1 40,4 ; t2 42,0 ; t3 40,9 | — | — | — | 85,6 | 9550 | 1481 ; 31067 | 0,0 | 0,0000 ; 0,0000 | 0,2064 ; 0,0575 | 0,5 | 0 | 0 ; 0,0000 | 45,0 | 30,0 | +11,1 |
| mnist | A-program | 10000 | claude-sonnet-5-5 | 8ab16b99 | 3/3 | 36,6 ± 9,9 [26,7 ; 46,4] | 36,6 ± 9,9 [26,7 ; 46,4] | 36,6 | t1 36,7 ; t2 26,7 ; t3 46,4 | — | — | — | 66,7 | 15910 | 1685 ; 27267 | 3,7 | 0,0000 ; 0,0000 | 0,7255 ; 0,1554 | 0,8 | 0 | 0 ; 0,0000 | 55,0 | 44,0 | -7,4 |
| mnist | B | — | claude-sonnet-5-5 | cad94903 | 3/3 | 54,7 ± 3,3 [51,1 ; 57,6] | 54,7 ± 3,3 [51,1 ; 57,6] | 54,7 | t1 55,3 ; t2 57,6 ; t3 51,1 | — | — | — | — | 0 | 2158 ; 0 | 0,0 | 0,0000 ; 0,0000 | 0,1096 ; 0,0317 | 0,3 | 0 | 0 ; 0,0000 | 60,0 | 48,3 | +6,4 |

## 1 bis. Prédictions

Fichier de lot « MNIST : réseau écrit contre image moyenne et entraînement (conditions de Goworek) », sha256 `e417fcf9a2c9fafbfd3e177f61f7fb6bdc23349c22eb80e990daa80df75b6b48`. Prévisions et mesures en points de pourcentage ; écart = mesuré − prévu. Protocole : contre l'exactitude principale (non gelées comptées 0). Agent : écart de chaque séance gelée et évaluée à sa propre prédiction, moyenné.

| Case | Case(s) du fichier de lot | Prévu (protocole) | Prévu (agent, moy. ; n) | Mesuré (après décisions) | Écart mesuré − prévu (protocole) | Écart mesuré − prévu (agent, gelées ; n) |
|---|---|---|---|---|---|---|
| mnist/A-literal/10000/claude-sonnet-5-5/cf55aadc | M-Alit-1e4 | 30,0 | 23,3 ; 3 | 11,0 | -19,0 | -13,6 ; 2 |
| mnist/A-program/10000/claude-sonnet-5-5/8794bb01 | M-Aprog-1e4-noex-p0 | 45,0 | 30,0 ; 3 | 41,1 | -3,9 | +11,1 ; 3 |
| mnist/A-program/10000/claude-sonnet-5-5/8ab16b99 | M-Aprog-1e4 | 55,0 | 44,0 ; 3 | 36,6 | -18,4 | -7,4 ; 3 |
| mnist/B/None/claude-sonnet-5-5/cad94903 | M-B | 60,0 | 48,3 ; 3 | 54,7 | -5,3 | +6,4 ; 3 |

Erreur absolue moyenne : protocole 11,7 (4 case(s)) ; agent 9,6 (4 case(s)).

Seuils du fichier de lot :

- architecture = '784 -> 32 -> 32 -> 10 visée (taille 1e4, fenêtre [3 162 ; 31 623])'
- effet_min_points = 5.0
- hypothesis = "l'écriture cale sur le perceptif : moyenne(A-programme, session) < centroïde à N = 64 - 5 points"
- reference_goworek_centroid = 82.0
- reference_goworek_trained = 96.7
- reference_goworek_written = 49.6

## 2. Témoins C et F

| Tâche | Témoin | Encodeur | Chemin | N | Graines | Exactitude (moy. ± é.-t.) | Par graine (correct/n) | Vraies | Fausses connues | Tenues à l'écart | Statut |
|---|---|---|---|---|---|---|---|---|---|---|---|
| mnist | C | mnist.pixels@1 | — | 64 | 0, 1, 2 | 68,4 ± 0,8 | s0 6910/10000 ; s1 6847/10000 ; s2 6752/10000 | — | — | — | comptée |
| mnist | C | mnist.pixels@1 | — | 256 | 0, 1, 2 | 82,1 ± 0,1 | s0 8221/10000 ; s1 8193/10000 ; s2 8208/10000 | — | — | — | comptée |
| mnist | C | mnist.pixels@1 | — | 1024 | 0, 1, 2 | 88,4 ± 0,4 | s0 8805/10000 ; s1 8836/10000 ; s2 8885/10000 | — | — | — | comptée |
| mnist | C | mnist.pixels@1 | — | 8192 | 0, 1, 2 | 93,3 ± 0,6 | s0 9265/10000 ; s1 9378/10000 ; s2 9350/10000 | — | — | — | comptée |
| mnist | C | mnist.pixels@1 | — | 60000 | 0, 1, 2 | 96,2 ± 0,4 | s0 9594/10000 ; s1 9609/10000 ; s2 9670/10000 | — | — | — | comptée |
| mnist | centroid | mnist.pixels@1 | — | 64 | 0 | 70,3 | s0 7032/10000 | — | — | — | comptée |
| mnist | centroid | mnist.pixels@1 | — | 256 | 0 | 78,8 | s0 7880/10000 | — | — | — | comptée |
| mnist | centroid | mnist.pixels@1 | — | 1024 | 0 | 79,8 | s0 7982/10000 | — | — | — | comptée |
| mnist | centroid | mnist.pixels@1 | — | 8192 | 0 | 82,0 | s0 8200/10000 | — | — | — | comptée |
| mnist | centroid | mnist.pixels@1 | — | 60000 | 0 | 82,0 | s0 8203/10000 | — | — | — | comptée |

## 3. C « même réseau »

| Séance d'origine | N | Exactitude de la séance | Réentraîné (moy. ± é.-t.) | Par graine (correct/n) | Écart |
|---|---|---|---|---|---|

## 4. Évaluations croisées

| Dossier | Tâche écrite | Cible | Exactitude | Vraies | Fausses | HD |
|---|---|---|---|---|---|---|

## 5. Drapeaux d'audit par séance

| Séance | script_run (signalés / total) | Kinds (count) | Exemples | Jugement |
|---|---|---|---|---|

## 6. Séances

| Séance | Case | Tentative | Graine | Statut | Fin | Détail | Passes | Tours | Refus | Jetons (entrée, sortie, cache lu, cache écrit) | Facturé | Équivalent API | Durée (min) | tree_sha256 | Exactitude |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mnist-A-literal-1e4-sonnet-5.5-t1-20261220T193113Z | mnist/A-literal/10000/claude-sonnet-5-5/cf55aadc | 1 | 0 | comptée | pass_budget | l'agent a rendu la main sans geler | 0 | 15 | invalid_manifest, no_production, weights_incomplete | 16, 4928, 37644, 9426 | 0,0000 | 0,0908 | 0,6 | — | - |
| mnist-A-literal-1e4-sonnet-5.5-t2-20261220T193154Z | mnist/A-literal/10000/claude-sonnet-5-5/cf55aadc | 2 | 1 | comptée | frozen | — | 0 | 25 | invalid_manifest, weights_incomplete | 18, 12743, 71760, 13858 | 0,0000 | 0,1901 | 1,2 | 87df5e92da43 | 1135/10000 (11,3) |
| mnist-A-literal-1e4-sonnet-5.5-t3-20261220T193312Z | mnist/A-literal/10000/claude-sonnet-5-5/cf55aadc | 3 | 2 | comptée | frozen | — | 1 | 29 | invalid_manifest | 26, 19061, 178274, 32390 | 0,0000 | 0,3381 | 1,9 | e98397f9d3b2 | 2153/10000 (21,5) |
| mnist-A-program-1e4-sonnet-5.5-t1-20261220T192502Z | mnist/A-program/10000/claude-sonnet-5-5/8ab16b99 | 1 | 0 | comptée | frozen | — | 3 | 17 | forbidden_attribute, invalid_manifest | 18, 5974, 64926, 22293 | 0,0000 | 0,1554 | 0,8 | a1d6a1ba3612 | 3672/10000 (36,7) |
| mnist-A-program-1e4-sonnet-5.5-t1-20261220T192920Z | mnist/A-program/10000/claude-sonnet-5-5/8794bb01 | 1 | 0 | comptée | frozen | — | 0 | 12 | invalid_manifest | 14, 5784, 34747, 7598 | 0,0000 | 0,0917 | 0,7 | 354b6f5434d9 | 4035/10000 (40,4) |
| mnist-A-program-1e4-sonnet-5.5-t2-20261220T192552Z | mnist/A-program/10000/claude-sonnet-5-5/8ab16b99 | 2 | 1 | comptée | frozen | — | 2 | 14 | invalid_manifest | 16, 5604, 59037, 17723 | 0,0000 | 0,1329 | 0,7 | 02ab2d18fad4 | 2666/10000 (26,7) |
| mnist-A-program-1e4-sonnet-5.5-t2-20261220T193005Z | mnist/A-program/10000/claude-sonnet-5-5/8794bb01 | 2 | 1 | comptée | frozen | — | 0 | 14 | invalid_manifest, no_production | 16, 3800, 33651, 3943 | 0,0000 | 0,0572 | 0,5 | bc3c646cc05a | 4205/10000 (42,0) |
| mnist-A-program-1e4-sonnet-5.5-t3-20261220T192638Z | mnist/A-program/10000/claude-sonnet-5-5/8ab16b99 | 3 | 2 | comptée | frozen | — | 6 | 32 | forbidden_attribute, invalid_manifest | 30, 12468, 323480, 70029 | 0,0000 | 0,4372 | 1,5 | 3dbef8ef3cc3 | 4637/10000 (46,4) |
| mnist-A-program-1e4-sonnet-5.5-t3-20261220T193039Z | mnist/A-program/10000/claude-sonnet-5-5/8794bb01 | 3 | 2 | comptée | frozen | — | 0 | 11 | invalid_manifest | 14, 3844, 31188, 3967 | 0,0000 | 0,0575 | 0,5 | 91b80cc7b1fa | 4087/10000 (40,9) |
| mnist-B-sonnet-5.5-t1-20261220T192811Z | mnist/B/None/claude-sonnet-5-5/cad94903 | 1 | 0 | comptée | frozen | — | 0 | 5 | — | 4, 2378, 3783, 5785 | 0,0000 | 0,0473 | 0,4 | 2f9515ab9be2 | 5534/10000 (55,3) |
| mnist-B-sonnet-5.5-t2-20261220T192836Z | mnist/B/None/claude-sonnet-5-5/cad94903 | 2 | 1 | comptée | frozen | — | 0 | 5 | — | 4, 2211, 7187, 2223 | 0,0000 | 0,0317 | 0,3 | 1ed9fa6b7fef | 5764/10000 (57,6) |
| mnist-B-sonnet-5.5-t3-20261220T192858Z | mnist/B/None/claude-sonnet-5-5/cad94903 | 3 | 2 | comptée | frozen | — | 0 | 5 | — | 4, 2134, 7187, 2124 | 0,0000 | 0,0306 | 0,3 | 7d348eaa3920 | 5113/10000 (51,1) |

## 7. Coûts du lot et registre

| Modèle | Pilote | Facturé ($) | Équivalent API ($) |
|---|---|---|---|
| claude-sonnet-5-5 | claude_code | 0,0000 | 1,6604 |
| **Total** | — | 0,0000 | 1,6604 |
| Registre (closed) | — | 0,0000 | 1,6604 |
| Écart (journaux − registre) | — | 0,0000 | 0,0000 |

Facturé du lot : 0,0000 $ sur un plafond de 10,0000 $ (0,0 %) ; l'équivalent API n'est pas plafonné.

Séances absentes du registre : 0.

Lignes du registre sans journal : 0.

## 8. Configurations

| Config | driver | provider | effort | max_tokens | pass_budget | sampling | protocol_sha256 | system_prompt_sha256 |
|---|---|---|---|---|---|---|---|---|
| 8794bb01 | claude_code | subscription | medium | — | 0 | {} | 0d753121ff3b | 2c0cfcdf2525 |
| 8ab16b99 | claude_code | subscription | medium | — | 20 | {} | 0d753121ff3b | 771a85331a99 |
| cad94903 | claude_code | subscription | medium | — | 20 | {} | 0d753121ff3b | ad3638bc0185 |
| cf55aadc | claude_code | subscription | medium | — | 20 | {} | 0d753121ff3b | fc0256ac3976 |

## 9. Décisions appliquées

Aucune décision.

### Retirées des agrégats

Aucun.

### Non évalués

Aucun.

### Avertissements

Aucun.
