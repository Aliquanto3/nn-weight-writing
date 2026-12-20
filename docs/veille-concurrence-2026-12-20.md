<!-- Veille concurrentielle du 2026-12-20, faite depuis la recherche par topic GitHub et le web. Synthèse des dix projets : https://claude.ai/artifact/V3WtjaFGqRpjUdtVXCkREA -->

# nn-weight-writing

**Objectif initial** : vérifier, avec les témoins qui manquaient (règles écrites en Python, courbe d'entraînement, données moins circulaires), le résultat de Lauritzen et Nuss : un LLM qui écrit tous les poids d'un petit réseau, sans entraînement, bat-il l'entraînement ? Puis trouver sur quelles tâches et jusqu'à quelle taille la méthode tient (hypothèse : oui pour les tâches à règles connues, non pour les tâches perceptives et les grands réseaux).
**Topics étudiés** : weight-writing, neural-networks, interpretability. Le topic weight-writing ne contient que ce dépôt ; neural-networks et interpretability ne remontent que des bibliothèques générales (Keras, SHAP, Captum). Recherche complétée par le web et la liste [awesome-weight-space-programming](https://github.com/SajjadPSavoji/awesome-weight-space-programming) (section « écrire un réseau de zéro », 14 entrées), références vérifiées à la source.

## Concurrents principaux

| Concurrent (lien) | Type / maturité | Features | Fond technique | Interface |
|---|---|---|---|---|
| [Sparks of Weight-Space Programming](https://rikiyat.github.io/blog/weight-space-programming/) (MIT CSAIL) | Billet de référence, 2026-11-02 | Écrit de zéro des politiques MinAtar et un réseau de Go 9×9 (1,48 M de poids) | GPT-6 Astra ; poids initialisés à 0 ; comparaison à PPO, que les auteurs disent non équitable ; un échec publié (Seaquest) | Billet |
| [Replicating and Extending WSP](https://arxiv.org/abs/2611.21449) (Goworek et al.) | Préprint, 2026-11-16 ; pas de code lié | Réplique l'écriture sur Breakout, l'étend aux chiffres manuscrits ; **décompile** un réseau écrit en Python | Breakout reproduit (514, 550, 307 contre 517) ; **chiffres manuscrits : 50 % contre 82 % pour un classifieur simple** ; Opus 5.5 écrit des réseaux qui marchent mais manque souvent de tokens de sortie ; conclusion : les LLM « compilent des programmes conçus à la main » | Article |
| [Zero-Shot WSP sur données tabulaires](https://arxiv.org/abs/2611.19292) (Garrido-Merchán) | Préprint, nov. 2026 (v3) ; pas de code lié | Le LLM voit un petit jeu de données et écrit chaque poids en littéral, sans optimiseur ni exécution de code | **Score attendu scellé avant chaque construction** ; échelle de difficulté (jouets, synthétiques à rotation cachée, bancs classiques, cas réel) ; comparé à l'optimum en forme close, à l'erreur irréductible et à tous les modèles ajustés, dont le même réseau entraîné ; échoue quand la structure est oblique aux variables | Article |
| [WeightBench](https://arxiv.org/abs/2611.18553) ([code](https://github.com/Aayush-Marasini/WeightBench), 9 ★) et [weight-space-bench](https://github.com/eomcaleb/weight-space-bench) (24 ★) | Bancs, nov. 2026 | WeightBench : 42 tâches dont une piste « écrire » ; weight-space-bench : classement MinAtar | WeightBench : Opus 5.5 0,535, Sonnet 0,466, Haiku 0,402 ; les agents écrivent des politiques sans les exécuter. weight-space-bench : 3 essais par jeu, score normalisé (0 = hasard, 100 = PPO), Opus 5.5 48,5 et Sonnet 23,2 ; coût total d'environ 19 $ | Bac à sable et classement ; CLI avec reprise sans repayer, graphiques et CSV |
| [Interpretable WSP](https://arxiv.org/abs/2611.18114) (Mehta, Singh, Gao et al.) | Préprint, 2026-11-13 | Un agent écrit poids et caractéristiques **sous forme de code**, par hypothèses et essais successifs | Transformers pour l'arithmétique et la classification de sentiment, puis modèles d'activité cérébrale ; lisibilité jugée par audit LLM ; bat des références interprétables sur le cortex visuel | Article |
| [Decision pipes / pipec](https://github.com/dennj/Weight-Space-Programming) (dennj) et lignée Tracr / RASP | Code, 0 ★, nov. 2026 ; [Tracr](https://github.com/google-deepmind/tracr) **archivé** (573 ★, dernier push 2024) | Un compilateur transforme un court programme en poids exacts (interpréteur de CPU 8 bits : 737 537 paramètres, 0 erreur sur 618 401 programmes) | Expérience d'agents : 18 sur 18 exacts, mais **programmes 2,4 à 3,7 fois plus courts que les poids** écrits directement | Python + NumPy, scripts d'évaluation |
| [Initialiser des KAN par WSP](https://arxiv.org/abs/2612.23884) (NTT) | Préprint, 2026-12-15, exploratoire | Le LLM voit 40 exemples, écrit tous les poids d'un KAN, puis l'entraînement standard part de là | 57 fonctions synthétiques ; 2 % d'échecs contre 10 % pour l'initialisation par défaut ; un départ écrit vaut le meilleur de 10 départs aléatoires (IC qui se recouvrent) ; LLM non nommé | Article |

## Ce qui distingue déjà le projet

- **Le témoin à règles écrites en Python (méthode B)** : aucun des travaux ci-dessus ne le fait tourner face au réseau écrit sur la même tâche. Le résultat négatif du lot 1 (règles 99,1 % contre poids 91,2 % avec Sonnet) est exactement ce que suggèrent pipec (programme plus court que les poids) et la réplication de Goworek (« compiler un programme »). C'est la contribution la plus forte : à mettre en avant.
- **Courbe d'entraînement de 64 à 32 768 exemples** et témoin à entrées préparées (F) : plus rigoureux que les comparaisons à PPO des bancs.
- **Données moins circulaires** : vraies références tirées de l'open data, fausses issues de vraies hallucinations de SLM. Aucun concurrent ne traite un cas métier réel en français.
- **Mesure de lisibilité par extinction d'unités**, réservé jamais lu, registre des coûts, archives sha256 : protocole plus vérifiable que la plupart des préprints.

**Redondance** : Garrido-Merchán couvre déjà le tabulaire à règles (tâche 2 des pistes) avec un protocole solide ; la réplication de Goworek a déjà mesuré l'échec sur chiffres manuscrits (50 %), ce qui confirme d'avance l'hypothèse du lot 2. La méthode E (écrire puis entraîner) est explorée par le travail sur les KAN.

## Pistes d'inspiration

Classées par rapport gain / effort.

1. **Score attendu scellé avant chaque séance** — source : Garrido-Merchán. L'agent (ou Anaël) inscrit dans le journal, avant le gel, l'exactitude qu'il prévoit ; le rapport compare prévision et mesure. Gain : crédibilité (pré-enregistrement), mesure de la lucidité de l'agent, qui rejoint la piste « reconnaître une tâche impossible » de WeightBench. Effort **S**.
2. **Lot 2 recadré par la littérature** — source : Goworek (chiffres manuscrits 50 % contre 82 %), Weight Space Reasoning ([arXiv 2612.13259](https://arxiv.org/abs/2612.13259) : réseaux d'images écrits de zéro, exactitude modeste). Reprendre leur ligne de base (classifieur simple) et ajouter ce qu'ils n'ont pas : la méthode B et la courbe d'entraînement. Gain : comparabilité, et un lot 2 qui teste l'hypothèse au lieu de refaire un résultat connu. Effort **M**.
3. **Décompiler les réseaux écrits en Python** et comparer le programme obtenu aux règles de la méthode B — source : Goworek (décompilation exacte du réseau Breakout), pipec. Gain : relie la mesure de lisibilité à une preuve lisible (« le réseau est ce programme »), argument de fond pour le témoin B. Effort **M**.
4. **Se mesurer sur une tâche publique** : faire passer le harnais sur le classement MinAtar de weight-space-bench (Breakout, Seaquest) avec Sonnet et Opus, en ajoutant la méthode B (politique en Python) — source : weight-space-bench, MIT. Gain : comparabilité directe (Opus 48,5 publié), tâche de contrôle déjà listée dans `docs/PISTES.md`, coût faible (environ 19 $ pour six modèles). Effort **M**.
5. **Méthode E sur la tâche juridique** — source : travail NTT sur les KAN. Partir des poids écrits, entraîner sur 64 à 1 024 exemples, comparer à l'entraînement depuis un départ aléatoire, en mesurant aussi la fiabilité (part des échecs) et pas seulement la moyenne. Gain : répond à la convergence annoncée par Lauritzen. Effort **M**.
6. **Axe « budget de passes » 0 / 10 / 20** — source : MIT, Zero-Shot WSP (0 passe, aucune exécution). Le lot 1 a figé 20 passes ; le point à 0 passe isole ce que le LLM sait déjà. Effort **S/M** (coût API).

## Sources

- MIT CSAIL, Sparks of WSP : <https://rikiyat.github.io/blog/weight-space-programming/>
- Goworek et al., Replicating and Extending WSP : <https://arxiv.org/abs/2611.21449>
- Garrido-Merchán, Zero-Shot WSP sur données structurées : <https://arxiv.org/abs/2611.19292>
- WeightBench : <https://arxiv.org/abs/2611.18553>, <https://github.com/Aayush-Marasini/WeightBench>
- weight-space-bench : <https://github.com/eomcaleb/weight-space-bench>
- Interpretable WSP : <https://arxiv.org/abs/2611.18114>
- Decision pipes / pipec : <https://github.com/dennj/Weight-Space-Programming>
- Tracr (archivé) : <https://github.com/google-deepmind/tracr> ; ALTA (archivé) : <https://github.com/google-deepmind/alta>
- KAN initialisés par WSP : <https://arxiv.org/abs/2612.23884>
- Weight Space Reasoning (vision) : <https://arxiv.org/abs/2612.13259>
- Liste awesome-weight-space-programming : <https://github.com/SajjadPSavoji/awesome-weight-space-programming>
- Recherches GitHub par topic du 2026-12-20 (`gh search repos --topic …`).
