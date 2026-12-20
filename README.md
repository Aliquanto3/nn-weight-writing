# nn-weight-writing

Faire écrire par un LLM tous les poids d'un réseau de neurones, sans entraînement, puis comparer le résultat aux règles écrites en code, à l'entraînement standard, à l'édition de poids et au steering.

## État

**Version publiée : [v0.2.0](https://github.com/Aliquanto3/nn-weight-writing/releases/tag/v0.2.0)** (2026-12-20), qui livre l'**epic 4, pistes de la veille** : prédictions scellées, MNIST dans les conditions de Goworek, budget de passes, décompilation, classement MinAtar et méthode E. Version précédente : [v0.1.0](https://github.com/Aliquanto3/nn-weight-writing/releases/tag/v0.1.0) (2026-11-07, lot 1, reproduction critique). Sources dans [`docs/SOURCES.md`](docs/SOURCES.md), pistes dans [`docs/PISTES.md`](docs/PISTES.md).

### Ce qui est livré

- **Harnais de séance** (`nnww session`) : un LLM écrit un réseau (méthode A, en littéral ou par un programme) ou des règles en Python (méthode B), sans gradient, avec un budget de passes compté ; pilotes Claude Code et API, plafond de coût, journal vérifiable.
- **Jeux de données** : S, une reconstruction du jeu de Nuss générée par `nnww datagen legal`, avec un réservé que l'agent ne lit jamais ; R, des vraies références de Judilibre et du Conseil d'État face à de fausses issues de 10 SLM.
- **Témoins entraînés** (`nnww train`, `nnww retrain`) : architecture de référence (C) et encodeur de champs (F), avec courbe d'entraînement de 64 à 32 768 exemples.
- **Mesure et publication** (`nnww evaluate`, `nnww table`, `nnww publish`) : tableaux du lot générés depuis les artefacts, archives contrôlées par sha256.

### Résultats de l'epic 4 (v0.2.0)

Chaque lot a son protocole et ses prédictions commités avant la première mesure (`config/lots/lot-N.toml`). Comptes rendus dans [`docs/experiences/`](docs/experiences/).

- **MNIST (lot 2)** : les réseaux écrits par Sonnet font 36,6 à 41,1 %, sous l'image moyenne de chaque chiffre dès 64 exemples (70,3 %) et sous le même réseau entraîné (68,4 % à 64 exemples, 96,2 % à 60 000) ; les règles en Python font 54,7 %. Hypothèse scellée confirmée ; ordre de grandeur de Goworek retrouvé (49,6 %).
- **Budget de passes (lot 4)** : sur S, A-programme passe de 82,0 % sans exécution à 92,4 % avec 2 passes et 96,0 % avec 20 ; l'essai-erreur compte.
- **Décompilation (lots 6 et 8)** : aucun des 4 réseaux traduits en Python n'atteint 99 % d'accord avec le réseau ; l'accord moyen est de 91,7 % avec la description de la tâche, 77,6 % à l'aveugle.
- **MinAtar (lot 5)** : sur weight-space-bench, les poids écrits font 15,5 (Sonnet) et 44,0 (Opus), proches du classement publié ; les politiques écrites en Python font 48,6 et **104,5**, au-dessus de PPO entraîné 500 M pas. Coût 23,58 $.
- **Méthode E (lots 7 et 9)** : partir des poids écrits donne 5 à 16 points d'avance sur un départ aléatoire, mais l'affinage par gradient efface les bons réseaux écrits (A-programme : 93,1 % au départ, 62,6 à 79,1 % après affinage jusqu'à 1 024 exemples), même à taux d'apprentissage divisé par dix.

### Résultats du lot 1

Rapport : [`docs/rapport-lot1.md`](docs/rapport-lot1.md), chiffres dans [`docs/mesures/lot1.md`](docs/mesures/lot1.md). Les exactitudes sont mesurées sur un jeu réservé.

- **Résultat négatif contre les règles écrites** : sur S, écrire les poids ne bat nettement les règles en code dans aucune case (Sonnet : règles 99,1 %, poids écrits à 10⁵ paramètres 91,2 % ; Fable : 98,4 % pour les deux).
- **Avantage nominal face à l'entraînement standard à données comparables** (40 exemples vus par l'agent contre 51,7 % pour le réseau entraîné sur 64), sous réserve : l'entraînement n'est pas réglé pour les petits effectifs, c'est une borne haute.
- **Le jeu de Nuss n'est pas reproduit** : S est une reconstruction, avec ses réserves de distribution ; MiMo-V2.6-Pro ne tient pas S.
- **Sur R** (vraies et fausses références indépendantes), les règles écrites atteignent le plafond de la grille (72,4 %), les poids écrits 69,0 % ; réserve forte sur le classement des fausses.

## Démarrer

Prérequis : Python 3.14 ou plus et [uv](https://docs.astral.sh/uv/). Réévaluer le lot 1 depuis les archives de la release (`runs-lot1.tar.gz`, `r-lot1.tar.gz`, empreintes dans `SHA256SUMS`) :

```
mkdir ROOT && tar xzf runs-lot1.tar.gz -C ROOT && tar xzf r-lot1.tar.gz -C ROOT
uv sync
uv run nnww datagen legal --seed 0 --root ROOT
uv run nnww evaluate --lot-dir ROOT/runs/1 --heldout-root ROOT/heldout
uv run nnww table --lot 1 --root ROOT --strict
```

Les séances d'écriture (`nnww session`) appellent des LLM payants : le registre `nnww ledger` tient le coût. Tests : `uv run pytest`.

## Idée

Début novembre 2026, Jacob Lauritzen (Legora) a fait écrire par Fable les poids d'un réseau d'environ 100 k paramètres qui distingue vraies et fausses citations juridiques ([fil sur X](https://x.com/jacsebl/status/2117606206764175543)). Jorick Nuss a reproduit l'expérience sur le droit français avec Claude Sonnet 5.5 : 97,7 % de précision pour les poids écrits, contre 82,8 % pour le même réseau entraîné sur 8 192 exemples annotés. Ces chiffres sont ceux qu'il rapporte ; ni code ni données n'ont été publiés.

Ce dépôt veut vérifier ce résultat avec les témoins qui manquent, puis voir jusqu'où la méthode tient :

- **témoin à règles** : le même LLM écrit des règles en Python ; si elles valent le réseau, celui-ci n'apporte rien ;
- **courbe d'entraînement** : à partir de combien d'exemples annotés l'entraînement rattrape-t-il les poids écrits ?
- **données moins circulaires** : vraies références tirées de l'open data, fausses références tirées de vraies hallucinations de SLM ;
- **montée en taille et en difficulté** : des tâches à règles aux tâches perceptives, de 10⁴ à 10⁷ paramètres, puis la greffe d'un circuit écrit dans un petit modèle de langage.

## Ce que ce n'est pas

Un détecteur de références juridiques prêt à l'emploi. Un réseau sans base de données vérifie la cohérence d'une référence, pas son existence.

## Projets liés

- [slm-weight-editing](https://github.com/Aliquanto3/slm-weight-editing) : un LLM édite quelques poids d'un SLM déjà entraîné pour corriger un défaut.
- [mood-steering-slm](https://github.com/Aliquanto3/mood-steering-slm) : un vecteur ajouté aux activations à l'inférence, sans toucher aux poids.
- [slm-quality-bench](https://github.com/Aliquanto3/slm-quality-bench) : banc d'évaluation en français des SLM, source possible de vraies hallucinations.

## Licence

[Apache 2.0](LICENSE).
