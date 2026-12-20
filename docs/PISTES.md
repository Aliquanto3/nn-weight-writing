# Pistes envisagées

Idées notées le 2026-11-05, avant tout cadrage. Ce document sert de matière à l'atelier `bmad-forge-idea` : rien n'est encore décidé. Le lot 1 est livré (v0.1.0) ; la section suivante planifie la suite d'après la veille du 2026-12-20.

## Plan du 2026-12-20 : pistes de la veille

Source : [`veille-concurrence-2026-12-20.md`](veille-concurrence-2026-12-20.md), section « Pistes d'inspiration ». Plan validé par Anaël le 2026-12-20 et exécuté le même jour ; livré en v0.2.0 (bilan ci-dessous). Epic 4 du sprint status, une branche et une PR par piste. Les résultats gelés du lot 1 ne bougent pas : `nnww table --lot 1 --strict` doit redonner `docs/mesures/lot1.md` à l'identique après chaque fusion.

**Faits vérifiés à la source le 2026-12-20** (ils fixent la comparabilité) :
- Goworek et al. (§ 3.1) : **MNIST 28×28**, réseau 784 → 32 → 32 → 10 (~26,5 k paramètres), GPT-6 Astra, une seule réponse, sans outil ni image ; **49,6 %** en moyenne sur 3 essais (55,7 ; 47,2 ; 46,0), contre **82,0 %** pour la comparaison à l'image moyenne de chaque chiffre et 96,7 % pour le même réseau entraîné sur 60 000 images. Décompilation de Breakout (§ 2.1.1) : deux agents LLM traduisent les poids en Python sans rien exécuter ; équivalence vérifiée par l'accord sur 49 189 états (100 %).
- weight-space-bench : Breakout, Seaquest, Asterix ; une réponse par essai, **aucune exécution (0 passe)**, OpenRouter, effort `high`, 64 k jetons de sortie ; réseau 600 → 32 → 32 → 6 parti de zéro ; 3 essais × 1 000 épisodes ; score normalisé (0 = réseau nul, 100 = PPO 500 M pas), médiane des trois jeux. Opus 5.5 48,5 pour 8,32 $, Sonnet 5.5 23,2 pour 2,28 $. Code MIT, **MinAtar sous GPL-3.0**.
- Lot 1 : Sonnet a utilisé en moyenne 0,3 à 4 passes sur 20 ; facturé 1,73 $ sur 100 $.

**Mécanisme commun** (piste 1) : chaque nouveau lot a son fichier `config/lots/lot-N.toml`, commité avant la première séance : tâches, méthodes, modèles, tentatives, budget de passes, plafond facturé, seuils de décision et prédictions scellées. `config/protocol.toml` (empreinte du lot 1) reste intact. Numéros : lot 2 = MNIST recadré ; lot 4 = compléments juridiques (pistes 3, 5, 6) ; lot 5 = MinAtar ; le lot 3 conditionnel est inchangé.

