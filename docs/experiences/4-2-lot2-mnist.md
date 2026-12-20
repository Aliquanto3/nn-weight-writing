# Lot 2 : MNIST dans les conditions de Goworek (story 4-2)

Piste 2 de `docs/veille-concurrence-2026-12-20.md`. Goworek et al. (arXiv 2611.21449, § 3.1) font
écrire à GPT-6 Astra, en une réponse sans outil ni image, les poids d'un réseau 784 → 32 → 32 → 10
pour MNIST : **49,6 %** en moyenne sur 3 essais, contre **82,0 %** pour l'image moyenne de chaque
chiffre et **96,7 %** pour le même réseau entraîné sur 60 000 images. Nous reprenons cette ligne de
base et y ajoutons la méthode B, la courbe d'entraînement C et notre protocole (exemples non
annotés montrés en images, passes comptées).

## Protocole

- `config/lots/lot-2.toml`, commité avant toute séance et toute mesure de témoin (de1e596) :
  4 cases × 3 essais, Sonnet 5.5 par le pilote Claude Code (0 $ facturé), taille visée 10⁴
  (fenêtre [3 162 ; 31 623], qui contient le 784 → 32 → 32 → 10 de Goworek, 26 506 paramètres).
- Données : fichiers IDX d'origine depuis le miroir de torchvision, sha256 vérifiés, cache hors
  dépôt. `session` : 100 images d'entraînement non annotées, montrées par l'outil
  `show_examples` (planches PNG) ; `noexamples` : aucune image, condition « à la Goworek ».
  Évaluation sur les 10 000 images de test (`heldout/mnist/eval`), après gel.
- Licence (option B retenue par Anaël) : aucune image MNIST n'est publiée ; journaux et archives
  ne portent que des références `mnist:<split>:<index>` ; aucun drapeau de recopie de pixels sur
  les 12 séances.
- Témoins : image moyenne de chaque chiffre (centroïde, N premiers exemples, une valeur par N) et
  C (même architecture 784 → 32 → 32 → 10 entraînée, 100 époques, graines 0 à 2).
- Hypothèse scellée : « l'écriture cale sur le perceptif » si la moyenne d'A-programme avec
  exemples est inférieure au centroïde à N = 64 moins 5 points.

## Résultats

Tableau complet : `docs/mesures/lot2.md` et `lot2.json`.

| Méthode (Sonnet 5.5, 3 essais) | Exemples | Passes | Gelées | Exactitude (moy. ± é.-t.) | Par essai | Prévu (protocole) |
|---|---|---|---|---|---|---|
| A-programme 10⁴ | 100 images | 20 | 3/3 | 36,6 ± 9,9 | 36,7 ; 26,7 ; 46,4 | 55 |
| A-programme 10⁴ | aucun | 0 | 3/3 | 41,1 ± 0,9 | 40,4 ; 42,0 ; 40,9 | 45 |
| A-littéral 10⁴ | 100 images | 20 | 2/3 | 11,0 ± 10,8 | 0 ; 11,3 ; 21,5 | 30 |
| B (règles en Python) | 100 images | 20 | 3/3 | 54,7 ± 3,3 | 55,3 ; 57,6 ; 51,1 | 60 |

| Témoin | N = 64 | 256 | 1 024 | 8 192 | 60 000 |
|---|---|---|---|---|---|
| Image moyenne (centroïde) | 70,3 | 78,8 | 79,8 | 82,0 | 82,0 (Goworek : 82,0) |
| C, même réseau entraîné (moy. de 3 graines) | 68,4 | 82,1 | 88,4 | 93,3 | 96,2 (Goworek : 96,7) |

Coût : 0 $ facturé, 1,66 $ d'équivalent API pour les 12 séances.

**Hypothèse scellée** : A-programme avec exemples, 36,6 % < 70,3 − 5 = 65,3 %. **Confirmée** :
écrire un réseau de vision fait moins bien que l'image moyenne calculée sur 64 exemples
étiquetés, et que le même réseau entraîné sur 64 images (68,4 %).

## Lecture

1. **Nous retrouvons l'ordre de grandeur de Goworek.** Sans exemple et sans passe, Sonnet écrit
   des réseaux à 41,1 % (± 0,9), contre 49,6 % pour GPT-6 Astra. Les deux témoins reproduisent
   leurs chiffres (82,0 et 96,2 contre 82,0 et 96,7 %).
2. **Les images et les passes n'aident pas.** Avec 100 images et 20 passes, A-programme fait
   moins bien en moyenne (36,6 %) et varie beaucoup plus (26,7 à 46,4 %). Un seul essai sur neuf
   avec exemples a appelé `show_examples` (A-programme t3, le meilleur à 46,4 %, avec 6 passes) ;
   les autres ont écrit leurs gabarits de chiffres de mémoire, sans regarder les images. Les
   passes ne renvoient que des prédictions sur des exemples non annotés : elles ne disent pas si
   le réseau a raison, ce qui limite leur usage sur une tâche sans règle vérifiable à l'œil.
3. **B fait mieux que A, mais reste sous le centroïde.** Des règles écrites en Python (54,7 %)
   battent les réseaux écrits de 14 à 18 points, sans approcher l'image moyenne (70 à 82 %). Sur
   la tâche juridique S, B atteignait 99 % : l'écart entre tâches symboliques et perceptives
   touche les deux méthodes.
4. **A-littéral reste près du hasard (10 %).** Écrire 10⁴ nombres un par un, sous les limites de
   taille des littéraux, ne permet pas de construire des gabarits de chiffres.
5. **Prédictions** : l'expérimentateur a surestimé toutes les cases (erreur absolue moyenne
   11,7 points) ; l'agent se trompe un peu moins (9,6 points), en sous-estimant A sans exemple et
   B.

## Réserves

- Un seul modèle, 3 essais par case ; l'écart entre « avec » et « sans exemples » (−4,5 points)
  est dans la dispersion des essais avec exemples.
- Les réseaux écrits ne suivent pas tous l'architecture de Goworek : la taille visée (10⁴) laisse
  l'agent choisir dans la fenêtre (9 550 à 15 910 paramètres en moyenne selon la case).
- Le modèle n'a regardé les images qu'une fois : la condition « avec images » mesure surtout ce
  que l'agent choisit de faire quand on les lui offre.
- La publication des séances (`nnww publish 2`) attend la calibration du contrôle de recopie sur
  le vrai MNIST (story 4-2, section Revue).

## Suites possibles

- Imposer un premier appel à `show_examples`, pour mesurer l'effet des images quand elles sont
  vues.
- Donner quelques exemples étiquetés (10 par chiffre) : la comparaison au centroïde à N = 64
  deviendrait loyale.
