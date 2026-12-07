# Théorie des jeux dans une métaheuristique

Projet de comparaison d'un algorithme génétique fixe, d'une roulette adaptative et d'un jeu qui ajuste les opérateurs de mutation.

## Contenu

- `docs/rapport.md` : état de l'art, modèle, protocole, résultats et discussion.
- `src/` : algorithmes et problèmes étudiés, dont Berlin52.
- `experiments/` : scripts d'expérimentation et d'analyse.
- `results/` : CSV finaux, tableaux statistiques, métadonnées et figures.

## Installation et reproduction

Python 3.8+ et les dépendances de `requirements.txt` sont nécessaires.

    python3 -m pip install -r requirements.txt
    python3 experiments/run_experiments.py

La campagne complète lance les expériences principales (2 400 évaluations),
la sensibilité eta/rho, le budget étendu (24 000), l'ablation, la sensibilité
mu/population, les références mono-opérateur, la campagne population 10 et
une seconde instance TSP. Les résultats sont sauvegardés progressivement dans
`results/`. Pour un contrôle rapide :

    python3 experiments/run_experiments.py --quick

Pour relancer uniquement les compléments déjà définis depuis Python :

    python3 -c "from experiments.run_experiments import *; run_single_operator_references(MAIN_PROBLEMS, list(range(1001,1031)), 2400, 30)"


## Nouveaux résultats

- `single_operator_runs.csv` / `single_operator_summary.csv` : références à mutation locale seule et exploratoire seule.
- `single_operator_wilcoxon.csv` : Wilcoxon apparié et taille d'effet A12 contre les références mono-opérateur.
- `population10_runs.csv`, `population10_summary.csv`, `population10_wilcoxon.csv` : comparaison à population 10.
- `sensitivity_factor_tests.csv` : Friedman en blocs de graines et correction de Holm.
- `berlin52_cost_metrics.csv` et `berlin52_cost_metrics_24000.csv` : écart à l'optimum et coût temporel.
- `second_tsp_*.csv` : seconde instance TSP synthétique indépendante.

Les méthodes de cette version conservent deux opérateurs de mutation. Le troisième opérateur et regret-matching sont documentés comme extensions futures dans `docs/rapport.md` et ne sont pas présentés comme expérimentés.
