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
- 2026-12-20 17:41 · 4.1 · dev · fini (Opus) ; suite complète verte · 2997ba8
- 2026-12-20 17:41 · 4.1 · décision · non-régression vérifiée sur les vrais artefacts (C:/Users/Utilisateur/nnww-artefacts) : lot1.md et lot1.json identiques octet pour octet · 2997ba8
- 2026-12-20 17:41 · 4.1 · second-avis · 0 high, 6 medium, 2 low ; arbitrages techniques de l'orchestrateur transmis au reviewer · —
- 2026-12-20 17:41 · 4.1 · review · lancé (Opus) · —
- 2026-12-20 17:41 · run · attente humaine · licence MNIST (options B/C/D, recommandation B) demandée à Anaël, bloque 4.2 · —
- 2026-12-20 17:54 · run · décision · licence MNIST : option B retenue par Anaël (aucune image publiée, références dans les journaux) ; 4.2 débloquée · —
- 2026-12-20 18:09 · 4.1 · review · passe 1 : 7 Important corrigés (dont prompt à 0 passe), 2 tests de délai en échec local préexistants (aussi sur main) · 4799c2b
- 2026-12-20 18:09 · 4.1 · review · passe 2 lancée (commit de correction seul) ; PR 37 ouverte, CI en cours · 4799c2b
- 2026-12-20 18:16 · 4.1 · review · passe 2 : 0 Important ; CI verte trois OS sur 4799c2b · 818f5e7
- 2026-12-20 18:16 · 4.1 · fusion · PR 37 MERGED (merge commit) · bd68c72
- 2026-12-20 18:16 · 4.2 · dev · lancé (Opus, multi-couches) · —
- 2026-12-20 18:16 · 4.4 · dev · lancé (Sonnet) · —
- 2026-12-20 18:16 · 4.6 · dev · lancé (Sonnet) · —
- 2026-12-20 18:19 · run · décision · numéros de lot par piste pour éviter un fichier partagé : 4 = budget de passes (4.3), 6 = décompilation (4.4), 7 = méthode E (4.6), 2 = MNIST, 5 = MinAtar ; envoyé aux agents 4.4 et 4.6 · —
- 2026-12-20 18:19 · 4.3 · décision · témoin A-programme à 20 passes ajouté au lot 4 (prompt du lot 4 avec prédiction ≠ lot 1) ; A-littéral et B à 20 : lot 1, avec réserve · 6eba7b7
- 2026-12-20 18:19 · 4.3 · dev · protocole lot-4.toml commité et poussé avant toute séance ; données S identiques au lot 1 (bced19f…) ; 18 séances Sonnet lancées en série · 6eba7b7
- 2026-12-20 18:26 · 4.3 · blocked · 1er essai : refus « contamination » (NNWW_CLAUDE_CWD_ROOT absent), corrigé ('C:\nnww-cwd' comme au lot 1) ; 2e essai : connexion de ~/.nnww/claude-config expirée (authentication_failed) ; séances en erreur à 0 $, rejouables · —
- 2026-12-20 18:26 · run · attente humaine · reconnexion de la configuration dédiée Claude Code demandée à Anaël · —
- 2026-12-20 18:34 · 4.3 · blocked · après reconnexion : 1 séance gelée (S-B-p0 t1), puis refus « configuration non dédiée » : skills/.trash créé par Claude Code 2.1.353 ; correctif fix/harnais-corbeille-skills (second avis lancé) · 3f16706
- 2026-12-20 18:43 · fix-trash · second-avis · 0 high ; 2 medium (nom seul admis, lien, contenu) corrigés : vrai dossier, entrées au nommage de Claude Code · 97e6dc0
- 2026-12-20 18:43 · fix-trash · fusion · PR 38 MERGED, CI verte trois OS ; main fusionnée dans exp/4-3-budget-passes (commit de protocole conservé) · 473490c
- 2026-12-20 18:43 · 4.3 · dev · séances relancées (S-B-p0 t1 déjà gelée) · dd26887
- 2026-12-20 18:45 · 4.3 · blocked · Claude Code 2.1.353 synchronise les plugins du compte claude.ai dans la configuration dédiée : séance S-B-p0 t2 arrêtée à l'init (« contamination : plugins tiers »), puis refus « plugins présent : .last_inuse_sweep » ; boucle arrêtée, recherche d'un réglage de désactivation · —
- 2026-12-20 18:45 · 4.4 · dev · fini (Sonnet), seuil decompile_exact_agreement en fraction dans [thresholds] de lot-6.toml ; second avis lancé · 7a4d334
- 2026-12-20 18:50 · fix-sync · dev · --settings (syncClaudeAiPlugins/Skills false) à chaque séance, plugins/.trash et .last_inuse_sweep admis ; PR 39, second avis et CI lancés · —
- 2026-12-20 18:50 · 4.4 · second-avis · 0 high, 3 medium (seuil surchargeable, source non pré-enregistrée, charge littérale), 3 low ; arbitrages transmis · 7a4d334
- 2026-12-20 18:50 · 4.4 · review · lancé (Opus), avec rebase sur main · —
- 2026-12-20 18:53 · fix-sync · second-avis · 2 medium (init absent non contrôlé, couverture), jonctions Windows : corrigés (init exigé avant le premier message, _linked = lien ou jonction) · —
- 2026-12-20 18:53 · 4.6 · dev · fini (Sonnet), lot 7, boucle estimée 2 à 4 h ; second avis lancé · 9af2f48
- 2026-12-20 18:57 · fix-sync · fusion · PR 39 MERGED, CI verte ; main fusionnée dans exp/4-3-budget-passes · —
- 2026-12-20 18:57 · 4.6 · second-avis · 1 medium (même sous-ensemble pour toutes les graines, contraire à la spec validée), 4 low ; review lancée (Opus) · 9af2f48
- 2026-12-20 18:57 · 4.3 · dev · séances relancées · —
- 2026-12-20 19:02 · 4.3 · blocked · séances arrêtées à l'init : « agents hors intégrés : web-fetch » ; init relevé avec les réglages du harnais : aucun outil, skill, commande ; plugins @builtin seulement ; agents intégrés claude-code-guide et web-fetch → PR 40 · —
- 2026-12-20 19:06 · fix-agents · fusion · PR 40 MERGED, second avis 0 medium, CI verte ; main fusionnée dans exp/4-3 ; séances relancées · —
- 2026-12-20 19:08 · 4.4 · review · passe 1 : 3 medium + 3 low corrigés ; rebasée sur main, PR 41 ouverte ; passe 2 lancée (vérification des corrections) · 2175637
- 2026-12-20 19:08 · 4.2 · dev · fini (Opus), centroïde 82,03 % à 60 000 (Goworek 82,0) ; second avis lancé · 0f692f0
- 2026-12-20 19:12 · 4.2 · second-avis · 2 high (code soumis publié dans le journal et frozen/, contraire à l'option B), 1 medium (audit pixels contournable), 3 low ; review lancée (Opus) avec arbitrages : aucun code publié pour une tâche d'images, poids contrôlés · 0f692f0
- 2026-12-20 19:12 · 4.6 · review · passe 1 : tirage par graine apparié, reprise, check-start (8/8 identiques au lot 1) ; PR 42 ; passe 2 lancée · 1500a57
- 2026-12-20 19:12 · 4.6 · décision · lot-7.toml (protocole, seuils, prédictions) commité avant la boucle · 9297ee2
- 2026-12-20 19:19 · 4.4 · review · passe 2 : 0 Important, test du refus de run_session ajouté ; CI verte · cdf657d
- 2026-12-20 19:19 · 4.4 · fusion · PR 41 MERGED · 69f5bb1
- 2026-12-20 19:19 · 4.4 · décision · lot-6.toml (4 sources A-programme 10^5, seuil 0,99, prédictions) commité avant les séances, branche exp/4-4-decompilation-lot6 · 0926fef
- 2026-12-20 19:19 · 4.4 · dev · 4 séances de décompilation lancées (Sonnet, Claude Code) · —
- 2026-12-20 19:21 · 4.4 · dev · lot 6 : 4/4 gelées, 0 passe utilisée, 0/4 traduction exacte (accord réseau 94,1 / 83,1 / 92,9 / 96,8 %) ; programmes à 99,2 / 96,9 / 99,8 / 98,4 % (mieux que les réseaux), accord avec les règles B 97,6 à 100 % : l'agent a réécrit la tâche d'après sa description sans lire les poids · —
- 2026-12-20 19:21 · 4.4 · attente humaine · variante « à l'aveugle » (sans description de tâche) à décider par Anaël · —
- 2026-12-20 19:23 · 4.7 · décision · Anaël : « Lancer l'aveugle » ; story 4.7 (champ de case blind, prompt sans description de tâche), lot 8 · —
- 2026-12-20 19:23 · 4.7 · dev · lancé (Sonnet) · —
- 2026-12-20 19:25 · 4.6 · review · passe 2 : 1 medium corrigé (test de config qui exigeait l'absence de fichier de lot, CI rouge), 1 low (reprise vérifie mode, N, graine) · 2c549d1
- 2026-12-20 19:25 · 4.6 · dev · boucle des 320 entraînements lancée (worktree 4-6, sorties sous 1-10s/runs/7) · 2c549d1
- 2026-12-20 19:29 · 4.6 · fusion · PR 42 MERGED (CI verte), boucle en cours · —
- 2026-12-20 19:36 · 4.7 · dev · fini (Sonnet), second avis lancé · 01e6918
- 2026-12-20 19:38 · 4.6 · CI · main verte après fusion de la PR 42 · 50d71c8
- 2026-12-20 19:38 · 4.7 · second-avis · 1 high (labels proposés = types d'erreur au lieu des classes du réseau), 1 medium (nom d'encodeur legal.* révèle la tâche), 2 low ; review lancée (Opus) · 01e6918
- 2026-12-20 19:46 · 4.2 · review · passe 1 : 3 Important corrigés (aucun code publié pour les images, labels B longs couverts, audit durci), PR 43 ; passe 2 lancée · c83b502
- 2026-12-20 19:46 · 4.2 · décision · poids du centroïde MNIST (moyennes de quelques images) non publiés, application de l'option B · —
- 2026-12-20 19:55 · 4.7 · review · passe 1 : labels = classes du réseau (real/fake), encodeur neutre (chars@1), texte commun aveugle ; passe 2 lancée · 5db9077
- 2026-12-20 19:55 · 4.7 · décision · en aveugle, la prédiction porte sur l'accord prévu avec le réseau (pas l'exactitude, étiquettes inconnues de l'agent) · —
- 2026-12-20 20:03 · 4.2 · review · passe 2 : centroïde MNIST retenu ; faux positifs du contrôle de recopie (44 → 5 séances du lot 1 sur images synthétiques) corrigés par 3 niveaux minimum ; contrôle Haiku du correctif lancé · 2508ca1
- 2026-12-20 20:03 · 4.7 · review · passe 2 : prédiction aveugle = accord prévu avec le réseau, prediction_target ; PR 44, CI en cours · 0c62623
- 2026-12-20 20:06 · 4.7 · fusion · PR 44 MERGED, CI verte · 621b08d
- 2026-12-20 20:06 · 4.7 · décision · lot-8.toml (aveugle, mêmes 4 sources, seuil 0,99, prédictions d'accord) commité avant les séances, branche exp/4-7-decompilation-aveugle-lot8 · 7d8499e
- 2026-12-20 20:06 · 4.7 · dev · 4 séances aveugles lancées · —
- 2026-12-20 20:07 · 4.2 · décision · contrôle Haiku de 2508ca1 : fenêtres à 2 niveaux non détectées, risque résiduel accepté (aucun code publié), calibration sur le vrai MNIST avant publication du lot 2 ; rebase sur main (4.7) délégué · 2508ca1
- 2026-12-20 20:10 · 4.4/4.7 · dev · lot 8 : 0/4 exacte, 0 passe, accord 72,7 à 84,3 % ; compte rendu lots 6 et 8, PR d'expérience ouverte · —
- 2026-12-20 20:21 · 4.3 · dev · en cours, plus bloquée depuis la fusion de la PR 40 (19:0x) : 14 séances gelées et 1 fin de budget sur 18, séance S-Alit-1e4-p2 t2 active · —