| Story | Piste | Taille | Ce qu'elle livre | Fichiers touchés (principaux) | Facturé estimé | Équivalent API estimé |
|---|---|---|---|---|---|---|
| 4.1 | 1 — prédiction scellée | S | Champ `predicted_accuracy` obligatoire au gel, journalisé avant l'événement de gel (schéma de journal v2, v1 toujours lu) ; prédictions de l'expérimentateur par case dans `lot-N.toml` ; colonnes « prévu (agent) », « prévu (protocole) », « mesuré », écart dans `nnww table` | `session/tools.py`, `journal/schema.py`, `config.py`, `report/collect.py`, `report/table.py`, tests | 0 $ | 0 $ |
| 4.2 | 2 — lot 2 recadré | M (fiche) | Spec du lot 2 amendée ; tâche MNIST au harnais (exemples non annotés montrés en images), architecture de Goworek ; lignes de base : image moyenne par chiffre et C en courbe (64 à 60 000) ; séances Sonnet × 3 : A-programme, A-littéral, B, plus une condition « à la Goworek » (0 passe, sans exemple) ; rapport partiel du lot 2 | `tasks/mnist/`, `datasets/mnist.py`, `baselines/centroid.py`, `session/prompt.py`, `methodes-et-lots.md`, `SPEC.md`, `sprint-status.yaml`, `config/lots/lot-2.toml`, tests | 0 $ (abonnement) | 10 à 20 $ |
| 4.3 | 6 — budget de passes | S/M | Séances Sonnet sur S : A-programme 10⁵ et A-littéral 10⁴ à 0 et à un budget intermédiaire, 3 tentatives ; B à 0 passe ; les 20 passes du lot 1 servent de point haut sans être rejouées | `config/lots/lot-4.toml`, `session/service.py` (outil d'exécution absent à 0 passe), `docs/experiences/4-3-budget-passes.md` | 0 $ (12 $ en repli API) | ~12 $ |
| 4.4 | 3 — décompilation | M (fiche) | Un agent Sonnet traduit en Python les poids des 4 réseaux A-programme 10⁵ du lot 1 sur S (Sonnet × 3, Fable), sans voir leur script ni leurs règles déclarées ; une commande à part mesure l'accord programme / réseau (seuil d'exactitude de la traduction : 99 %), puis l'accord programme / règles B et la correspondance avec les règles déclarées | `decompile/` (nouveau module), `cli.py`, `report/`, `docs/experiences/4-4-decompilation.md`, tests | 0 $ | 4 à 8 $ |
| 4.5 | 4 — MinAtar | M (fiche, à risque : licence) | A : weight-space-bench tel quel, Sonnet et Opus ; B : politique en Python dans les mêmes conditions (une réponse, sans exécution, OpenRouter, effort `high`) ; score normalisé comparable au classement publié | hors du paquet Apache (voir décision 5), `config/lots/lot-5.toml`, `docs/experiences/4-5-minatar.md` | **~21 $** (plafond 27 $) | ~21 $ |
| 4.6 | 5 — méthode E | M (fiche) | Affinage par gradient des réseaux A du lot 1 sur S, contre la même architecture partie de poids aléatoires, N = 64, 256, 1 024, 8 192, 5 graines ; moyenne et fiabilité (part des graines sous un seuil fixé d'avance) | `baselines/finetune.py`, `scripts/methode_e.py`, `cli.py`, `config/train.toml` (section E, sans toucher C), tests | 0 $ (local) | 0 $ |

**Vagues** : V0 = 4.1 (le mécanisme `lot-N.toml` sert à tout le reste) ; V1 = 4.2 · 4.4 · 4.6 · 4.5 (fichiers disjoints) ; V2 = 4.3 (partage `session/service.py` avec 4.2). Chaque story suit dev-story → second-avis → reviewer ; 4.2, 4.4, 4.5 et 4.6 ont d'abord une fiche courte. Dans chaque branche, le commit du fichier de lot précède la première séance. Fin : rapport du lot 2 et des compléments, v0.2.0, tag annoté, release.

**Total estimé** : ~21 $ facturés (piste 4 seule), 47 à 61 $ d'équivalent API ; plafond du projet : 200 $, dont 1,73 $ dépensés.

### Bilan de l'epic 4 (2026-12-20, v0.2.0)

| Story | Piste | Lot(s) | Résultat clé | Compte rendu |
|---|---|---|---|---|
| 4.1 | 1 | tous | Prédictions scellées de l'agent (au gel) et de l'expérimentateur (dans `lot-N.toml`), comparées à la mesure dans `nnww table` | — |
| 4.2 | 2 | 2 | Réseaux écrits 36,6 à 41,1 % sur MNIST, sous le centroïde à 64 exemples (70,3 %) ; un seul essai sur neuf a regardé les images | `experiences/4-2-lot2-mnist.md` |
| 4.3 | 6 | 4 | A-programme 82,0 → 92,4 → 96,0 % à 0, 2, 20 passes | `experiences/4-3-budget-passes.md` |
| 4.4, 4.7 | 3 | 6, 8 | 0/4 décompilation exacte ; accord 91,7 % (avec description), 77,6 % (à l'aveugle) | `experiences/4-4-decompilation.md` |
| 4.5 | 4 | 5 | MinAtar : A 15,5 / 44,0 ; B 48,6 / 104,5 (Sonnet / Opus) ; 23,58 $ | `experiences/4-5-minatar.md` |
| 4.6 | 5 | 7, 9 | Départ écrit + 5 à 16 points sur l'aléatoire, mais l'affinage efface les réseaux écrits, à lr 0,01 comme à 0,001 | `experiences/4-6-methode-e.md` |

Dépense de l'epic : 23,58 $ (MinAtar : 18,50 $ par l'API Anthropic, 5,07 $ par OpenRouter) ; les autres lots passent par l'abonnement Claude Code (0 $ facturé).

**Pistes ouvertes par l'epic 4** :
- **Affinage qui garde les poids écrits** : SGD au lieu d'Adam, ou affinage des dernières couches seulement, pour tester l'explication du lot 9 (Adam déplace chaque poids d'un pas de taille lr, même à gradient minuscule).
- **MNIST avec images vues** : imposer un premier appel à `show_examples`, et donner quelques exemples étiquetés pour une comparaison loyale au centroïde.
- **MinAtar** : plus d'essais par jeu pour séparer l'effet de la voie d'accès (OpenRouter 9,3 contre API Anthropic 15,5 pour Sonnet A) de la variance ; méthode B avec passes d'exécution.
- **Étiquette de fin** : une séance A-littéral qui épuise ses tentatives de gel finit marquée `pass_budget` dans le journal, ce qui est trompeur (lot 4) ; à renommer.
- **Calibrer le contrôle de recopie de pixels** sur le vrai MNIST avant `nnww publish 2`.

## Question de recherche

Quand un LLM écrit directement tous les poids d'un réseau, sans gradient, sur quelles tâches cela vaut-il mieux qu'entraîner ce réseau ? Et jusqu'à quelle taille de modèle la méthode tient-elle ?

Hypothèse de travail : la méthode marche quand la tâche se réduit à des **règles que le LLM connaît déjà** (cohérence de dates, de formats, de numérotation). Elle cale sur les tâches **perceptives**, où le savoir n'est pas formulable en règles, et sur les réseaux trop grands pour être raisonnés neurone par neurone.

## Place parmi les autres projets

| | Ce qu'on modifie | Point de départ | Mode d'action | Dépôt |
|---|---|---|---|---|
| Steering | Les activations, à l'inférence | SLM pré-entraîné | Ajout d'un vecteur, réversible | [mood-steering-slm](https://github.com/Aliquanto3/mood-steering-slm) |
| Édition | Quelques tenseurs | SLM pré-entraîné | Le LLM découvre une direction et la retire | [slm-weight-editing](https://github.com/Aliquanto3/slm-weight-editing) |
| **Écriture** | Tous les poids | Rien | Le LLM traduit un savoir qu'il a déjà en poids | ce dépôt |
| Entraînement | Tous les poids | Initialisation aléatoire | Descente de gradient sur données annotées | ce dépôt (témoin) |

Différence de nature avec l'édition : en édition, le LLM *découvre* quelque chose dans un modèle qu'il ne connaît pas. En écriture, il *compile* ce qu'il sait.

## Méthodes à comparer sur chaque tâche

| Code | Méthode | Ce qu'elle teste |
|---|---|---|
| **A** | Le LLM écrit les poids (protocole Lauritzen et Nuss : description de la tâche, quelques exemples non annotés, aucun gradient) | La méthode étudiée |
| **B** | Le LLM écrit des règles en Python (regex, contrôle de dates), sans réseau | **Témoin décisif** : si B vaut A, le réseau n'est qu'un format de sortie exotique pour un programme à règles |
| **C** | Entraînement standard, en courbe sur N = 64, 256, 1 024, 8 192 exemples et plus | L'efficacité en données, et le point où l'entraînement rattrape A (convergence annoncée par Lauritzen) |
| **D** | Le LLM génère des données annotées, puis on entraîne dessus | Une autre façon de distiller le savoir du LLM, plus classique |
| **E** | Le LLM écrit une initialisation, puis on l'affine par gradient (KBANN revisité) | Le meilleur des deux, s'il existe |
| **F** (option) | C avec des entrées préparées (année, mois, jour extraits) | Vérifie si l'écart A − C vient de la représentation des entrées plutôt que de la méthode |

À chaque méthode, ses mesures :
- exactitude sur un jeu réservé, jamais lu par l'agent ;
- robustesse hors distribution : nouveaux types d'erreurs, autre juridiction, autre format ;
- coût : tokens, euros, minutes, énergie estimée ;
- lisibilité : quelle part des neurones correspond à une règle qu'on peut nommer ;
- variance : plusieurs tentatives par méthode et par modèle (Haiku, Sonnet, Opus, Fable).

## Tâches, par difficulté croissante

1. **Jouets à règles connues** : parité, comparaison de nombres, petit automate. On connaît la solution exacte, ce qui sert à valider le harnais.
2. **Tabulaire à règles** : un jeu public dont la règle de décision est connue ou presque.
3. **Références juridiques françaises** : reproduction de l'expérience de Nuss, puis version durcie (voir plus bas).
4. **Tâche perceptive** : chiffres manuscrits ou une petite classification de textes sans règle évidente. C'est là que la méthode devrait montrer ses limites.
5. **Taille croissante** : même tâche avec 10⁴, 10⁵, 10⁶, 10⁷ paramètres, pour voir où l'écriture cesse d'être faisable ou rentable.

### Ajouts du 2026-11-14, d'après le billet du MIT (à exploiter)

Source : expériences MinAtar et Go 9×9 de « Sparks of Weight-Space Programming », relevées dans [`SOURCES.md`](SOURCES.md), section 1. Rien n'est décidé.

- **Tâche de contrôle** : une politique MinAtar écrite de zéro (Breakout, Seaquest, Asterix). Ce n'est ni une tâche à règles textuelles ni une tâche perceptive : le LLM connaît les règles du jeu, mais pas la politique. Le billet y publie un succès net (Breakout) et un échec (Seaquest), ce qui en fait un bon test de l'hypothèse de travail.
- **Axe « budget de passes »** : mesurer la méthode A à 0, 10, 25 et 50 passes du harnais, comme le billet. Le résultat à 0 passe isole ce que le LLM sait déjà ; l'écart avec 50 passes mesure ce que l'essai-erreur ajoute.
- **Taille** : le réseau de Go compte 1,48 M de poids, au-delà de la borne de 10⁶ prévue ici pour le CPU. À regarder avant de fixer l'échelle de la tâche 5.
- **Témoins à ajouter là où le billet n'en a pas** : la méthode B (règles codées par le LLM, ici une politique en Python) et une ligne de base entraînée à budget comparable, puisque les auteurs disent que leurs comparaisons à PPO ne sont pas équitables.

## Durcir l'expérience juridique

- **Casser la circularité** : de vraies références tirées de Judilibre ; de fausses références tirées de vraies hallucinations de SLM (via slm-quality-bench), et pas d'un générateur qui suit les 15 types d'erreurs connus du détecteur.
- **Types d'erreurs tenus à l'écart** : certains types n'apparaissent qu'à l'évaluation, pour mesurer la généralisation.
- **Existence contre cohérence** : la méthode ne peut vérifier que la cohérence. Quantifier la part des fausses références *cohérentes* (bon format, dates plausibles, mais décision inexistante) qu'aucun réseau sans base de données ne détectera.

## Remonter vers les modèles de langage

On ne peut pas écrire à la main le savoir linguistique d'un SLM : la piste « from scratch » s'arrête bien avant. Les pistes qui peuvent passer à l'échelle sont hybrides :

- **Greffe d'un circuit écrit** : le LLM écrit une tête d'attention ou un bloc MLP qui applique une règle (par exemple « la date du pourvoi précède celle de la décision »), puis on le greffe dans un SLM existant (Granite 4.0 350M, Qwen3.5-0.8B). On rejoint alors slm-weight-editing, dont on peut réutiliser le harnais et le protocole (budget de passes, jeux réservés, diff vérifiable).
- **Petit transformer écrit, à la Tracr** : le LLM écrit un transformer de quelques couches sur une tâche algorithmique (tri, comptage, parenthèses). On compare au compilateur Tracr et à un entraînement.
- **Tête de classification écrite au-dessus d'un encodeur gelé** : le LLM écrit seulement la dernière couche, à partir des activations d'un petit encodeur. Le savoir linguistique vient de l'encodeur, les règles du LLM.

## Protocole (à reprendre de slm-weight-editing)

- L'agent qui écrit les poids n'exécute le réseau qu'à travers le harnais, qui compte et journalise chaque passe, dans un budget fixé avant la séance.
- Aucun gradient, aucune perte calculée par l'agent pour la méthode A.
- Les jeux d'évaluation restent hors de portée de l'agent ; l'évaluation tourne après le gel des poids, par une commande à part.
- Chaque réseau écrit est publié avec le journal de sa séance et l'empreinte sha256 de ses poids.

## Contraintes pratiques

- Réseaux de 10⁴ à 10⁶ paramètres : tout tourne sur CPU, aussi sur le portable pro. Pas besoin d'Ollama ni de GPU avant la greffe dans un SLM.
- Le coût vient des séances d'écriture (longues réflexions sur Opus ou Fable). Fixer un budget dès le cadrage, par exemple 3 tentatives par tâche et par modèle.
- Questions à trancher : PyTorch ou NumPy seul pour les petits réseaux ; écriture par l'agent dans Claude Code ou par l'API dans un harnais scripté (plus reproductible, coût mesuré plus précisément).

## Questions ouvertes pour l'atelier

1. Le livrable principal est-il un **banc comparatif** (méthodes × tâches × tailles) ou une **reproduction critique** de l'expérience juridique ?
2. Faut-il viser la publication d'un billet ou d'un rapport, comme pour slm-weight-editing ?
3. Jusqu'où aller vers les SLM dans ce dépôt, et à partir de quand la greffe de circuits relève-t-elle de slm-weight-editing ?
4. Quel budget total en tokens accepter pour les séances d'écriture ?
