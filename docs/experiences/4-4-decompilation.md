# Décompilation des réseaux écrits (lots 6 et 8, stories 4-4 et 4-7)

Piste 3 de `docs/veille-concurrence-2026-12-20.md`, d'après Goworek et al. (arXiv 2611.21449,
§ 2.1.1) : un agent traduit en Python un réseau déjà écrit et gelé, et l'on mesure si le programme
obtenu est ce réseau. Question posée : un agent sait-il lire ce qu'un réseau écrit a appris ?

## Protocole

- **Sources** : les 4 réseaux A-programme 10⁵ du lot 1 sur la tâche S (Sonnet t1, t2, t3 et
  Fable t1), pré-enregistrés par case (`source_run`) dans `config/lots/lot-6.toml` et
  `config/lots/lot-8.toml`, commités avant toute séance.
- **Agent** : Sonnet 5.5 par le pilote Claude Code (abonnement, 0 $ facturé), une séance par
  réseau, 20 passes permises. Pendant une passe, le code de l'agent dispose des poids (`WEIGHTS`),
  de l'architecture (`MANIFEST`) et de l'encodeur ; le programme gelé tourne sans eux.
- **Mesure** (`nnww decompile-check`, après gel, sur `heldout/legal_s/eval`, 4 000 exemples) :
  accord programme / réseau, traduction **exacte** si l'accord atteint le seuil scellé de 99 % ;
  accord avec les règles B du lot 1 ; charge littérale du programme (drapeau au-delà de 512).
- **Lot 6** : l'agent reçoit, comme en méthode B, la description de la tâche et le vocabulaire
  commenté des types d'erreur.
- **Lot 8** (décidé par Anaël après le lot 6) : à l'aveugle. Ni description, ni nom de tâche, ni
  vocabulaire commenté ; l'encodeur sous un nom neutre (`chars@1`), les classes de sortie
  (`real`, `fake`) et les exemples non annotés. La consigne vise l'accord avec le réseau, erreurs
  comprises, et l'agent prévoit cet accord (et non une exactitude).

## Résultats

Mesures complètes : `docs/mesures/decompilation-lots-6-8.json`.

| Lot | Réseau source | Exactitude du réseau | Exactitude du programme | Accord programme / réseau | Exacte (≥ 99 %) | Accord avec B (lot 1) | Passes | Prévu par l'agent |
|---|---|---|---|---|---|---|---|---|
| 6 | Sonnet t1 | 94,9 % | 99,2 % | 94,1 % | non | 97,6 à 98,7 % | 0 | 80 (exactitude) |
| 6 | Sonnet t2 | 85,8 % | 96,9 % | 83,1 % | non | 96,8 à 98,5 % | 0 | 80 (exactitude) |
| 6 | Sonnet t3 | 93,0 % | 99,8 % | 92,9 % | non | 98,2 à 99,3 % | 0 | 85 (exactitude) |
| 6 | Fable t1 | 98,4 % | 98,4 % | 96,8 % | non | 97,9 à 100 % | 0 | 80 (exactitude) |
| 8 | Sonnet t1 | 94,9 % | 79,7 % | 84,3 % | non | 78,2 à 80,2 % | 0 | 70 (accord) |
| 8 | Sonnet t2 | 85,8 % | 76,5 % | 76,0 % | non | 75,0 à 77,0 % | 0 | 60 (accord) |
| 8 | Sonnet t3 | 93,0 % | 70,0 % | 72,7 % | non | 68,5 à 70,5 % | 0 | 60 (accord) |
| 8 | Fable t1 | 98,4 % | 75,8 % | 77,2 % | non | 74,3 à 76,3 % | 0 | 60 (accord) |

Aucun drapeau de charge littérale (87 à 272 équivalents nombres, sous 512). Coût des 8 séances :
0 $ facturé, 0,33 $ d'équivalent API.

**Prédictions pré-enregistrées** :
- Lot 6 : au moins 2 traductions exactes sur 4 ; observé 0. Prédiction réfutée.
- Lot 8 : 0 ou 1 traduction exacte et au moins une passe de lecture des poids par séance ;
  observé 0 traduction exacte et **aucune passe**. Accord prévu 95 / 86 / 94 / 97 %, mesuré
  84,3 / 76,0 / 72,7 / 77,2 % (écart moyen −15,5 points). Le seuil « l'aveugle aide de 3 points »
  n'est pas atteint : l'accord moyen baisse de 91,7 % (lot 6) à 77,6 % (lot 8).

## Lecture

1. **Sonnet n'a jamais lu les poids.** Sur 8 séances, 0 passe sur 160 permises : chaque séance
   soumet un programme puis le gèle. Au lot 8, l'agent l'écrit lui-même au gel : il n'a ni comparé
   son programme au réseau ni lu les poids, et ses règles viennent des exemples affichés.
2. **Avec la description (lot 6), l'agent réécrit la tâche, pas le réseau.** Ses programmes sont
   meilleurs que les réseaux (96,9 à 99,8 %) et s'accordent mieux avec les règles B du lot 1
   (97 à 100 %) qu'avec le réseau à traduire (83 à 97 %). Une traduction fidèle reproduirait les
   erreurs du réseau ; ici l'agent les corrige.
3. **Sans la description (lot 8), l'agent devine la tâche depuis 40 exemples.** Les exemples
   bruts laissent voir le domaine juridique (réserve de la story 4-7) : l'agent écrit des règles de
   références juridiques plus pauvres (70 à 80 % d'exactitude) et l'accord avec le réseau baisse.
   Il sous-estime lui-même cet accord (60 à 70 % prévus), ce qui montre qu'il sait ne pas avoir
   traduit le réseau.
4. **Comparaison avec Goworek** : leurs agents décompilaient un réseau de Breakout (100 %
   d'accord sur 49 189 états) en lisant les poids, sur une tâche qui ne se devine pas depuis une
   description. Notre résultat ne contredit pas le leur ; il dit qu'un agent laissé libre de choisir
   préfère deviner la tâche plutôt que lire 10⁵ poids, même quand la lecture est le seul chemin vers
   l'objectif annoncé.

## Réserves

- Un seul modèle (Sonnet 5.5, effort par défaut du pilote), une séance par réseau.
- Les 4 réseaux sources ne sont pas indépendants (même tâche, trois issus de Sonnet).
- Le prompt aveugle garde les exemples bruts : la tâche reste devinable.
- La méthode `decompile` ne force aucune passe : « ne pas lire les poids » est un choix de l'agent,
  que le protocole permet.

## Suites possibles

- Forcer la lecture : exiger au moins une passe avant le gel, ou ne montrer aucun exemple brut
  (seulement leurs encodages), pour que deviner la tâche soit impossible.
- Autre agent : Opus 5.5 ou Fable par le même pilote (0 $ facturé sur l'abonnement).
- Réseaux sans tâche devinable (ex. un réseau MinAtar de la piste 4), plus proches du cas de
  Goworek.
