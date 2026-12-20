# nn-weight-writing

Faire écrire par un LLM tous les poids d'un réseau de neurones, sans entraînement, puis comparer le résultat aux règles écrites en code, à l'entraînement standard, à l'édition de poids et au steering.

## État

**Version publiée : [v0.1.0](https://github.com/Aliquanto3/nn-weight-writing/releases/tag/v0.1.0)** (2026-11-07), qui livre le **lot 1, reproduction critique**. Le harnais d'écriture de poids, les témoins, la collecte de données et le rapport sont terminés ; les lots 2 (images, jusqu'à MNIST) et 3 (tâches algorithmiques, transformer écrit) sont au stade de backlog (`_bmad-output/implementation-artifacts/sprint-status.yaml`). Sources dans [`docs/SOURCES.md`](docs/SOURCES.md), pistes dans [`docs/PISTES.md`](docs/PISTES.md).

### Ce qui est livré

- **Harnais de séance** (`nnww session`) : un LLM écrit un réseau (méthode A, en littéral ou par un programme) ou des règles en Python (méthode B), sans gradient, avec un budget de passes compté ; pilotes Claude Code et API, plafond de coût, journal vérifiable.
- **Jeux de données** : S, une reconstruction du jeu de Nuss générée par `nnww datagen legal`, avec un réservé que l'agent ne lit jamais ; R, des vraies références de Judilibre et du Conseil d'État face à de fausses issues de 10 SLM.
- **Témoins entraînés** (`nnww train`, `nnww retrain`) : architecture de référence (C) et encodeur de champs (F), avec courbe d'entraînement de 64 à 32 768 exemples.
- **Mesure et publication** (`nnww evaluate`, `nnww table`, `nnww publish`) : tableaux du lot générés depuis les artefacts, archives contrôlées par sha256.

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
