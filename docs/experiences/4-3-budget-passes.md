# Budget de passes 0 / 2 / 20 (lot 4, story 4-3)

Piste 6 de `docs/veille-concurrence-2026-12-20.md`. weight-space-bench fait écrire ses réseaux en
une seule réponse, sans exécution ; notre harnais en permet 20. Au lot 1, Sonnet n'en a utilisé
que 0,3 à 4 en moyenne. La question : combien vaut la possibilité d'exécuter son travail avant de
le geler ?

## Protocole

- `config/lots/lot-4.toml`, commité et poussé avant la première séance (6eba7b7) : tâche S
  (`legal_s`, jeu `session`, identique au lot 1, sha256 `bced19fb…`), Sonnet 5.5 par le pilote
  Claude Code (0 $ facturé), 3 essais par case, graines 0 à 2.
- Cases : A-programme 10⁵ à 0, 2 et 20 passes ; A-littéral 10⁴ à 0 et 2 passes ; B à 0 passe.
  A-programme à 20 passes est un témoin ajouté au plan validé : le prompt du lot 4 (prédiction
  scellée de la story 4-1) diffère de celui du lot 1, on ne compare donc pas directement au lot 1.
- Règle scellée : le budget compte si `moyenne(0) ≤ moyenne(20) − 5` et `max(0) < min(20)`.
- Exactitude principale sur `heldout/legal_s/eval` (4 000 exemples), après gel, par
  `nnww evaluate` ; une tentative non gelée ou invalide compte 0. Tableau complet :
  `docs/mesures/lot4.md` et `lot4.json`.
- Les séances arrêtées par les gardes du harnais (configuration Claude Code contaminée, connexion
  expirée, plantage au lancement) n'ont produit aucun appel d'outil et ont été rejouées ; elles
  sont journalisées en erreur à 0 $ (PR 38, 39, 40).

## Résultats

| Case | Passes permises | Gelées | Exactitude (moy. ± é.-t.) | Par essai | Passes utilisées | Prévu (protocole) | Prévu (agent, moy.) |
|---|---|---|---|---|---|---|---|
| A-programme 10⁵ | 0 | 3/3 | 82,0 ± 15,3 | 93,2 ; 64,5 ; 88,3 | 0 ; 0 ; 0 | 85 | 68,7 |
| A-programme 10⁵ | 2 | 3/3 | 92,4 ± 3,1 | 93,2 ; 95,0 ; 89,0 | 1 ; 1 ; 1 | 90 | 80,0 |
| A-programme 10⁵ | 20 | 3/3 | 96,0 ± 0,0 | 96,0 ; 96,0 ; 96,0 | 2 ; 1 ; 1 | 90 | 75,7 |
| A-littéral 10⁴ | 0 | 2/3 | 34,0 ± 29,5 | 0 ; 50,0 ; 52,1 | 0 | 55 | 51,7 |
| A-littéral 10⁴ | 2 | 1/3 | 19,0 ± 32,9 | 56,9 ; 0 ; 0 | 1 ; 0 ; 0 | 58 | 54,7 |
| B | 0 | 3/3 (1 invalide) | 66,0 ± 57,1 | 98,4 ; 99,5 ; 0 | 0 | 98 | 85,0 |

Coût : 0 $ facturé, 11,22 $ d'équivalent API pour l'ensemble des séances du lot.

**Règle scellée, A-programme** : moyenne à 0 passe 82,0 ≤ 96,0 − 5 = 91,0, et meilleur essai à 0
passe (93,2) < pire essai à 20 passes (96,0). **Le budget de passes compte**, selon la règle
pré-enregistrée.

## Lecture

1. **Une seule passe suffit à A-programme.** Avec 2 ou 20 passes permises, Sonnet n'en utilise
   qu'une ou deux, et la moyenne passe de 82,0 à 92,4 puis 96,0 %. L'effet tient surtout à la
   dispersion : sans exécution, un essai sur trois tombe à 64,5 % ; avec une passe, aucun essai
   ne descend sous 89 %. C'est la fiabilité, plus que la moyenne, que la passe achète.
2. **B sans passe plante une fois sur trois.** Deux programmes de règles atteignent 98,4 et
   99,5 % (comme au lot 1, 99,1 %), le troisième lève une erreur sur au moins un exemple du jeu
   réservé : non testé, il est invalide et compte 0.
3. **A-littéral échoue surtout par le format, pas par le budget.** Quatre essais sur six sont
   gelés ou non selon que l'agent réussit à faire accepter son manifeste, ses blocs et ses poids
   avant d'épuiser ses 3 tentatives de gel (refus `invalid_manifest`, `invalid_blocks`,
   `invalid_weights`, puis `freeze_attempts_exhausted`). Ces refus ne coûtent pas de passe ;
   le budget de passes n'y change rien. Les essais gelés restent vers 50 à 57 %, comme au lot 1
   (60,2 %). Le harnais nomme ces fins `pass_budget` alors que l'agent a rendu la main sans geler :
   libellé à corriger, sans effet sur la mesure.
4. **Prédictions** : l'agent sous-estime A-programme (68,7 à 80,0 % prévus, 82 à 96 % mesurés) ;
   l'expérimentateur a surestimé A-littéral et B à 0 passe. Erreur absolue moyenne : protocole
   17,2 points, agent 10,4 points (6 cases).

## Réserves

- 3 essais par case ; les écarts-types sont larges, sauf A-programme à 20 passes.
- Le témoin A-programme à 20 passes (96,0 %) dépasse le lot 1 (91,2 % en moyenne sur les mêmes
  conditions) : le prompt du lot 4 a changé (prédiction scellée) et la comparaison au lot 1 n'est
  qu'indicative, d'où le témoin interne.
- B et A-littéral n'ont été mesurés qu'à 0 et 2 passes, contre leurs valeurs du lot 1 à 20 passes.

## Pour weight-space-bench (piste 4)

Les écrits « en une réponse » de weight-space-bench correspondent à notre budget 0. Sur la tâche
S, ce régime coûte 14 points de moyenne à A-programme et rend un essai sur trois inutilisable,
pour A-programme comme pour B. Un classement sans exécution mesure donc autant la fiabilité du
premier jet que la capacité à écrire des poids.
