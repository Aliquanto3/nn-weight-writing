# 4-6 : méthode E sur S (affinage des réseaux écrits), lot 7

Statut : boucle exécutée le 2026-12-20 (320 entraînements, CPU, 0 $), protocole et prédictions figés avant dans `config/lots/lot-7.toml` (9297ee2).

## Protocole

- Réseaux de départ : 8 séances A comptées de `legal_s` du lot 1 (A-programme 10^5 : Sonnet t1 à t3, Fable t1 ; A-littéral 10^4 : Sonnet t1 à t3, Fable t1), lues dans le tableau de `docs/experiences/1-10-s-sonnet.md` (`parse_table`, filtre de `scripts/methode_e.py`). Dossiers de `runs/1/` en lecture seule, empreintes vérifiées par `retrain`.
- Deux départs par réseau, même architecture : `written` (poids gelés copiés en mémoire, `retrain(init="written")`) et `random` (initialisation par défaut, témoin « même réseau »).
- N = 64, 256, 1 024, 8 192 ; graines 0 à 4. La graine règle le tirage des N exemples (sans remise dans `data/legal_s/train`, `retrain(sample="seeded")`) et l'ordre des lots ; pour `random`, aussi l'initialisation. À graine égale, E et aléatoire voient exactement les mêmes exemples (appariement) ; `run.json` porte le tirage (`dataset.sample` : graine, N, empreinte des indices). Le lot 1 (`train`, `retrain` par défaut) garde les N premiers exemples.
- Hyperparamètres de `config/train.toml` pour `legal_s` (adam, lr 0,01, 100 époques, lot 64), sans réglage.
- Échec : exactitude réservée finale < 90 % (`measure`, même code que C). Fiabilité : échecs/5 avec intervalle de Wilson à 95 %.
- Sorties : `runs/7/train/<séance>-written-n{N}-s{graine}` et `<séance>-retrain-n{N}-s{graine}`, résultats dans `runs/7/methode-e.jsonl` (reprise : une ligne existante n'est pas refaite ; un réseau gelé sans ligne, après un arrêt, est mesuré sans réentraînement, `seconds` vide). `run.json` porte `dataset.init` et `dataset.init_weights_sha256` pour `written`.
- Contrôle avant la boucle : `uv run --group train python scripts/methode_e.py check-start --table docs/experiences/1-10-s-sonnet.md --runs-from <runs/1 des séances> --root <racine avec data/ et heldout/>` gèle chaque départ écrit à 0 époque dans un dossier temporaire et compare son exactitude réservée à celle du lot 1 (code de sortie 1 sur un écart).
- Commandes : `uv run --group train python scripts/methode_e.py run --table docs/experiences/1-10-s-sonnet.md --runs-from <runs/1 des séances>` puis `uv run python scripts/methode_e.py table` (sans PyTorch). 320 entraînements, CPU, 0 $.

## Résultats

Exactitude réservée moyenne (%) par famille de départ, 4 réseaux × 5 graines = 20 entraînements par case ; échec = moins de 90 %.

| Famille | Départ écrit (lot 1) | Bras | N = 64 | 256 | 1 024 | 8 192 |
|---|---|---|---|---|---|---|
| A-programme 10^5 | 93,1 (85,8 à 98,4) | E (départ écrit) | 62,6 ; 20/20 | 65,8 ; 20/20 | 70,7 ; 20/20 | 88,2 ; 13/20 |
| | | aléatoire | 52,1 ; 20/20 | 56,5 ; 20/20 | 61,6 ; 20/20 | 78,1 ; 20/20 |
| | | prévu E | 91 ; 30 % | 91 ; 30 % | 92 ; 25 % | 93 ; 20 % |
| A-littéral 10^4 | 67,2 (56,4 à 87,9) | E (départ écrit) | 60,7 ; 20/20 | 62,8 ; 20/20 | 67,3 ; 20/20 | 88,9 ; 14/20 |
| | | aléatoire | 52,6 ; 20/20 | 57,2 ; 20/20 | 61,8 ; 20/20 | 86,3 ; 17/20 |
| | | prévu E | 66 ; 75 % | 67 ; 75 % | 70 ; 75 % | 86 ; 60 % |
| Prévu aléatoire | | | 52 ; 100 % | 56 ; 100 % | 63 ; 100 % | 84 ; 90 % |

Écart apparié moyen E − aléatoire (points) : A-programme +10,5 / +9,3 / +9,1 / +10,1 ; A-littéral +8,1 / +5,6 / +5,5 / +2,6.

**Hypothèse principale** (E ≥ aléatoire + 5 points à N ≤ 1 024 pour les deux familles ; l'écart se referme à 8 192 pour A-littéral, pas pour A-programme) : **confirmée**, de justesse pour A-littéral (+5,5 et +5,6).

**Mais l'affinage détruit les réseaux écrits.** Aucun des 160 entraînements E ne dépasse 90 % à N ≤ 1 024, alors que trois des quatre réseaux A-programme de départ y étaient déjà (94,9, 93,1 et 98,4 %). Partis de 93,1 % en moyenne, ils tombent à 62,6 % après 100 époques sur 64 exemples : l'entraînement efface en grande partie ce que l'agent avait écrit, et le départ écrit ne garde qu'une avance d'environ 10 points sur le hasard. À N = 8 192, E remonte à 88 à 89 %, encore sous le départ écrit d'A-programme. Le réseau écrit seul reste donc la meilleure option à tout N testé pour A-programme ; pour A-littéral Sonnet (56 à 66 % au départ), E n'aide qu'à N = 8 192, comme le départ aléatoire.

**Prédictions** : le bras aléatoire est bien prévu (écart ≤ 2,2 points) ; E sur A-programme est surestimé de 28 points à N = 64 (91 prévu, 62,6 mesuré) et le taux d'échec de 70 points (30 % prévu, 100 % mesuré). La prédiction supposait que l'affinage garderait les poids écrits.

Cause probable, non testée : le taux d'apprentissage du lot 1 (adam, 0,01, 100 époques), réglé pour un départ aléatoire, est trop fort pour affiner (voir Réserves). Le protocole est appliqué tel qu'il a été scellé ; un lot E à faible taux ou avec arrêt précoce serait une autre expérience.

## Tableau par réseau

Sortie de `uv run python scripts/methode_e.py table --root <racine du lot 1>` (moyenne ± écart-type, échecs/5, Wilson 95 %).

| Réseau | N | E : moy ± é.-t. (%) ; échecs ; Wilson 95 % | Aléatoire : moy ± é.-t. (%) ; échecs ; Wilson 95 % | Écart apparié E - aléa. (points) |
|---|---|---|---|---|
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 64 | 78,6 ± 1,8 ; 5/5 ; [0,57, 1,00] | 52,6 ± 1,3 ; 5/5 ; [0,57, 1,00] | +26,0 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 256 | 77,4 ± 2,2 ; 5/5 ; [0,57, 1,00] | 57,3 ± 1,3 ; 5/5 ; [0,57, 1,00] | +20,0 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 1024 | 80,4 ± 1,1 ; 5/5 ; [0,57, 1,00] | 62,3 ± 1,4 ; 5/5 ; [0,57, 1,00] | +18,1 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 8192 | 92,8 ± 1,2 ; 0/5 ; [0,00, 0,43] | 87,6 ± 3,5 ; 4/5 ; [0,38, 0,96] | +5,2 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 64 | 54,0 ± 1,4 ; 5/5 ; [0,57, 1,00] | 52,6 ± 1,3 ; 5/5 ; [0,57, 1,00] | +1,4 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 256 | 57,4 ± 1,5 ; 5/5 ; [0,57, 1,00] | 57,3 ± 1,3 ; 5/5 ; [0,57, 1,00] | +0,0 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 1024 | 62,8 ± 0,9 ; 5/5 ; [0,57, 1,00] | 62,3 ± 1,4 ; 5/5 ; [0,57, 1,00] | +0,5 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 8192 | 86,8 ± 2,1 ; 5/5 ; [0,57, 1,00] | 87,6 ± 3,5 ; 4/5 ; [0,38, 0,96] | -0,8 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 64 | 56,1 ± 1,7 ; 5/5 ; [0,57, 1,00] | 52,6 ± 1,3 ; 5/5 ; [0,57, 1,00] | +3,5 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 256 | 59,3 ± 2,1 ; 5/5 ; [0,57, 1,00] | 57,3 ± 1,3 ; 5/5 ; [0,57, 1,00] | +2,0 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 1024 | 63,5 ± 0,8 ; 5/5 ; [0,57, 1,00] | 62,3 ± 1,4 ; 5/5 ; [0,57, 1,00] | +1,2 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 8192 | 88,5 ± 0,9 ; 5/5 ; [0,57, 1,00] | 87,6 ± 3,5 ; 4/5 ; [0,38, 0,96] | +1,0 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 64 | 54,1 ± 1,0 ; 5/5 ; [0,57, 1,00] | 52,5 ± 1,5 ; 5/5 ; [0,57, 1,00] | +1,5 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 256 | 57,1 ± 2,1 ; 5/5 ; [0,57, 1,00] | 56,8 ± 1,6 ; 5/5 ; [0,57, 1,00] | +0,3 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 1024 | 62,5 ± 1,1 ; 5/5 ; [0,57, 1,00] | 60,1 ± 1,0 ; 5/5 ; [0,57, 1,00] | +2,3 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 8192 | 87,7 ± 2,8 ; 4/5 ; [0,38, 0,96] | 82,5 ± 2,2 ; 5/5 ; [0,57, 1,00] | +5,2 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 64 | 54,1 ± 4,4 ; 5/5 ; [0,57, 1,00] | 51,0 ± 1,5 ; 5/5 ; [0,57, 1,00] | +3,1 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 256 | 51,3 ± 1,9 ; 5/5 ; [0,57, 1,00] | 53,1 ± 4,2 ; 5/5 ; [0,57, 1,00] | -1,7 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 1024 | 61,0 ± 7,7 ; 5/5 ; [0,57, 1,00] | 57,1 ± 6,6 ; 5/5 ; [0,57, 1,00] | +4,0 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 8192 | 89,2 ± 0,8 ; 4/5 ; [0,38, 0,96] | 62,7 ± 17,5 ; 5/5 ; [0,57, 1,00] | +26,6 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 64 | 68,2 ± 4,0 ; 5/5 ; [0,57, 1,00] | 52,4 ± 1,4 ; 5/5 ; [0,57, 1,00] | +15,7 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 256 | 73,2 ± 1,9 ; 5/5 ; [0,57, 1,00] | 57,7 ± 1,8 ; 5/5 ; [0,57, 1,00] | +15,6 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 1024 | 77,2 ± 1,2 ; 5/5 ; [0,57, 1,00] | 63,1 ± 0,6 ; 5/5 ; [0,57, 1,00] | +14,1 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 8192 | 90,6 ± 0,4 ; 0/5 ; [0,00, 0,43] | 83,5 ± 1,0 ; 5/5 ; [0,57, 1,00] | +7,1 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 64 | 59,6 ± 1,7 ; 5/5 ; [0,57, 1,00] | 52,5 ± 1,6 ; 5/5 ; [0,57, 1,00] | +7,1 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 256 | 62,5 ± 1,0 ; 5/5 ; [0,57, 1,00] | 57,6 ± 1,5 ; 5/5 ; [0,57, 1,00] | +4,9 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 1024 | 69,7 ± 1,1 ; 5/5 ; [0,57, 1,00] | 63,2 ± 0,7 ; 5/5 ; [0,57, 1,00] | +6,4 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 8192 | 88,9 ± 1,3 ; 4/5 ; [0,38, 0,96] | 83,6 ± 0,7 ; 5/5 ; [0,57, 1,00] | +5,4 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 64 | 68,3 ± 5,7 ; 5/5 ; [0,57, 1,00] | 52,5 ± 1,5 ; 5/5 ; [0,57, 1,00] | +15,8 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 256 | 76,1 ± 3,7 ; 5/5 ; [0,57, 1,00] | 57,7 ± 1,4 ; 5/5 ; [0,57, 1,00] | +18,4 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 1024 | 74,8 ± 1,1 ; 5/5 ; [0,57, 1,00] | 63,0 ± 0,7 ; 5/5 ; [0,57, 1,00] | +11,8 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 8192 | 84,0 ± 0,6 ; 5/5 ; [0,57, 1,00] | 82,5 ± 1,9 ; 5/5 ; [0,57, 1,00] | +1,5 |

| N | Écart apparié moyen sur les réseaux (points) | Réseaux |
|---|---|---|
| 64 | +9,3 | 8 |
| 256 | +7,4 | 8 |
| 1024 | +7,3 | 8 |
| 8192 | +6,4 | 8 |

## Lot 9 : affinage doux (lr 0,001)

Décidé par Anaël après le lot 7 ; protocole, seul changement (taux d'apprentissage 0,01 → 0,001, `config/train-lot9.toml`) et prédictions scellés avant toute mesure dans `config/lots/lot-9.toml` (6160d44). Commande : `scripts/methode_e.py run --lot 9 --config config/train-lot9.toml` ; les 320 lignes de `runs/9/methode-e.jsonl` portent `learning_rate = 0.001` et `epochs = 100` (vérifié).

| Famille | Bras | N = 64 | 256 | 1 024 | 8 192 |
|---|---|---|---|---|---|
| A-programme 10^5 (départ 93,1) | E, lr 0,001 | 66,0 ; 20/20 | 69,8 ; 20/20 | 79,1 ; 20/20 | 90,4 ; 6/20 |
| | E, lr 0,01 (lot 7) | 62,6 | 65,8 | 70,7 | 88,2 |
| | aléatoire, lr 0,001 | 52,5 | 56,6 | 62,8 | 79,6 |
| | prévu E | 88 ; 50 % | 88 ; 50 % | 88 ; 45 % | 91 ; 35 % |
| A-littéral 10^4 (départ 67,2) | E, lr 0,001 | 61,6 ; 20/20 | 65,3 ; 20/20 | 71,4 ; 20/20 | 89,6 ; 14/20 |
| | aléatoire, lr 0,001 | 53,0 | 57,4 | 64,5 | 85,6 ; 20/20 |
| | prévu E | 64 | 65 | 67 | 86 |

Moyenne (%) ; échecs sous 90 % sur 20 entraînements.

**Hypothèse principale : rejetée.** E sur A-programme reste loin du départ écrit moins 5 points (88,1 %) à N ≤ 1 024 (66,0 / 69,8 / 79,1), et ne dépasse l'affinage à 0,01 de 5 points qu'à N = 1 024 (+3,4 / +4,0 / +8,4). **Secondaire : confirmée**, E ≥ aléatoire + 5 points à N ≤ 1 024 pour les deux familles (A-programme +13,5 / +13,2 / +16,3 ; A-littéral +8,6 / +7,9 / +6,9).

Diviser le taux par dix ne garde pas les réseaux écrits : le meilleur réseau Sonnet (94,9 %) tombe encore vers 73 % à N = 64. Piste d'explication, non testée : Adam normalise chaque gradient, si bien que chacun des ~10^5 poids bouge d'environ un pas de taille lr à chaque mise à jour, même quand son gradient est minuscule ; 100 pas à 0,001 suffisent à déplacer les seuils précis qu'un réseau écrit à la main utilise. Un affinage par SGD, ou limité aux dernières couches, testerait cette explication. Seul résultat net en faveur de E : à N = 8 192, A-programme affiné atteint 90,4 % (14 entraînements sur 20 au-dessus de 90 %), contre 79,6 % depuis le hasard.

Réserve (second avis) : le script exige `--config` hors du lot 7 mais ne vérifie pas que c'est le fichier scellé ; le contrôle est fait a posteriori sur les colonnes `learning_rate` et `epochs` des résultats.

### Tableau par réseau (lot 9)

| Réseau | N | E : moy ± é.-t. (%) ; échecs ; Wilson 95 % | Aléatoire : moy ± é.-t. (%) ; échecs ; Wilson 95 % | Écart apparié E - aléa. (points) |
|---|---|---|---|---|
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 64 | 80,2 ± 3,8 ; 5/5 ; [0,57, 1,00] | 53,1 ± 1,6 ; 5/5 ; [0,57, 1,00] | +27,2 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 256 | 83,7 ± 2,0 ; 5/5 ; [0,57, 1,00] | 57,4 ± 1,6 ; 5/5 ; [0,57, 1,00] | +26,3 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 1024 | 87,2 ± 0,6 ; 5/5 ; [0,57, 1,00] | 64,5 ± 1,1 ; 5/5 ; [0,57, 1,00] | +22,6 |
| legal_s-A-literal-1e4-fable-5,1-t1-20261106T075353Z | 8192 | 93,1 ± 0,3 ; 0/5 ; [0,00, 0,43] | 85,7 ± 0,9 ; 5/5 ; [0,57, 1,00] | +7,4 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 64 | 55,7 ± 1,3 ; 5/5 ; [0,57, 1,00] | 53,1 ± 1,6 ; 5/5 ; [0,57, 1,00] | +2,7 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 256 | 58,0 ± 1,2 ; 5/5 ; [0,57, 1,00] | 57,4 ± 1,6 ; 5/5 ; [0,57, 1,00] | +0,6 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 1024 | 65,4 ± 0,9 ; 5/5 ; [0,57, 1,00] | 64,5 ± 1,1 ; 5/5 ; [0,57, 1,00] | +0,9 |
| legal_s-A-literal-1e4-sonnet-5,5-t1-20261106T062928Z | 8192 | 88,4 ± 0,5 ; 5/5 ; [0,57, 1,00] | 85,7 ± 0,9 ; 5/5 ; [0,57, 1,00] | +2,8 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 64 | 55,1 ± 0,8 ; 5/5 ; [0,57, 1,00] | 53,1 ± 1,6 ; 5/5 ; [0,57, 1,00] | +2,1 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 256 | 60,9 ± 1,8 ; 5/5 ; [0,57, 1,00] | 57,4 ± 1,6 ; 5/5 ; [0,57, 1,00] | +3,5 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 1024 | 68,5 ± 0,6 ; 5/5 ; [0,57, 1,00] | 64,5 ± 1,1 ; 5/5 ; [0,57, 1,00] | +4,0 |
| legal_s-A-literal-1e4-sonnet-5,5-t2-20261106T064131Z | 8192 | 89,4 ± 0,6 ; 4/5 ; [0,38, 0,96] | 85,7 ± 0,9 ; 5/5 ; [0,57, 1,00] | +3,7 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 64 | 55,2 ± 1,2 ; 5/5 ; [0,57, 1,00] | 52,9 ± 1,7 ; 5/5 ; [0,57, 1,00] | +2,3 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 256 | 58,5 ± 1,5 ; 5/5 ; [0,57, 1,00] | 57,2 ± 1,5 ; 5/5 ; [0,57, 1,00] | +1,3 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 1024 | 64,6 ± 1,1 ; 5/5 ; [0,57, 1,00] | 64,3 ± 1,4 ; 5/5 ; [0,57, 1,00] | +0,2 |
| legal_s-A-literal-1e4-sonnet-5,5-t3-20261106T065605Z | 8192 | 87,6 ± 0,8 ; 5/5 ; [0,57, 1,00] | 85,3 ± 1,2 ; 5/5 ; [0,57, 1,00] | +2,3 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 64 | 61,5 ± 3,9 ; 5/5 ; [0,57, 1,00] | 51,7 ± 1,7 ; 5/5 ; [0,57, 1,00] | +9,7 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 256 | 66,6 ± 2,4 ; 5/5 ; [0,57, 1,00] | 53,4 ± 4,7 ; 5/5 ; [0,57, 1,00] | +13,2 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 1024 | 85,8 ± 2,0 ; 5/5 ; [0,57, 1,00] | 55,6 ± 7,7 ; 5/5 ; [0,57, 1,00] | +30,2 |
| legal_s-A-program-1e5-fable-5,1-t1-20261106T074549Z | 8192 | 95,0 ± 0,3 ; 0/5 ; [0,00, 0,43] | 64,1 ± 19,4 ; 5/5 ; [0,57, 1,00] | +30,9 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 64 | 70,9 ± 2,1 ; 5/5 ; [0,57, 1,00] | 52,8 ± 1,6 ; 5/5 ; [0,57, 1,00] | +18,1 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 256 | 74,7 ± 2,6 ; 5/5 ; [0,57, 1,00] | 57,5 ± 1,3 ; 5/5 ; [0,57, 1,00] | +17,2 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 1024 | 82,9 ± 0,3 ; 5/5 ; [0,57, 1,00] | 65,3 ± 0,4 ; 5/5 ; [0,57, 1,00] | +17,6 |
| legal_s-A-program-1e5-sonnet-5,5-t1-20261106T062003Z | 8192 | 90,9 ± 0,2 ; 0/5 ; [0,00, 0,43] | 84,6 ± 0,7 ; 5/5 ; [0,57, 1,00] | +6,3 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 64 | 60,5 ± 1,2 ; 5/5 ; [0,57, 1,00] | 52,8 ± 1,5 ; 5/5 ; [0,57, 1,00] | +7,7 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 256 | 63,8 ± 2,0 ; 5/5 ; [0,57, 1,00] | 57,7 ± 1,5 ; 5/5 ; [0,57, 1,00] | +6,1 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 1024 | 72,0 ± 0,9 ; 5/5 ; [0,57, 1,00] | 64,9 ± 0,5 ; 5/5 ; [0,57, 1,00] | +7,1 |
| legal_s-A-program-1e5-sonnet-5,5-t2-20261106T062355Z | 8192 | 90,3 ± 0,5 ; 1/5 ; [0,04, 0,62] | 84,7 ± 0,4 ; 5/5 ; [0,57, 1,00] | +5,6 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 64 | 71,1 ± 4,5 ; 5/5 ; [0,57, 1,00] | 52,8 ± 1,5 ; 5/5 ; [0,57, 1,00] | +18,4 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 256 | 74,0 ± 2,8 ; 5/5 ; [0,57, 1,00] | 57,6 ± 1,5 ; 5/5 ; [0,57, 1,00] | +16,4 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 1024 | 75,6 ± 0,6 ; 5/5 ; [0,57, 1,00] | 65,5 ± 0,4 ; 5/5 ; [0,57, 1,00] | +10,1 |
| legal_s-A-program-1e5-sonnet-5,5-t3-20261106T062619Z | 8192 | 85,4 ± 1,2 ; 5/5 ; [0,57, 1,00] | 84,8 ± 0,2 ; 5/5 ; [0,57, 1,00] | +0,7 |

| N | Écart apparié moyen sur les réseaux (points) | Réseaux |
|---|---|---|
| 64 | +11,0 | 8 |
| 256 | +10,5 | 8 |
| 1024 | +11,6 | 8 |
| 8192 | +7,5 | 8 |

## Réserves

- Le taux d'apprentissage (0,01) n'est pas réglé pour l'affinage : il peut défaire des poids écrits qui étaient déjà bons.
- 5 graines par case : intervalles de Wilson larges ; les écarts sont indicatifs.
- Les 8 réseaux de départ ont des exactitudes de départ très différentes (56 à 98 %) : lire l'écart par réseau avant la moyenne.
