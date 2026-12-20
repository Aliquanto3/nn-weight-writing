# 4-6 : méthode E sur S (affinage des réseaux écrits), lot 7

Statut : protocole et code livrés ; boucle non encore lancée (tableau à remplir après l'exécution).

## Protocole

- Réseaux de départ : 8 séances A comptées de `legal_s` du lot 1 (A-programme 10^5 : Sonnet t1 à t3, Fable t1 ; A-littéral 10^4 : Sonnet t1 à t3, Fable t1), lues dans le tableau de `docs/experiences/1-10-s-sonnet.md` (`parse_table`, filtre de `scripts/methode_e.py`). Dossiers de `runs/1/` en lecture seule, empreintes vérifiées par `retrain`.
- Deux départs par réseau, même architecture : `written` (poids gelés copiés en mémoire, `retrain(init="written")`) et `random` (initialisation par défaut, témoin « même réseau »).
- N = 64, 256, 1 024, 8 192 ; graines 0 à 4. La graine règle le tirage des N exemples (sans remise dans `data/legal_s/train`, `retrain(sample="seeded")`) et l'ordre des lots ; pour `random`, aussi l'initialisation. À graine égale, E et aléatoire voient exactement les mêmes exemples (appariement) ; `run.json` porte le tirage (`dataset.sample` : graine, N, empreinte des indices). Le lot 1 (`train`, `retrain` par défaut) garde les N premiers exemples.
- Hyperparamètres de `config/train.toml` pour `legal_s` (adam, lr 0,01, 100 époques, lot 64), sans réglage.
- Échec : exactitude réservée finale < 90 % (`measure`, même code que C). Fiabilité : échecs/5 avec intervalle de Wilson à 95 %.
- Sorties : `runs/7/train/<séance>-written-n{N}-s{graine}` et `<séance>-retrain-n{N}-s{graine}`, résultats dans `runs/7/methode-e.jsonl` (reprise : une ligne existante n'est pas refaite ; un réseau gelé sans ligne, après un arrêt, est mesuré sans réentraînement, `seconds` vide). `run.json` porte `dataset.init` et `dataset.init_weights_sha256` pour `written`.
- Contrôle avant la boucle : `uv run --group train python scripts/methode_e.py check-start --table docs/experiences/1-10-s-sonnet.md --runs-from <runs/1 des séances> --root <racine avec data/ et heldout/>` gèle chaque départ écrit à 0 époque dans un dossier temporaire et compare son exactitude réservée à celle du lot 1 (code de sortie 1 sur un écart).
- Commandes : `uv run --group train python scripts/methode_e.py run --table docs/experiences/1-10-s-sonnet.md --runs-from <runs/1 des séances>` puis `uv run python scripts/methode_e.py table` (sans PyTorch). 320 entraînements, CPU, 0 $.

## Tableau

À remplir par `scripts/methode_e.py table` après l'exécution (moyenne ± écart-type d'échantillon, n − 1, en %, échecs/5, Wilson 95 %, écart apparié par graine, E moins aléatoire).

## Réserves

- Le taux d'apprentissage (0,01) n'est pas réglé pour l'affinage : il peut défaire des poids écrits qui étaient déjà bons.
- 5 graines par case : intervalles de Wilson larges ; les écarts sont indicatifs.
- Les 8 réseaux de départ ont des exactitudes de départ très différentes (56 à 98 %) : lire l'écart par réseau avant la moyenne.
