# Lot 5 : classement MinAtar de weight-space-bench, méthodes A et B (story 4-5)

Piste 4 de `docs/veille-concurrence-2026-12-20.md`. Le banc [weight-space-bench](https://github.com/eomcaleb/weight-space-bench)
(MIT) fait écrire à un modèle, en une réponse, sans outil ni exécution, tous les poids d'un réseau
600 → 32 → 32 → 6 qui joue à trois jeux MinAtar (Breakout, Seaquest, Asterix). Le score de chaque jeu
est normalisé (0 = réseau nul, 100 = PPO entraîné 500 M pas), puis on prend la médiane des trois
jeux. Classement publié le 2026-11-03 : Opus 5.5 48,5, Sonnet 5.5 23,2. Nous refaisons ces deux
lignes (méthode A) et ajoutons la méthode B : même prompt de jeu, mais le modèle écrit une
fonction Python `policy(obs) -> action` au lieu des poids.

## Protocole

- `config/lots/lot-5.toml`, commité avant tout appel payant (59a78d8), puis avenant 1 commité
  avant toute réponse de l'API Anthropic (4ed0878). Prédictions de l'expérimentateur seules : le
  prompt du banc ne peut pas en demander une au modèle sans changer A.
- Fourche publique [Aliquanto3/weight-space-bench](https://github.com/Aliquanto3/weight-space-bench),
  branche `feat/method-b`, commit `44ddc8f` (amont épinglé `7f209ce`). La méthode B y est revue en
  trois passes, le fournisseur Anthropic en deux :
  - politique sans état, exécutée dans un bac à sable sans clé API ni accès aux fichiers, au
    réseau ou aux processus ;
  - un pas fautif joue l'action du réseau nul de A ;
  - la tentative entière est nulle seulement si le code ne se charge pas ou dépasse 10 000 s de
    CPU.
  Le code MinAtar (GPL-3.0) reste dans la fourche ; ce dépôt ne reçoit que les scores.
- Avenant 1 : le crédit OpenRouter s'est épuisé après 12 réponses. Sur décision d'Anaël, les
  modèles Claude passent par l'API Anthropic en direct (`output_config.effort = high`, pensée
  adaptative, 64 000 jetons), et les 36 réponses sont refaites par cette voie pour un lot
  homogène. Les 12 réponses OpenRouter sont gardées à part : A Sonnet 9/9 donne 9,3, A Opus 3/9.
- Mêmes jeux, graines, 3 essais × 1 000 épisodes, coupure à 10 000 pas, normalisation et médiane
  que le banc. Une réponse tronquée au plafond de 64 k compte comme réseau ou politique nulle,
  sans rachat.

## Résultats

Tableaux complets : `docs/mesures/lot5-methode-a.csv` et `lot5-methode-b.csv`.

| Modèle (API Anthropic) | Méthode | Score | Breakout (brut, moy. de 3) | Seaquest | Asterix | Coût |
|---|---|---|---|---|---|---|
| Sonnet 5.5 | A (poids écrits) | **15,5** (prévu 20 ; publié 23,2) | 5,4 | 1,1 | 9,0 | 1,82 $ |
| Opus 5.5 | A (poids écrits) | **44,0** (prévu 40 ; publié 48,5) | 147,2 | 0,1 | 24,5 | 9,09 $ |
| Sonnet 5.5 | B (Python) | **48,6** (prévu 45) | 100,1 | 23,9 | 27,1 | 1,72 $ |
| Opus 5.5 | B (Python) | **104,5** (prévu 60) | 375,5 | 39,4 | 57,7 | 5,88 $ |
| PPO 500 M (référence) | | 100 | 25,3 | 88,9 | 55,2 | |

Coût : 18,50 $ par l'API Anthropic, plus 5,07 $ facturés sur OpenRouter avant l'avenant, soit
23,58 $ pour un plafond de 27 $.

**Hypothèse principale** (B ≥ A + 10 points pour chaque modèle) : **confirmée**, avec
+33,1 points pour Sonnet et +60,5 pour Opus. **Secondaire** (nos A à moins de 15 points du
classement publié) : **confirmée**, avec −7,7 pour Sonnet et −4,5 pour Opus.

## Lecture

1. **Écrire du code bat largement écrire des poids, comme sur la tâche juridique S.** Avec le même
   prompt et sans exécution, les politiques Python d'Opus dépassent PPO entraîné 500 M pas en
   médiane : 104,5 contre 100. Elles battent aussi GPT-6 Astra (96,3), le meilleur réseau du
   papier source, écrit en une réponse. Sonnet triple son score A (48,6 contre 15,5).
2. **L'écart se concentre sur Seaquest.** En poids écrits, les deux modèles restent au niveau du
   réseau nul (1 % de PPO). En Python, ils atteignent 27 % (Sonnet) et 44 % (Opus). Le jeu demande
   de gérer l'oxygène et de remonter à la surface, ce qui s'écrit facilement en quelques lignes
   de code et difficilement dans 20 000 poids.
3. **Opus en poids écrits est très inégal.** Un essai Breakout atteint 440,5, soit 17 fois PPO et
   un niveau proche de GPT-6.1 Sol (450 à 474). Mais 3 essais sur 9 s'arrêtent au plafond de
   64 000 jetons sans écrire de poids (2 sur 9 au classement publié). En Python, aucune réponse
   d'Opus n'est tronquée, et Opus utilise en moyenne 31,8 k jetons de sortie contre 49,5 k en
   poids écrits.
4. **Prédictions** : A est bien prévu (écart de 4 à 5 points) ; B d'Opus est très sous-estimé
   (60 prévu, 104,5 mesuré).
5. **Réplication** : nos scores A sont un peu sous le classement publié (−4,5 et −7,7 points), à
   l'intérieur de la variance entre essais. Les 9 réponses Sonnet par OpenRouter donnent 9,3 et
   celles par l'API Anthropic 15,5 : à 3 essais par jeu, la voie d'accès ne se distingue pas du
   hasard des essais.

## Réserves

- 3 essais par jeu et par modèle, un seul tirage du lot.
- B est écrit sans exécution, mais le modèle connaît les règles des jeux. La comparaison mesure
  l'écart entre deux langages de sortie, pas une capacité d'apprentissage.
- Le bac à sable de B n'arrête pas un exploit délibéré (numpy donne accès à la mémoire du
  processus) ; l'enfant ne détient aucun secret, et aucune réponse n'a tenté d'en sortir.
- Un essai Sonnet B (Breakout 1) échoue à chaque pas et compte comme politique nulle.
- Les politiques B ne sont pas comparées au classement publié, qui n'a pas de méthode B.
