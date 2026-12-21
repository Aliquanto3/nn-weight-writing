# Run autonome — suite du lot 2 (epic 2, lot 10)

Fichier d'état de l'orchestrateur, à relire en premier après chaque `/clear`. Lu par `/agent-cost-kit:avancement-run`. Périmètre décidé par Anaël le 2026-12-21 (section « Lot 10 » de `_bmad-output/specs/spec-nn-weight-writing/methodes-et-lots.md`). Runs précédents : `archive/run-autonome-lot1.md`, `archive/run-autonome-lot4.md`.

## Périmètre

| Périmètre | Epics | Note |
|---|---|---|
| Dans le run | Epics 2 à 2 | Fashion-MNIST et chiffres 8×8 (lot 10), rapport du lot 2 et v0.3.0 ; story 2-4 retirée |
| Hors run | Epics 3 à 3 | Lot 3 non lancé : condition 2 hors d'atteinte (décision du 2026-12-21) |

Au plus 2 stories en développement à la fois, chacune dans son worktree (`.claude/worktrees/<story>`).

## Sprint 5 — suite du lot 2

| Vague | Stories en parallèle | Après |
|---|---|---|
| V0 | 2.1 ★ | — |
| V1 | 2.2 · 2.3 | 2.2 ← 2.1 ; 2.3 ← 2.1 |
| V2 | 2.5 | 2.5 ← 2.2 ; 2.5 ← 2.3 |

## Décisions validées par Anaël (2026-12-21)

1. Epic 2 réduit à Fashion-MNIST et chiffres 8×8 (stories 2.1 à 2.3), protocole du lot 2 ; formes synthétiques abandonnées.
2. Échelle de tailles (2.4) retirée : le signal (c) du critère de limite a joué dès 10⁴ sur MNIST (A-programme 36,6 % < B 54,7 %) ; constaté dans le rapport 2.5, critère non réécrit.
3. Lot 3 non lancé : condition 2 lue strictement (réseau A valide ≥ 10⁵ au lot 2), hors d'atteinte dans ce périmètre ; le rouvrir demande une nouvelle décision.

## Contrats partagés (fixés par l'orchestrateur, 2026-12-21)

- Lot 10 : `config/lots/lot-10.toml`, contrat de l'epic 4 (`[lot]`, `[[case]]` avec `dataset`, `[thresholds]`), commité par 2.1 avant tout témoin et toute séance.
- Noms de tâche : `fashion_mnist`, `digits8` ; références de journal `fashion_mnist:<jeu>:<index>`, `digits8:<index>`.
- Non-régression : `nnww table --lot 1 --strict` et le lot 2 redonnent `docs/mesures/lot1.md` et `lot2.md` à l'identique ; `config/protocol.toml` inchangé.
- Version : v0.3.0 à la story 2.5.

## Règles

- Chaîne par story : dev-story (Sonnet) → second-avis (Haiku) → reviewer (Opus) → intégration ; 2.1 sur Opus (multi-couches, comme 4.2).
- Avant les séances 2.3 : vérifier la connexion de la configuration dédiée Claude Code (`~/.nnww/claude-config`, expirée pendant le run de l'epic 4).
- Fichiers d'état (ce fichier, sprint status) : PR `chore/etat-run-lot10`, jamais dans une PR de story.
- CI de branche = suite complète et porte de fusion : `gh run watch <id> --interval 60`. En local : ruff et tests ciblés.
- Fusion par merge commit ; journaliser `fusion` après `MERGED` vérifié, puis `git log -1` sur `main`.
- Artefacts des lots précédents : worktrees `1-10s`, `1-13`, `1-14` et `C:/Users/Utilisateur/nnww-artefacts`, à ne pas supprimer.
- Heure du journal prise par `date`. `uv run python`, jamais `python` nu.
- Aucun appel payant prévu (Sonnet par abonnement) ; tout appel facturé demande le feu vert d'Anaël.

## Journal

- 2026-12-21 09:06 · run · décision · périmètre validé par Anaël (1 A ; 2 ok ; 3 ok) ; run de l'epic 4 archivé · —
