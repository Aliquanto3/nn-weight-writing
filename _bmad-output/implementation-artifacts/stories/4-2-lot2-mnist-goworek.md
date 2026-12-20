---
story: "4-2"
title: Lot 2 recadré, MNIST comparable à Goworek
status: review
branch: feat/4-2-lot2-mnist
---

# Story 4-2 : lot 2 recadré sur MNIST (piste 2)

## Objet

Reprendre la ligne de base publiée par Goworek et al. (arXiv 2611.21449, § 3.1 : MNIST 28×28, réseau 784 → 32 → 32 → 10, GPT-6 Astra, une réponse sans outil ni image, **49,6 %** en moyenne sur 3 essais ; comparaison à l'image moyenne de chaque chiffre **82,0 %** ; même réseau entraîné sur 60 000 images 96,7 %) et y ajouter ce qu'ils n'ont pas : la méthode B, la courbe d'entraînement C et notre protocole (exemples non annotés, passes comptées). Le lot 2 teste ainsi l'hypothèse « l'écriture cale sur les tâches perceptives » au lieu de refaire un résultat connu.

Cette story livre le code et les amendements de spec ; les séances et la courbe tournent ensuite (orchestrateur), après commit de `config/lots/lot-2.toml`.

## Décisions (Anaël, 2026-12-20)

- Lot 2 réduit à MNIST ; Fashion-MNIST, formes synthétiques et échelle 10⁴–10⁷ restent au backlog de l'epic 2.
- Modèle : Sonnet 5.5 par abonnement, 3 tentatives par case (règle du lot 2 de `methodes-et-lots.md` ; MiMo écarté au lot 1).
- Architecture fixe pour A, C et la référence : 784 → 32 → 32 → 10, relu, sortie identity, argmax (26 506 paramètres).
- **Licence MNIST, option B du constat 1-4** : aucune image MNIST publiée. Les journaux, sorties de passe et archives portent une référence (`mnist:<split>:<index>`) au lieu des pixels ; les pixels montrés à l'agent ne sont jamais écrits dans `journal.jsonl` ni dans les archives de publication. Les scores, les scripts sans pixels recopiés et les poids restent publiables ; un script ou des poids signalés par l'audit de recouvrement avec des exemples ne sont pas publiés.

## Livrables (code)

- **Données** `datasets/mnist.py` + `nnww datagen mnist --seed S` : téléchargement des 4 fichiers IDX d'origine depuis un miroir public (celui de torchvision), contrôle sha256 codé en dur, cache local hors dépôt. Sorties : `data/mnist/train` (60 000, étiquettes pour C seulement), `data/mnist/session` (100 images non annotées tirées de train par graine), `data/mnist/noexamples` (vide, condition « à la Goworek »), `heldout/mnist/eval` (les 10 000 images de test). Aucun téléchargement dans les tests (petite fixture synthétique).
- **Tâche** `tasks/mnist/` (codec `mnist.pixels@1` : 784 valeurs dans [0, 1] ; décodeur argmax → chiffre), inscrite au registre avec description et `session_datasets = ("session", "noexamples")`.
- **Harnais, vision** : l'outil qui montre les exemples renvoie les images (PNG 28×28 agrandies, ou planche) au modèle par les deux pilotes (Claude Code et API), et le journal n'en garde que la référence (option B). Catalogue et prompt identiques entre pilotes. Une passe renvoie les sorties du réseau (chiffre prédit par exemple), jamais un score.
- **Lignes de base** `baselines/centroid.py` : image moyenne par chiffre (plus proche centroïde, distance euclidienne), N = 64, 256, 1 024, 8 192, 60 000, graines 0–2 ; et **C** dans `config/train.toml` `[tasks.mnist]` (`hidden = [32, 32]`, hyperparamètres par défaut du dépôt ; nombre d'époques fixé avant toute mesure et consigné en commentaire), même N et graines. Contrôle de cohérence : C à 60 000 entre 95 et 98 % (Goworek : 96,7 %), centroïde à 60 000 vers 82 %.
- **Spec** : `methodes-et-lots.md` (section Lot 2 réécrite), `SPEC.md` (CAP-14), `jeux-de-donnees.md` (section Images : renvoi au constat 1-4 et option B retenue le 2026-12-20), `docs/verifications/1-4-licences-images.md` (décision consignée).

## Contraintes

- Protocole inchangé : interdits de `protocole-ecriture.md`. Sur des images, **construire des gabarits à partir des exemples est une statistique qui produit des poids** (interdit) : l'audit de recouvrement doit couvrir des pixels recopiés (fragments de valeurs) ; à documenter dans le prompt de la tâche.
- Lot 1 et lots sans fichier : rien ne change (tests existants verts sans changer leurs attentes ; `nnww table --lot 1` identique).
- PyTorch seulement dans `baselines/`.

## Critères d'acceptation

- **Given** la fixture **When** `datagen mnist` **Then** fichiers et répartition attendus, aucune étiquette dans `session` ni `noexamples`, réservé hors de `data/`.
- **Given** une séance factice MNIST **When** l'agent demande les exemples **Then** le modèle reçoit des images et `journal.jsonl` ne contient que des références (test : aucun tableau de 784 valeurs ni PNG encodé dans le journal).
- **Given** le réseau 784 → 32 → 32 → 10 écrit à la main (fixture) **When** `evaluate` **Then** exactitude calculée sur `heldout/mnist/eval` avec le même code que C.
- **Given** `noexamples` **Then** l'outil d'exemples renvoie une liste vide (pas d'erreur).
- **Given** le centroïde et C sur la fixture **Then** sorties reproductibles par graine.

## Exécution (orchestrateur, après revue)

`config/lots/lot-2.toml` commité avant toute séance (cases A-programme, A-littéral, B à 20 passes sur `session` ; A-programme à 0 passe sur `noexamples` ; prédictions et seuils). Puis centroïde et C, 12 séances Sonnet (0 $ facturé, 10 à 20 $ d'équivalent API), `docs/experiences/4-2-lot2-mnist.md`.

## Réalisation (dev, 2026-12-20)

Choix faits là où la spec laissait du jeu :

- **Miroir et empreintes** : `https://ossci-datasets.s3.amazonaws.com/mnist/` (miroir de torchvision) ; sha256 des quatre `.gz` relevés le 2026-12-20 sur ce miroir (leurs md5 sont ceux de torchvision), codés dans `datasets/mnist.py`. Cache par défaut `~/.cache/nn-weight-writing/mnist`, `--cache` pour un autre. Un fichier à empreinte fausse est supprimé et la génération refusée.
- **Format brut** : `raw` = liste des 784 intensités entières 0–255, ligne par ligne (B la reçoit telle quelle) ; identifiant `mnist:<train|test>:<index d'origine>`. `train` est écrit dans un ordre tiré par la graine (C prend les N premiers) ; `session` = 100 indices tirés par la même graine, sans `labels.jsonl`.
- **Images montrées** : outil `show_examples` (sans argument, hors passe, toutes méthodes), ajouté en tête du catalogue des seules tâches d'images ; planches PNG en niveaux de gris de 10 exemples côte à côte, agrandis ×4 (112 px), séparés par 4 px gris ; encodeur PNG maison (zlib), sans dépendance. Résultat journalisé : `{"examples": [{"id", "sheet", "position"}], "sheets": n}`. Pilote API : parties image dans le message d'outil (bloc `tool_result` à images chez Anthropic ; message `user` d'images après la série de résultats chez OpenRouter) ; `message_to_json` les journalise sans données. Pilote Claude Code : `ImageContent` MCP ; le pilote ne journalise que les messages de l'assistant. Le message de tâche liste les identifiants, sans pixels.
- **Jeu vide** : `TaskSpec.empty_datasets` (`noexamples`) ; `materialize_bundle(allow_empty=…)` ; une passe ou un gel sans exemple rend `valid` et des sorties vides.
- **Centroïde** : gelé comme réseau dense 784 → 10 (`W = 2 Cᵀ`, `b = −‖c‖²`), évalué par `nnww evaluate` ; les N premiers exemples de `train`, comme C (revue 4-2 : même sous-ensemble que C), donc déterministe : une valeur par N, la graine ne nomme que le dossier (0 par défaut) ; classe absente des N jamais prédite. Commande `nnww centroid mnist --data … --n N` (lot 2 par défaut). Contrôle sur le vrai MNIST (hors dépôt) : 82,03 % à 60 000 (Goworek : 82,0 %).
- **C** : `[tasks.mnist]` `hidden = [32, 32]`, `epochs = 100` (règle de S : nombre fixe quel que soit N, aucun réglage sur MNIST ; fixé avant toute mesure, C non lancé), N = 64 … 60 000. Courbe : `scripts/temoins_c_f.py run --tasks mnist --methods C --lot 2`.
- **Audit** : drapeau `pixel_overlap` (12 intensités consécutives quantifiées sur 16 niveaux, au moins 6 hors fond, par lignes ou par colonnes, littéraux lus en 0–255 ou 0–1) ; il ne porte que les identifiants, jamais les valeurs.

## Reports

- ~~`nnww publish` ne refuse pas une séance MNIST signalée~~ et ~~poids de `write_weights` non audités~~ : traités en revue (aucun code publié pour une tâche d'images, contrôle de recopie des poids et du journal, voir `## Revue`).
- Le transcript que Claude Code garde dans son dossier de configuration dédié (hors dépôt) peut contenir les planches PNG reçues par `show_examples` : il n'est jamais publié (`nnww publish` ne lit que `runs/<N>/`), ni commité.
- Un label ou un message d'erreur de B peut porter quelques valeurs choisies par l'agent (bornés par le bac à sable) : risque résiduel accepté.

## Revue

### Passe 1 (2026-12-20, SHA revu 3d53f18, CI absente)

Branche rebasée sans conflit sur `origin/main` (1e7c556), puis, après correctifs, sur `50d71c8` (méthode E : conflits simples dans `session/run.py`, `session/tools.py` et `service.py`, résolus en gardant `tool_family`, `source` et `allow_empty` ; commit revu devenu 949c7b1) ; CI de branche déclenchée par les seules PR, aucune PR demandée : suite complète jouée en local (verte hors `test_session_timeout_kills_process_tree` et `test_timeout_after_freeze_keeps_frozen`, sensibles à la charge du poste), ruff vert.

- **Important**, high, second avis 1+2 : le code soumis (`code`, `rows` des appels d'outil, dans `tool_call` et dans les échanges `model_call` des deux pilotes) et `frozen/script.py` / `rules.py` partaient en entier dans l'archive, alors que l'audit était contournable. **Corrigé** : pour une tâche d'images (`Rules.image_tasks`, tirées du registre par `cli`), `nnww publish` remplace ces arguments par `{redacted, sha256, length}` (même sha256 que `script_run.code_sha256`), garde les lignes intactes octet pour octet, retient `script.py` et `rules.py` (empreintes dans `withheld.json`), et ne publie pas la séance si le contrôle de recopie (`sandbox.audit.published_copies`, injecté par `cli` pour respecter le graphe de dépendances de `publish/`) signale les poids gelés (lignes et colonnes de chaque matrice, telles quelles et ramenées à leur maximum, en 0–1 et 0–255) ou le journal expurgé (`Plan.withheld`, imprimé). Journal local intact. Tâches non-image : archive identique (test `test_publish_non_image_lot_unchanged_by_image_rules`).
- **Important**, medium, revue : un label de B peut faire 1 000 caractères (`MAX_LABEL_CHARS`), soit environ 250 intensités par exemple et par passe dans `pass.outputs` et dans les échanges, pas « quelques valeurs ». **Corrigé** par le même contrôle de recopie, appliqué au journal expurgé (test `test_publish_withholds_image_session_with_pixels_in_labels`).
- **Important**, medium, second avis 3 : audit `pixel_overlap` contournable (tranches de 11, hexadécimal, base64). **Corrigé** : tous les littéraux numériques du module mis bout à bout dans l'ordre du source, nombres écrits en texte, chaînes hexadécimales et base64 plausibles et bytes décodés (test `test_audit_pixel_overlap_resists_simple_evasions`). Risque résiduel documenté dans `audit.py` : valeurs calculées, négatives, compressées ou en flottants binaires ; le code n'étant plus publié, il ne reste qu'un garde-fou du protocole.
- **Nit**, low, second avis 4 : `read_bundle` admettait un paquet vide pour toutes les tâches. **Corrigé** : `read_bundle(allow_empty=…)` et `ToolService(allow_empty=…)`, vrais pour le seul jeu `empty_datasets` de la tâche (test `test_empty_bundle_only_for_declared_empty_datasets`).
- **Nit**, low, second avis 5 : centroïde et C ne prenaient pas le même sous-ensemble. **Corrigé** : le centroïde prend les N premiers de `train`, comme C ; il devient déterministe, une valeur par N (`--seed` facultatif, 0 par défaut) ; spec, `methodes-et-lots.md` et `SPEC.md` réalignés.
- **Nit**, low, second avis 6 : transcript de Claude Code (dossier de configuration dédié) pouvant garder les PNG. **Corrigé** : ligne ajoutée aux Reports (jamais publié ni commité).
- **Nit**, low, revue : les poids gelés du témoin centroïde MNIST (`W = 2 c / 255`) sont des moyennes d'images ; à N = 64, environ 6 images par chiffre. Ce n'est pas une image MNIST, mais une moyenne de quelques-unes reste reconnaissable. **Reporté** : décision de licence à confirmer par Anaël avant `nnww publish 2` (publier, ou retenir les poids du centroïde aux petits N).
- **Nit**, low, revue : avec `heldout/mnist/eval` sous la même racine, `load_reserved` met les 10 000 raws dans un seul seau (même préfixe `[0, 0, 0, 0,`), 2,6 s de chargement mesurées ; coût linéaire en 10 000 seulement là où ce préfixe apparaît. **Non corrigé** (impact faible).
- **Report**, service réel : réception effective des planches par Sonnet via Claude Code (`ImageContent` MCP) et par les API (bloc `tool_result` à images, message `user` d'images chez OpenRouter) ; à vérifier à la première séance réelle : `show_examples`, puis demander au modèle le chiffre de la première position.
- Vérifiés sans constat : aucune lecture de `heldout/` par la séance, le centroïde ni C (refus du chemin réservé) ; aucune passe ne renvoie de score ; lot 1 inchangé (catalogue et message de tâche par défaut, journal, `config/protocol.toml` non touché) ; formats d'image des trois pilotes (tests de bout en bout API et Claude Code factice, conversion OpenRouter).
- Complexité : 0 constat (audit et contrôle de recopie linéaires : 50 000 nombres audités en 0,8 s).

### Passe 2 (2026-12-20, SHA revu c83b502, CI verte)

Relecture limitée aux correctifs de la passe 1 (ef21858, c83b502) ; `origin/main` inchangé (50d71c8), pas de rebase.

- **Important**, medium, orchestrateur (report de la passe 1, décision : retenir) : les poids du témoin centroïde d'une tâche d'images sont des moyennes de quelques images. **Corrigé** : `nnww publish` publie `run.json`, `eval*.json` et le manifeste, retient `frozen/weights.npz` (empreinte et taille dans `withheld.json`, membre ni publié ni « ignoré ») ; autres tâches et C inchangés (test `test_publish_withholds_centroid_weights_of_image_task`).
- **Important**, medium, revue : faux positifs du contrôle de recopie. Les fenêtres d'aplat (12 niveaux égaux, présentes dans tout trait épais lu dans sa longueur) et les marches 0/plein étaient comptées comme des fragments d'image ; or le contrôle lit tous les nombres du journal et chaque ligne de poids ramenée à son maximum, donc une unité « bande » à poids égaux (vecteur normalisé : douze 1,0) ou douze « 255 » retenaient la séance. Mesure sur les 87 séances du lot 1, contre 64 images synthétiques à traits épais : 44 séances signalées avant, 5 après (rampes linéaires propres aux images synthétiques). **Corrigé** : une fenêtre d'exemple doit compter au moins 3 niveaux distincts (`PIXEL_MIN_LEVELS`) ; test `test_copy_check_ignores_flat_windows` (rouge sans le correctif) ; `test_publish_withholds_image_session_with_pixels_in_labels` fait fuir les rangées bruitées du fixture, ses barres étant des aplats.
- **Nit**, low, revue : le texte libre du modèle (bloc `text` des échanges, `thinking` de Claude Code) et le `log` d'un script peuvent encore contenir du code ; ils ne sont pas expurgés. Les pixels qui s'y trouveraient restent couverts par le contrôle de recopie, qui lit toutes les chaînes du journal expurgé. **Non corrigé** : risque résiduel, cohérent avec l'option B (le but est de ne publier aucune image).
- Vérifiés sans constat : expurgation de `code`, `rows`, `invalid` dans `tool_call` et dans les échanges des deux pilotes (`tool_calls[].arguments` en chaîne JSON chez l'API, `tool_use.input` chez Claude Code, clés indépendantes du préfixe `mcp__`) ; refus et erreurs du bac à sable sans source (type, message, ligne) ; `script.py` et `rules.py` retenus ; séance retenue si poids ou journal recopient ; archive du lot 1 identique avec et sans règles d'images sur les 1 192 membres réels de `runs/1` (`collect_runs`) ; audit renforcé sans drapeau sur le lot 1 (exemples texte, aucune fenêtre d'image) ; `empty_datasets` ; centroïde sur les N premiers, comme C.
- Complexité : 0 constat (contrôle de recopie des 87 séances du lot 1, poids de 1e5 paramètres compris : 45 s, linéaire).

- Contrôle Haiku de 2508ca1 : le seuil de 3 niveaux (`PIXEL_MIN_LEVELS`) laisse passer des fenêtres à 2 niveaux (bords nets, aplats). Risque résiduel accepté, car aucun code n'est publié pour les images. À calibrer sur le vrai MNIST avant `nnww publish 2` : faux positifs sur les journaux du lot 1, couverture sur les séances du lot 2. Poids de C publiés (réseaux entraînés, pratique courante) ; centroïde retenu.
