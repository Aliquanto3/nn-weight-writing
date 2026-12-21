# Jeux de données

Aucun jeu ne va dans un commit. Les jeux réservés restent dans `heldout/` ou hors du dépôt, jamais lus par l'agent.

## Jouet (lot 1)

Parité, comparaison de nombres, petit automate. Solution exacte connue : sert à valider le harnais, pas à conclure.

## S — reproduction de Nuss (lot 1)

- Références de la Cour de cassation, du Conseil d'État et des cours d'appel, fausses références selon 15 types d'erreurs typiques d'une invention de LLM (exemples cités par Nuss : pourvoi formé après la décision, 30 février, chambre inexistante).
- Reconstruit d'après un post LinkedIn, sans code ni données publiés : la reproduction reste approximative, et les écarts sont documentés (CAP-1, CAP-9).
- Repères de Nuss : réseau ~97 000 paramètres, 40 exemples non annotés, 97,7 % sur 4 000 références jamais vues, contre 82,8 % pour le même réseau entraîné sur 8 192 exemples annotés.
- Liste des 15 types reconstruite : 3 attestés, 12 de notre fait (`docs/verifications/1-1-reconstruction-s.md`). Format des références, proportions et métrique de Nuss inconnus, fixés et journalisés par 1-9. Le chiffre de référence diverge selon les republications (97,7 % contre 82,8 %, ou 97,8 % contre 94,6 %).
- Décision d'Anaël (CAP-1, 2026-11-06) : **feu vert avec réserve**. Réserves portées au rapport du lot 1 : types, format, proportions, chiffre de référence divergent.

## S-réservé (lot 1)

Mêmes données que S, mais l'agent ne connaît que 10 types d'erreurs ; les 5 autres n'apparaissent qu'à l'évaluation. Mesure la généralisation.

## R — sans circularité (lot 1)

- Vraies références : Judilibre (API du portail PISTE).
- Fausses références : hallucinations réelles de SLM, collectées via `slm-quality-bench`, chacune vérifiée inexistante.
- Un normaliseur commun aux vraies et aux fausses, pour que le format ne trahisse pas la classe.
- **Pré-étude** sur ~300 hallucinations : part des incohérentes (détectables sans base) contre les cohérentes (bon format, dates plausibles, décision inexistante), porte des 30 % (`methodes-et-lots.md`).
- **Construction (1-13, R1 du constat 1-3).** Sources : Judilibre (`/scan` du jour) pour la Cour de cassation, open data du Conseil d'État (index de 1-12) ; cours d'appel hors du champ. Champs publiés : `raw` (référence normalisée, 160 caractères au plus, sans nom), étiquette, type, et dans `sources.jsonl` la base, l'identifiant et les champs d'origine de chaque vraie (non-altération), le modèle de chaque fausse. Fenêtre : fausses datées dans la fenêtre de couverture de leur base, ou à date impossible ou future. Appariement : une vraie par fausse, même juridiction, même jour (ou jour voisin de même type de jour dans l'année), même formation si elle existe, même classe d'écart entre l'année de la décision et celle du numéro. Découpage par paire et par strate : séance de 20 paires, entraînement et réservé de même composition (pas d'entraînement sous 120 fausses, pas de jeu sous 80).

## Images (lot 2)

MNIST au lot 2 recadré (story 4-2) ; Fashion-MNIST et chiffres 8×8 de scikit-learn au lot 10 (epic 2, décision du 2026-12-21) ; formes synthétiques abandonnées. Licences : constat `docs/verifications/1-4-licences-images.md`.

- **MNIST, option B retenue le 2026-12-20 (Anaël)** : aucune image MNIST publiée. `nnww datagen mnist` télécharge les quatre fichiers IDX d'origine depuis le miroir de torchvision (`https://ossci-datasets.s3.amazonaws.com/mnist/`), contrôlés par sha256 codés en dur, dans un cache hors dépôt (`~/.cache/nn-weight-writing/mnist` par défaut). Sorties : `data/mnist/train` (60 000, ordre tiré par la graine, étiquettes pour C et le centroïde seulement), `data/mnist/session` (100 images tirées par la graine, sans étiquette), `data/mnist/noexamples` (vide), `heldout/mnist/eval` (10 000 images de test). Publication (revue 4-2) : pour une tâche d'images, `nnww publish` n'archive aucun code (arguments `code`, `rows` des appels d'outil remplacés par leur sha256 et leur longueur, `frozen/script.py` et `rules.py` retenus, empreintes dans `withheld.json`) ; une séance dont le journal expurgé ou les poids gelés recopient des fragments d'exemples (`pixel_overlap`) n'est pas publiée.
- Identifiants `mnist:<train|test>:<index d'origine>` : c'est la seule trace d'une image dans `journal.jsonl`, les sorties de passe et les archives. Les images montrées à l'agent (`show_examples`) partent au modèle seulement ; le journal en garde la référence, le format et la place dans la planche.
- Publiables : scores, scripts sans pixels recopiés, poids. Un script ou des poids signalés par l'audit de recouvrement (`pixel_overlap`) ne sont pas publiés.

- **Fashion-MNIST et chiffres 8×8 (lot 10)** : `nnww datagen fashion_mnist` et `nnww datagen digits8`, mêmes sorties que MNIST (`train`, `session`, `noexamples`, réservé), cache hors dépôt, sha256 codés en dur. Source de Fashion-MNIST : dépôt Zalando ou son miroir, au choix de 2-1, sha256 contrôlés ; chiffres 8×8 : `sklearn.datasets.load_digits` (scikit-learn ajouté au groupe `train`) ou fichier UCI d'origine. Journaux à références, attribution et avis de licence (`LICENSES/`) dans toute publication.

## À vérifier au cadrage (CAP-1)

| Point | Ce qu'il faut établir | Ressource d'Anaël |
|---|---|---|
| S d'après Nuss | Liste des 15 types et écarts connus avec l'original — traité : `docs/verifications/1-1-reconstruction-s.md`, feu vert avec réserve (Anaël, 2026-11-06) | — |
| MiMo via OpenRouter | Identifiant, prix, appels d'outils, vision ; son 97 % vient de la calibration du juge de `slm-quality-bench` et ne se transfère pas forcément à l'écriture de poids | Clé OpenRouter |
| Judilibre | Accès, licence de réutilisation, source équivalente pour le Conseil d'État, collecte des hallucinations via `slm-quality-bench` | Compte PISTE |
| Licences d'images | MNIST, Fashion-MNIST, chiffres de scikit-learn : réutilisation et republication des résultats | — |
