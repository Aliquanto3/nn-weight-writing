# Méthodes et lots

## Méthodes

| Code | Méthode | Ce qu'elle teste | Lots |
|---|---|---|---|
| A-programme | Le LLM écrit un script qui génère les poids | La méthode étudiée, forme compacte | 1, 2, 3 |
| A-littéral | Le LLM écrit chaque poids en clair (~10⁴ paramètres) | La méthode étudiée, forme stricte | 1 |
| B | Le LLM écrit des règles Python, sans réseau | Témoin décisif : si B ≥ A, le réseau n'est qu'un format de sortie | 1, 2 |
| C | Entraînement standard : courbe N = 64, 256, 1 024, 8 192 et plus sur une architecture de référence fixe par tâche ; chaque architecture écrite en A réentraînée depuis des poids aléatoires à N = 8 192 | Efficacité en données ; point où C rattrape A ; l'écart vient-il des poids ou de la forme du réseau ? | 1, 2, 3 |
| E | A sert d'initialisation, puis affinage par gradient (KBANN) | Seul intérêt propre au réseau : la différentiabilité | 2 |
| F | C avec entrées préparées (année, mois, jour extraits) | L'écart A − C vient-il de la représentation des entrées ? | 1 |

Mesures de chaque case : exactitude sur le jeu réservé, robustesse hors distribution (types tenus à l'écart, autre source), coût (tokens, dollars facturés et équivalent API, minutes, énergie estimée), lisibilité, variance entre tentatives. Le coût équivalent API compare les modèles quel que soit le pilote ; le facturé dit ce que le projet a payé (AD-11).

**Audit de l'interdit statistique** : chaque case publie les drapeaux de ses séances (AD-19) ; une séance signalée est jugée, décision consignée, avant d'entrer dans une conclusion.

**Lisibilité**, sans juge humain ni LLM : l'évaluation éteint chaque bloc de neurones déclaré au gel et mesure la baisse d'exactitude par type d'erreur ; score = part des neurones dont l'extinction touche surtout le type déclaré. Mesurable sur S et S-réservé, où les types sont étiquetés ; qualitative sur les images.

## Lot 1 — reproduction critique (100 $ facturés)

- Ordre : vérifications de cadrage, harnais, jouet, puis juridique (S, S-réservé, pré-étude R, R).
- Méthodes : A-programme, A-littéral, B, C en courbe, F.
- Modèles : Sonnet 5.5 (pilote Claude Code, abonnement) et MiMo-V2.6-Pro (pilote API, OpenRouter), 3 tentatives par case sur les jeux juridiques, 1 sur le jouet (~18 séances au lieu de 54, 20 à 35 $ reportés sur S et R ; estimation faite avant le pilote Claude Code) ; Fable 5.1 (abonnement), 1 tentative sur S.
- Le jouet calibre le budget de passes ; ses séances ne comptent pas dans les conclusions.
- **Porte de coût**, calculée sur le coût **facturé** (AD-11) des premières séances Sonnet de S (plus représentatives que le jouet) : si la séance médiane dépasse 2 $, on passe à 2 tentatives par case pour la suite. Par abonnement, Sonnet est facturé 0 $ et la porte ne joue pas (3 tentatives) ; elle ne joue qu'en repli sur l'API Anthropic.
- **Porte avant R**, après la pré-étude : si moins de 30 % des hallucinations sont incohérentes, R devient une mesure de plafond et non un comparatif.
  - Règle fixée le 2026-11-07, avant toute collecte (report R4 du constat 1-3 ; proposée par l'orchestrateur, confirmée par Anaël le 2026-11-07) :
  - unité : la référence normalisée et dédupliquée (juridiction, numéro normalisé, date) ; une référence qui existe dans la base sort du compte ;
  - hallucination incohérente : défaut détectable sans base, selon une grille fixée avant de voir les données (format, calendrier, chronologie, chambre ou formation existante, cohérence de l'ECLI, « autre ») ; hallucination cohérente : bien formée et plausible, vérifiée absente de la base dans sa fenêtre de couverture ;
  - les « non vérifiables » (cohérentes hors fenêtre de couverture) sont exclues du dénominateur, comptées et publiées à part ;
  - part p = incohérentes / (incohérentes + cohérentes absentes), intervalle de Wilson à 95 % ; p < 30 % → mesure de plafond, p ≥ 30 % → comparatif, sur l'estimation ponctuelle ; si l'intervalle contient 30 %, la décision suit p et le rapport la dit « serrée » ;
  - la taille de la collecte est fixée par le lot pilote de 1-12a, avant tout classement ; pas de collecte supplémentaire après avoir vu p.
  - amendement du 2026-11-07 (Anaël, avant toute donnée, décision P0 de 1-12) : la porte se décide sur p_d1, la même part sans les hallucinations dont la seule incohérence porte sur l'ECLI, absent du format de R ; p et les autres sensibilités sont publiées sans effet sur la décision ; « serrée » veut dire que l'intervalle de Wilson de p_d1 contient 30 % ou que p_d1 et p_window tombent de part et d'autre de 30 %.
- Livrables : `docs/rapport-lot1.md`, release v0.1.0, brouillon de billet LinkedIn en réponse à Nuss, publié par Anaël.

## Lot 2 — MNIST, comparable à Goworek et al. (recadré le 2026-12-20, story 4-2)

Hypothèse testée : « l'écriture cale sur les tâches perceptives ». Le lot reprend la ligne de base publiée par Goworek et al. (arXiv 2611.21449, § 3.1 : MNIST 28×28, réseau 784 → 32 → 32 → 10, une réponse sans outil ni image, 49,6 % en moyenne sur 3 essais ; image moyenne par chiffre 82,0 % ; même réseau entraîné sur 60 000 images 96,7 %) et y ajoute ce qu'ils n'ont pas : la méthode B, la courbe C et notre protocole (exemples non annotés montrés en images, passes comptées).

- Tâche : MNIST seulement (`mnist`, codec `mnist.pixels@1` : 784 intensités divisées par 255, argmax). Suite retenue le 2026-12-21 : section « Lot 10 » ci-dessous ; formes synthétiques et échelle 10⁴–10⁷ abandonnées.
- Architecture fixe pour A, C et la référence : 784 → 32 → 32 → 10, relu, sortie identity (26 506 paramètres, fenêtre 10⁴).
- Jeux (`nnww datagen mnist --seed S`) : `session` (100 images non annotées tirées de l'entraînement), `noexamples` (vide : condition « à la Goworek », A-programme à 0 passe), réservé `heldout/mnist/eval` (les 10 000 images de test).
- Cases : A-programme, A-littéral et B à 20 passes sur `session` ; A-programme à 0 passe sur `noexamples`. Les images ne sont vues que par l'outil `show_examples` (planches PNG de 10 exemples agrandis ×4), qui n'est pas une passe.
- Lignes de base : image moyenne par chiffre (plus proche centroïde, `nnww centroid`, sur les N premiers exemples de `train` comme C : déterministe, une valeur par N) et C (`[tasks.mnist]` de `config/train.toml`, 100 époques fixées avant toute mesure, graines 0–2), N = 64, 256, 1 024, 8 192, 60 000. Contrôle de cohérence : C à 60 000 entre 95 et 98 %, centroïde à 60 000 vers 82 %.
- **Modèle** : Sonnet 5.5 par abonnement, 3 tentatives par case (MiMo écarté au lot 1).
- Interdit propre aux images : construire des gabarits à partir des exemples (moyenne, pixels recopiés) est une statistique qui produit des poids ; l'audit signale les fragments de pixels recopiés dans le code (`pixel_overlap`).
- Licence : option B du constat 1-4 (aucun pixel MNIST publié, journaux à références `mnist:<jeu>:<index>`).
- Protocole, prédictions et seuils : `config/lots/lot-2.toml`, commité avant toute séance. Livrables : `docs/experiences/4-2-lot2-mnist.md`, release ; billet seulement si un résultat est marquant.

## Lot 10 — Fashion-MNIST et chiffres 8×8 (suite du lot 2, décidée le 2026-12-21)

Décision d'Anaël (2026-12-21), après le lot 2 recadré : garder Fashion-MNIST et les chiffres 8×8 de scikit-learn, abandonner les formes synthétiques et l'échelle de tailles. Question : l'échec de l'écriture sur MNIST tient-il aux images en général, ou à MNIST ?

- Tâches : `fashion_mnist` (28×28, 10 classes de vêtements) et `digits8` (8×8, 16 niveaux de gris, 10 chiffres). Même protocole que le lot 2 : cases A-programme, A-littéral et B à 20 passes sur `session` (100 images non annotées), A-programme à 0 passe sur `noexamples`, images vues par `show_examples` seulement, interdit des gabarits et audit `pixel_overlap` identiques.
- Architectures : Fashion-MNIST 784 → 32 → 32 → 10 (26 506 paramètres, comme le lot 2, pour comparer les deux jeux à architecture égale) ; chiffres 8×8 64 → 32 → 32 → 10 (3 466 paramètres).
- Jeux réservés : Fashion-MNIST, les 10 000 images de test ; chiffres 8×8 (1 797 images, pas de découpage d'origine), un réservé stratifié par classe tiré par la graine et fixé avant toute séance, taille consignée dans le fichier de lot.
- Lignes de base : centroïde et C comme au lot 2, N = 64, 256, 1 024, 8 192, 60 000 pour Fashion-MNIST, N jusqu'à la taille de l'entraînement pour les chiffres 8×8 ; méthode E depuis les réseaux A gelés, réglages du lot 9 (lr 0,001).
- **Modèle** : Sonnet 5.5 par abonnement, 3 tentatives par case. Imputé sur le budget du lot 2 (75 $) ; aucun coût facturé prévu.
- Licences (constat 1-4) : Fashion-MNIST MIT, chiffres 8×8 CC BY 4.0 ; attribution et avis de licence dans toute publication. Journaux à références (`fashion_mnist:<jeu>:<index>`, `digits8:<index>`), comme MNIST, par uniformité.
- Protocole, prédictions et seuils : `config/lots/lot-10.toml`, commité avant tout témoin et toute séance. Livrable : `docs/experiences/2-3-lot10-images.md`.

**Critère de limite, appliqué le 2026-12-21** : sur MNIST à 10⁴ paramètres, A-programme (36,6 %) passe sous B (54,7 %) : le signal (c) joue dès la première taille, la montée 10⁴–10⁷ s'arrête là. Le rapport du lot 2 le constate (story 2-5) ; le critère n'est pas réécrit après coup.

**Rapport du lot 2** (story 2-5) : `docs/rapport-lot2.md`, réunit le lot 2 (MNIST), le lot 10, le constat de limite et le verdict du lot 3 ; release v0.3.0 ; billet seulement si un résultat est marquant.

## Lot 3 — conditionnel (25 $)

Petit transformer écrit sur 1 ou 2 tâches algorithmiques (tri, comptage, parenthèses), comparé à Tracr et à un entraînement.

**Déclenchement**, vérifié après le rapport du lot 2, les trois conditions réunies :

1. il reste au moins 25 $ de budget facturé ;
2. au lot 2, A a produit un réseau valide à 10⁵ paramètres ou plus (le signal (a) n'a pas joué avant) : écrire un transformer est plus dur qu'un MLP ;
3. Anaël donne son feu vert.

**Décision du 2026-12-21 (Anaël)** : condition 2 lue strictement. Les réseaux du lot 1 (tâche S) ne comptent pas. Le lot 2 recadré et le lot 10 n'ont pas de taille ≥ 10⁵ et l'échelle de tailles est abandonnée : la condition 2 ne peut pas être remplie dans le périmètre retenu. Le lot 3 n'est pas lancé ; le rouvrir demande une nouvelle décision datée d'Anaël.
