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
- **Centroïde** : gelé comme réseau dense 784 → 10 (`W = 2 Cᵀ`, `b = −‖c‖²`), évalué par `nnww evaluate` ; N tirés par la graine (tous à 60 000), classe absente du tirage jamais prédite. Commande `nnww centroid mnist --data … --n N --seed S` (lot 2 par défaut). Contrôle sur le vrai MNIST (hors dépôt) : 82,03 % à 60 000 (Goworek : 82,0 %).
- **C** : `[tasks.mnist]` `hidden = [32, 32]`, `epochs = 100` (règle de S : nombre fixe quel que soit N, aucun réglage sur MNIST ; fixé avant toute mesure, C non lancé), N = 64 … 60 000. Courbe : `scripts/temoins_c_f.py run --tasks mnist --methods C --lot 2`.
- **Audit** : drapeau `pixel_overlap` (12 intensités consécutives quantifiées sur 16 niveaux, au moins 6 hors fond, par lignes ou par colonnes, littéraux lus en 0–255 ou 0–1) ; il ne porte que les identifiants, jamais les valeurs.

## Reports

- `nnww publish` (AD-18) ne refuse pas encore une séance MNIST signalée `pixel_overlap` : le script recopié reste dans `tool_call.arguments` du journal. À ajouter avant la publication du lot 2.
- A-littéral : les poids écrits par `write_weights` (journalisés) ne passent pas par l'audit de recouvrement ; des poids-gabarits recopiés ne sont pas signalés. À traiter avec le point précédent (audit des colonnes de `L0.W` au gel).
- Un label ou un message d'erreur de B peut porter quelques valeurs choisies par l'agent (bornés par le bac à sable) : risque résiduel accepté.
