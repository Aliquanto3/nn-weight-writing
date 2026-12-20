# Run autonome — pistes de la veille (epic 4)

Fichier d'état de l'orchestrateur, à relire en premier après chaque `/clear`. Lu par `/agent-cost-kit:avancement-run`. Plan validé par Anaël le 2026-12-20 : `docs/PISTES.md`, section « Plan du 2026-12-20 » (branche `feat/4-1-prediction-scellee` jusqu'à sa fusion). Run du lot 1 : `archive/run-autonome-lot1.md`.

## Périmètre

| Périmètre | Epics | Note |
|---|---|---|
| Dans le run | Epics 4 à 4 | Pistes 1 à 6 de `docs/veille-concurrence-2026-12-20.md` ; 4.2 recadre le lot 2 (epic 2 réduit à MNIST) |
| Hors run | Epics 2 à 3 | Reste du lot 2 (Fashion-MNIST, formes, échelle 10⁴–10⁷) et lot 3 conditionnel |

Au plus 3 stories en développement à la fois, chacune dans son worktree (`.claude/worktrees/<story>`).

## Sprint 4 — pistes de la veille

| Vague | Stories en parallèle | Après |
|---|---|---|
| V0 | 4.1 ★ | — |
| V1 | 4.2 · 4.4 · 4.6 | 4.2 ← 4.1 ; 4.4 ← 4.1 ; 4.6 ← 4.1 |
| V2 | 4.3 · 4.5 | 4.3 ← 4.1 ; 4.5 ← 4.1 |

Correspondance : 4.1 = piste 1 (prédiction scellée), 4.2 = piste 2 (lot 2 MNIST), 4.3 = piste 6 (budget de passes), 4.4 = piste 3 (décompilation), 4.5 = piste 4 (MinAtar), 4.6 = piste 5 (méthode E).

## Décisions validées par Anaël (2026-12-20)

1. Prédiction : l'agent au gel (journal) et l'expérimentateur par case dans `config/lots/lot-N.toml`, commité avant la première séance.
2. Lot 2 réduit à MNIST comparable à Goworek (784 → 32 → 32 → 10, image moyenne par chiffre, C en courbe, A-programme, A-littéral, B, condition « à la Goworek » à 0 passe), Sonnet × 3.
3. Budget de passes 0 / 2 / 20 (20 = lot 1, non rejoué).
4. Décompilation par Sonnet des 4 réseaux A-programme 10⁵ du lot 1 sur S, depuis les poids seuls ; traduction exacte si accord ≥ 99 %.
5. MinAtar : weight-space-bench tel quel (Sonnet, Opus) et B dans les mêmes conditions, ~21 $ facturés (plafond 27 $) ; adaptateur B dans une fourche de weight-space-bench (MIT + MinAtar GPL), ce dépôt n'a que protocole et résultats ; arrêt avant toute dépense OpenRouter. Amender la non-cible « Opus » de la spec.
6. Méthode E : réseaux A du lot 1 sur S, N = 64, 256, 1 024, 8 192, 5 graines ; échec = exactitude réservée finale < 90 %.

## Contrats partagés (fixés par l'orchestrateur, 2026-12-20)

- `config/lots/lot-N.toml` : `[lot]` (`id`, `title`, `cap_usd`), `[[case]]` (`id`, `task`, `dataset`, `method`, `model`, `size` optionnel, `attempts`, `pass_budget` ≥ 0 optionnel, `predicted_accuracy` en %), `[thresholds]` libre et documenté. Absent pour le lot 1 : comportement inchangé.
- `config/protocol.toml` : octets inchangés (empreinte des journaux du lot 1).
- Non-régression : `nnww table --lot 1 --strict` redonne `docs/mesures/lot1.md` à l'identique.
- Numéros de lot : 2 = MNIST ; 4 = compléments juridiques (4.3, 4.4, 4.6) ; 5 = MinAtar.

## Règles

- Chaîne par story : dev-story (Sonnet) → second-avis (Haiku) → reviewer (Opus) → intégration ; fiche courte avant le code pour 4.2, 4.4, 4.5, 4.6.
- Une branche et une PR par piste ; le commit du fichier de lot précède la première séance.
- Fichiers d'état (ce fichier, sprint status) : PR `chore/etat-run-lot4`, jamais dans une PR de story.
- CI de branche = suite complète et porte de fusion : `gh run watch <id> --interval 60`. En local : ruff et tests ciblés.
- Fusion par merge commit ; journaliser `fusion` après `MERGED` vérifié, puis `git log -1` sur `main`.
- Artefacts du lot 1 (poids gelés, données, réservés) : dans les worktrees `1-10s`, `1-13`, `1-14`, à ne pas supprimer.
- Heure du journal prise par `date`. `uv run python`, jamais `python` nu.
- Appels payants : seulement ceux de 4.5, après feu vert explicite d'Anaël au moment de la dépense.

## Journal

- 2026-12-20 17:18 · run · décision · plan validé par Anaël (6 recommandations) ; run-autonome du lot 1 archivé · —
