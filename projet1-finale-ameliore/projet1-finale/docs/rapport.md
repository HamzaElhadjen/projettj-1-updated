# Théorie des jeux dans une métaheuristique

## Résumé

Ce projet compare trois algorithmes génétiques : mutation fixe, roulette
adaptative, et un jeu qui règle la fréquence de deux mutations. Une correction
remet les récompenses à l'échelle à chaque génération; l'ancienne méthode est
conservée comme ablation. Les expériences comprennent deux fonctions
continues et deux problèmes de voyageur de commerce, avec sensibilités aux
paramètres, au plancher d'exploration et à la taille de population. Les
résultats mis à jour, notamment la comparaison legacy/corrigée, sont générés
depuis les CSV dans les sections E et F.

## A. État de l'art

### A.1 Métaheuristique et adaptation des opérateurs

Un algorithme génétique maintient un ensemble de solutions candidates, en
sélectionne des parents, combine leurs représentations, puis crée de nouveaux
individus par mutation. Sa forme abstraite convient à plusieurs domaines :
vecteurs réels pour les fonctions continues et permutations pour le TSP.
Cependant, le choix d'un opérateur de variation est souvent fixe. Or une
mutation qui produit des progrès au début de la recherche peut devenir peu
utile lorsque la population se concentre. La sélection adaptative d'opérateurs
(AOS) répond à ce problème en estimant en ligne leur crédit et en changeant
leur fréquence.

Consoli, Mei, Minku et Yao décrivent deux sous-problèmes de l'AOS : attribuer
un crédit aux opérateurs à partir des résultats observés, puis choisir les
opérateurs selon ces crédits. Leur travail combine des mesures du paysage de
fitness avec un apprentissage en ligne pour choisir des opérateurs de
croisement dans un problème d'arc routing capacitaire. Il rapporte que le
comportement relatif des opérateurs peut varier au cours de la recherche.
Cette approche est proche du présent projet par son adaptation des opérateurs,
mais elle ne formule pas cette adaptation comme un jeu évolutionnaire. Elle
sert ici de repère pour comparer le jeu à une baseline adaptative plus simple
[Consoli et al., 2016](https://doi.org/10.1007/s00500-016-2126-x).

Cette distinction est importante pour l'évaluation : l'AOS ne se réduit pas
au fait d'avoir plusieurs mutations. Il faut mesurer le crédit obtenu par
chacune, faire évoluer le choix à partir de ce crédit, puis vérifier si cette
évolution améliore la qualité sous un budget identique. Les références
ci-dessous illustrent des solutions différentes à ces étapes : apprentissage
par croyance, adaptation des paramètres d'un essaim, ou compétition entre
plusieurs stratégies de déplacement. Le présent projet isole une question
plus étroite : une règle de fréquence inspirée du réplicateur apporte-t-elle
quelque chose à un même GA ?

### A.2 Théorie des jeux évolutionnaire et métaheuristiques

La théorie des jeux évolutionnaire modélise une population d'agents qui porte
des stratégies et reçoit des gains. La dynamique du réplicateur augmente la
fréquence des stratégies dont le gain excède le gain moyen. Ce mécanisme offre
un moyen direct de transformer des observations de recherche — ici, les
améliorations de descendants — en probabilités d'opérateurs. Il ne suppose pas
que l'optimiseur connaisse l'optimum ni qu'il puisse calculer un équilibre
analytique du problème cible.

Plusieurs travaux relient explicitement ces idées à des métaheuristiques.
Yang propose GameEA, un algorithme évolutionnaire inspiré par la théorie des
jeux, avec estimation des gains attendus, imitation et apprentissage par
croyance. Les joueurs appartiennent à une population de solutions et adaptent
leurs chromosomes en fonction de l'information et des gains estimés. L'article
compare l'approche à des variantes d'algorithmes génétiques et à d'autres
algorithmes évolutionnaires; il s'agit d'une nouvelle méthode complète, alors
que notre projet garde le noyau du GA et remplace seulement le choix de
mutation [Yang, 2017](https://doi.org/10.3390/a10040111).

Leboucher et ses coauteurs intègrent la théorie des jeux évolutionnaire à
l'optimisation par essaim particulaire. Leur variante C-EGPSO adapte la
direction de recherche de chaque particule selon son expérience et les
interactions de la population. Le papier étudie notamment la capacité à
combiner intensification et diversification et compare le comportement sur
des fonctions continues. C'est un exemple direct d'un jeu évolutionnaire
intervenant dans une métaheuristique, mais les stratégies portent sur des
paramètres de déplacement propres au PSO [Leboucher et al., 2018](https://doi.org/10.1109/TG.2017.2787343).

Liu et Nishi proposent SDPSO, un PSO à quatre stratégies de recherche, où la
théorie des jeux évolutionnaire contrôle l'état de la population. Le mécanisme
de sélection augmente la probabilité des stratégies à gains élevés et un
mécanisme de mutation soumet les stratégies en place à la pression
évolutionnaire. L'étude compare SDPSO à plusieurs algorithmes sur CEC 2014.
Elle montre une autre manière de représenter la compétition entre choix de
recherche, avec davantage de mécanismes que le jeu à deux stratégies retenu
ici [Liu et Nishi, 2022](https://doi.org/10.1016/j.ins.2021.10.028).

Cuevas, Luque, Aguirre, Navarro et Rodríguez décrivent une approche fondée sur
les stratégies d'évolution et la théorie des jeux évolutionnaire. Les
performances individuelles et les résultats d'autres membres, notamment des
meilleurs individus, participent à l'adaptation. Ce travail est voisin par
l'adaptation dynamique d'une métaheuristique avec des informations
collectives, mais son mécanisme n'est pas identique au réplicateur de
fréquences d'opérateurs de ce projet [Cuevas et al., 2024](https://doi.org/10.1016/j.physa.2024.129831).

Ces exemples montrent une famille de modèles, pas une recette commune. Les
stratégies d'un algorithme peuvent désigner une mutation, un coefficient de
vitesse, une direction de recherche ou le comportement d'un individu entier.
De même, les gains peuvent venir d'une amélioration immédiate, d'une réussite
sur plusieurs étapes, ou d'un résultat collectif. Une comparaison juste doit
donc préciser ces choix et le coût de calcul. Elle doit aussi garder des
baselines adaptatives classiques : une dynamique de fréquences peut améliorer
un GA tout en n'apportant rien de spécifique à la théorie des jeux.

Enfin, TSPLIB fournit des problèmes de référence du voyageur de commerce,
conçus pour permettre des comparaisons reproductibles. Berlin52 est repris
localement avec ses coordonnées et ses distances EUC_2D arrondies; une
seconde instance, TSP-20, est générée à graine fixe. Elle sert à la
campagne principale et à l'étude de sensibilité. La référence de la bibliothèque est Reinelt, « TSPLIB—A
Traveling Salesman Problem Library » (1991)
([DOI](https://doi.org/10.1287/ijoc.3.4.376)).

### A.3 Choix retenu

Le projet retient AG + jeu évolutionnaire de congestion car les opérateurs de
mutation forment un ensemble discret de stratégies, leurs gains peuvent être
calculés à partir des évaluations déjà payées, et le composant de jeu reste
séparable du noyau génétique. Cette combinaison permet d'utiliser le même
budget sur des vecteurs réels et des permutations. L'apport attendu est une
allocation plus judicieuse des essais aux opérateurs qui améliorent les
solutions. Le protocole vérifie cette hypothèse face à un GA fixe et à une
baseline roulette, sans présumer que l'hybridation gagne.

Le modèle étudié ici reste volontairement minimal : deux stratégies, une
récompense d'amélioration locale et un terme de congestion. Il sert à rendre
visibles les effets de l'échelle de gain et du taux d'apprentissage avant
d'ajouter des interactions ou des récompenses plus complexes. Ce choix limite
la portée de la conclusion, mais donne une comparaison reproductible entre
problèmes continus et permutations.

## B. Modélisation du jeu

Les joueurs sont les descendants générés à une génération. Chaque joueur
tire une stratégie dans la distribution courante. Pour les vecteurs réels,
la mutation locale ajoute un bruit gaussien et la mutation exploratoire
réinitialise des coordonnées dans la boîte; au moins une coordonnée est
toujours modifiée. Pour le TSP, les deux stratégies sont l'échange de deux
villes et l'inversion d'un segment. Le vecteur
\(x=(x_1,x_2)\) donne la distribution des stratégies pour la génération
suivante.

Tous les objectifs sont minimisés. Pour le descendant \(j\), issu du premier
parent sélectionné, le gain brut et sa normalisation sont :

\[
g_{ij}=\max(0,f(parent_j)-f(descendant_j)),\qquad
r_{ij}=\min\left(1,\frac{g_{ij}}{|f(parent_j)|+10^{-12}}\right)\in[0,1].
\]

Le gain est donc un progrès relatif, borné et sans unité. Un descendant qui
n'améliore pas son parent reçoit un gain nul. À chaque génération, le jeu
calcule la récompense brute \(R_i\) comme la moyenne des \(r_{ij}\) observés
pour la stratégie \(i\). Si la stratégie n'est pas utilisée pendant cette
génération, sa récompense courante vaut zéro.

Les gains relatifs par enfant sont souvent très petits. Pour que la dynamique
réagisse à l'écart entre les opérateurs, le jeu corrigé applique une seconde
normalisation, par génération :

\[
R'_i = \begin{cases}
R_i / \max_k R_k & \text{si } \max_k R_k > \varepsilon,\\
0 & \text{sinon.}
\end{cases}
\]

Ainsi \(R'_i\in[0,1]\); le meilleur gain courant fixe l'échelle, et une
génération sans progrès ne fournit aucun signal artificiel.

Le jeu symétrique pénalise la congestion : une stratégie conserve son gain
mesuré, mais son utilité est pénalisée lorsque l'adversaire choisit la même
stratégie. Avec \(\rho\in[0,1]\), la matrice normalisée est :

\[
A_{ij}=\frac{R'_i+\rho(1-\mathbf{1}_{i=j})}{1+\rho}\in[0,1].
\]

Cette forme est la transformation affine positive de
\(R'_i-\rho\mathbf{1}_{i=j}\); elle en préserve l'ordre tout en bornant les
gains dans \([0,1]\). Les gains attendus sont
\(u=Ax\) et le gain moyen vaut \(\bar u=x^\top Ax\). Pour un taux
d'apprentissage \(\eta\), la dynamique discrète du réplicateur est :

\[
\tilde x_i=x_i\exp(\eta(u_i-\bar u)),\qquad
x_i'=(1-\mu)\frac{\tilde x_i}{\sum_k\tilde x_k}+\frac{\mu}{K},
\]

où \(K=2\), \(\mu=0{,}10\) est le plancher d'exploration uniforme, et les
probabilités finales restent positives et somment à un. Le jeu ne change que
les probabilités de mutation; sélection par tournoi de taille 3, croisement, remplacement
élitiste et taille de population restent communs aux trois méthodes.

La variante `game_legacy` conserve le comportement historique : elle utilise
les gains relatifs au parent tels quels et garde en mémoire la dernière
récompense lorsqu'un opérateur n'est pas observé. La méthode `game` utilise
la normalisation par génération ci-dessus. La baseline roulette choisit surtout
selon les proportions de gains; elle est donc nettement moins sensible à leur
faible taille absolue. Lorsque \(\rho=0\), il n'y a plus de coût
de congestion et la mise à jour devient une règle multiplicative de type
exponential weights sur les récompenses empiriques.

La congestion représente la compétition pour un nombre fini de descendants :
à gains observés comparables, la stratégie surutilisée perd une partie de son
avantage. Cette hypothèse est une régularisation en faveur de la diversité,
pas une affirmation que les opérateurs se nuisent physiquement ni que
l'équilibre du jeu soit l'optimum du problème. Le paramètre \(\rho\) contrôle
la force de cette pénalité.

Il faut donc qualifier précisément le terme « jeu ». Les descendants ne
s'affrontent pas dans une interaction stratégique observée : \(A_{ij}\) est
une matrice de gains stylisée, construite à partir des récompenses empiriques
et d'une pénalité de congestion supposée. L'équation du réplicateur est
mathématiquement une mise à jour multiplicative de type exponential weights,
centrée sur le gain moyen. L'hybridation teste ainsi cette dynamique
évolutionnaire plus une externalité de congestion; elle ne démontre pas qu'un
jeu non coopératif réaliste existe entre les opérateurs.

## C. Implémentation

Le noyau du GA se trouve dans src/base_algo.py. Les opérateurs et objectifs
propres aux fonctions continues et au TSP sont dans src/problems/continu.py et
src/problems/tsp.py. src/utils.py centralise la création des générateurs
aléatoires reproductibles. La matrice de gains, la normalisation et la mise à jour
du réplicateur sont isolées dans src/game_component.py. src/hybrid.py construit
la variante de jeu; src/baselines.py construit les références fixe et
roulette. Les scripts d'expérience séparent exécution, sensibilité et analyse.

Le croisement réel est arithmétique et borné; le croisement TSP est le
croisement ordonné OX. Les individus sont évalués une fois et les \(N\)
meilleurs individus de la réunion parents-descendants sont conservés. La
campagne standard s'arrête à 2 400 évaluations et la campagne étendue à
24 000. Avec les populations 10, 30 et 60, ces budgets sont des multiples
entiers de la population, donc chaque lot est complet. Le code tronque
seulement le dernier lot lorsque le budget n'est pas un multiple. Les graines principales sont
1001 à 1030;
chaque méthode d'une même graine démarre de la même population initiale.
Les coordonnées de TSP-20 utilisent la graine 20261123. Berlin52 est stocké
dans src/problems/data/berlin52.tsp; sa source TSPLIB95 et son interprétation
EUC_2D sont documentées à côté.

Le code est compatible avec Python 3.8 et versions ultérieures. NumPy sert au
calcul, Matplotlib aux figures et SciPy au test de Wilcoxon; ce sont les trois
dépendances externes déclarées. Douze tests unitaires couvrent les optima
analytiques, les bornes, les graines, les permutations, les distances
Berlin52, les deux normalisations des gains, la mise à jour, les probabilités
et le respect du budget.

## E. Expérimentation

### E.1 Protocole

La campagne principale comprend Rastrigin-10D et Rosenbrock-10D, toutes deux
avec optimum analytique 0, et deux TSP : l'instance synthétique TSP-20 et
Berlin52. Le code associe aux problèmes les seuils opérationnels suivants :
\(f\le10\) pour Rastrigin, \(f\le50\) pour Rosenbrock, et une tournée au plus
aussi courte qu'une tournée gloutonne plus proche voisin pour les TSP. Les
valeurs TSP sont lues depuis results/instances.json; ce ne sont pas des
optima. Pour Rosenbrock, le seuil courant est peu discriminant; le succès
strict \(f\le10\) présenté plus loin est descriptif et calculé après coup sur
les valeurs finales.

Trois méthodes sont comparées dans la campagne principale : mutation à
probabilités fixes, roulette adaptative proportionnelle aux gains moyens
récents, et jeu corrigé à \(\eta=0{,}35\), \(\rho=0{,}25\), \(\mu=0{,}10\).
La campagne comprend aussi l'ablation `game_legacy` contre `game`, la
sensibilité \(\eta\times\rho\), une grille \(\mu\times\) taille de population,
et le budget étendu. Les graines, budgets et nombres de lignes réellement
produites sont calculés à partir des CSV :

<!-- AUTO_CAMPAIGN_COUNTS_START -->
Les CSV recensent campagne principale : 360 runs, sensibilité eta-rho : 1 080 runs, budget étendu : 360 runs, ablation : 240 runs, sensibilité mu-population : 540 runs; soit 2 580 runs et 13 968 000 évaluations objectif au total.
<!-- AUTO_CAMPAIGN_COUNTS_END -->

Les traces de génération sont enregistrées à la taille de lot de la
population; le dernier lot peut être partiel.
Le temps est mesuré en secondes pour chaque run sur la machine d'exécution; il
inclut l'initialisation, les évaluations et les opérations du GA, mais pas
l'écriture des CSV ni la génération des figures. La vitesse de convergence
est la première évaluation exacte où le seuil de succès est atteint; sa
moyenne est calculée uniquement parmi les répétitions qui réussissent,
indiquées entre parenthèses.

Le test de Wilcoxon des rangs signés est bilatéral et apparié par graine. Il
compare le jeu à chacune des deux références pour chacune des quatre
instances. Les huit p-values sont corrigées par la méthode de Holm; le seuil
est \(\alpha=0{,}05\). Les tableaux sont arrondis à quatre décimales à partir
des fichiers CSV conservés à pleine précision.

### E.2 Résultats principaux

Chaque cellule de moyenne est moyenne ± écart-type des meilleures valeurs
finales; la médiane est indiquée séparément. « Meilleure valeur » est le
minimum observé. « Succès au seuil du problème » compte les runs qui atteignent
le seuil opérationnel du code. La colonne « succès strict a posteriori »
indique uniquement pour Rosenbrock les valeurs finales au plus égales à 10;
ce seuil descriptif n'a pas servi à sélectionner les paramètres. « Succès »
compte le nombre de runs qui atteignent le seuil, et
« évaluations au seuil » rapporte la moyenne parmi ces succès.

<!-- AUTO_MAIN_TABLE_START -->
| Instance | Méthode | Meilleure valeur | Moyenne ± écart-type | Médiane | Succès au seuil du problème | Succès strict a posteriori (Rosenbrock f≤10) | Évaluations au seuil (n) | Temps moyen (s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rastrigin-10D | Fixe | 3.9714 | 9.3019 ± 3.8236 | 8.5527 | 19/30 (63.3%) | — | 1789.7 (19) | 0.2589 |
| Rastrigin-10D | Roulette | 3.8222 | 9.1760 ± 3.3906 | 8.5062 | 19/30 (63.3%) | — | 1702.6 (19) | 0.3257 |
| Rastrigin-10D | Jeu corrigé | 4.4824 | 8.5894 ± 2.8124 | 8.0170 | 24/30 (80.0%) | — | 1695.0 (24) | 0.3332 |
| Rosenbrock-10D | Fixe | 6.2304 | 9.7686 ± 9.6496 | 8.1208 | 29/30 (96.7%) | 29/30 | 262.2 (29) | 0.2632 |
| Rosenbrock-10D | Roulette | 5.5042 | 7.9242 ± 0.8434 | 8.0357 | 30/30 (100.0%) | 29/30 | 222.2 (30) | 0.3174 |
| Rosenbrock-10D | Jeu corrigé | 6.7552 | 8.0310 ± 0.5376 | 8.1595 | 30/30 (100.0%) | 30/30 | 242.4 (30) | 0.3689 |
| TSP-20 | Fixe | 403.2006 | 466.4283 ± 29.6407 | 471.1902 | 6/30 (20.0%) | — | 1879.0 (6) | 0.3500 |
| TSP-20 | Roulette | 411.0507 | 465.8250 ± 35.4849 | 459.1212 | 7/30 (23.3%) | — | 2054.1 (7) | 0.4347 |
| TSP-20 | Jeu corrigé | 398.2171 | 470.6046 ± 38.0956 | 477.8602 | 6/30 (20.0%) | — | 1808.2 (6) | 0.4445 |
| Berlin52 | Fixe | 12942.0000 | 14222.5000 ± 636.2034 | 14343.0000 | 0/30 (0.0%) | — | — (0) | 0.4008 |
| Berlin52 | Roulette | 12419.0000 | 13870.4333 ± 662.1190 | 13869.5000 | 0/30 (0.0%) | — | — (0) | 0.4972 |
| Berlin52 | Jeu corrigé | 12676.0000 | 13862.3333 ± 595.1231 | 13807.0000 | 0/30 (0.0%) | — | — (0) | 0.4971 |
<!-- AUTO_MAIN_TABLE_END -->

Le test de Wilcoxon fournit les comparaisons suivantes. La différence médiane
est « jeu moins référence »; une valeur positive indique donc un résultat
numériquement moins bon pour le jeu.

<!-- AUTO_WILCOXON_TABLE_START -->
| Instance | Comparaison | Différence médiane | p brute | p corrigée Holm | Significatif à 0,05 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rastrigin-10D | Jeu – Fixe | -1.2554 | 0.2449 | 1.0000 | Non |
| Rastrigin-10D | Jeu – Roulette | -1.5011 | 0.3085 | 1.0000 | Non |
| Rosenbrock-10D | Jeu – Fixe | 0.0795 | 0.9193 | 1.0000 | Non |
| Rosenbrock-10D | Jeu – Roulette | -0.0169 | 0.3184 | 1.0000 | Non |
| TSP-20 | Jeu – Fixe | 14.6609 | 0.5978 | 1.0000 | Non |
| TSP-20 | Jeu – Roulette | 2.1766 | 0.7000 | 1.0000 | Non |
| Berlin52 | Jeu – Fixe | -283.0000 | 0.0327 | 0.2618 | Non |
| Berlin52 | Jeu – Roulette | -85.0000 | 1.0000 | 1.0000 | Non |
<!-- AUTO_WILCOXON_TABLE_END -->

Après correction de Holm des huit comparaisons, aucun contraste jeu-référence
n'atteint le seuil corrigé. Les temps du jeu sont plus élevés que ceux de la
baseline fixe sur les quatre problèmes, avec un surcoût visible dans le
tableau; la roulette coûte elle-même plus que la version fixe.

### E.3 Sensibilité

L'étude croise \(\eta\in\{0{,}15;0{,}35;0{,}65;2;5;10\}\) et
\(\rho\in\{0;0{,}25;0{,}5\}\), avec 30 répétitions par cellule et par
instance. Le taux d'apprentissage élevé vérifie explicitement si le
réplicateur peut déplacer les fréquences de stratégie lorsque les gains
normalisés sont faibles. Les nombres sont moyenne ± écart-type des valeurs finales; le
nombre de succès apparaît entre parenthèses.

**Rastrigin-10D** (succès si \(f\le10\))

<!-- AUTO_RASTRIGIN_SENS_START -->
| eta / rho | 0.00 | 0.25 | 0.50 |
| --- | ---: | ---: | ---: |
| 0.15 | 8.3171 ± 1.9300 (27/30) | 9.5290 ± 3.3874 (16/30) | 8.9994 ± 2.5776 (18/30) |
| 0.35 | 8.6988 ± 2.6983 (22/30) | 8.5894 ± 2.8124 (24/30) | 9.0780 ± 3.0946 (16/30) |
| 0.65 | 8.0776 ± 2.4373 (24/30) | 8.9025 ± 2.7991 (22/30) | 9.6378 ± 3.1773 (19/30) |
| 2.00 | 7.5894 ± 2.8307 (24/30) | 8.2965 ± 2.6339 (24/30) | 9.0886 ± 3.5041 (22/30) |
| 5.00 | 8.2873 ± 3.2322 (21/30) | 8.3312 ± 2.1990 (24/30) | 7.4754 ± 2.1944 (26/30) |
| 10.00 | 8.6412 ± 2.7708 (20/30) | 8.8814 ± 3.3842 (17/30) | 8.6197 ± 2.6920 (23/30) |
<!-- AUTO_RASTRIGIN_SENS_END -->

**TSP-20 synthétique** (succès si la tournée ne dépasse pas 437.6288)

<!-- AUTO_TSP20_SENS_START -->
| eta / rho | 0.00 | 0.25 | 0.50 |
| --- | ---: | ---: | ---: |
| 0.15 | 467.8783 ± 33.3493 (6/30) | 463.5751 ± 40.2832 (8/30) | 464.8326 ± 38.8533 (7/30) |
| 0.35 | 458.0865 ± 33.8956 (7/30) | 470.6046 ± 38.0956 (6/30) | 463.7713 ± 36.0531 (8/30) |
| 0.65 | 468.0062 ± 33.5698 (7/30) | 454.0279 ± 31.1444 (11/30) | 461.5571 ± 33.8602 (11/30) |
| 2.00 | 477.4179 ± 38.8006 (5/30) | 471.0929 ± 30.2596 (4/30) | 462.4553 ± 30.7266 (6/30) |
| 5.00 | 457.2689 ± 33.3447 (11/30) | 462.8541 ± 35.7016 (10/30) | 463.1340 ± 35.7846 (8/30) |
| 10.00 | 465.3104 ± 37.8395 (9/30) | 461.3367 ± 34.4657 (11/30) | 454.9155 ± 34.2966 (12/30) |
<!-- AUTO_TSP20_SENS_END -->

Ces valeurs montrent une sensibilité non monotone; le classement des taux et
coûts dépend de l'instance. Le meilleur réglage observé n'est pas retenu comme
nouveau réglage nominal, afin d'éviter de sélectionner un paramètre sur les
instances de test.
La figure de sensibilité représente les moyennes des 36 configurations (deux
instances, six taux, trois coûts de congestion) et provient des CSV bruts.

### E.4 Budget étendu à 24 000 évaluations

La campagne supplémentaire répète les quatre instances et les trois méthodes
sur les mêmes 30 graines, avec dix fois plus d'évaluations. Elle permet de
séparer les effets du budget de ceux du mécanisme de jeu. Berlin52 a un optimum
TSPLIB95 de 7542 ([source officielle des optima](https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/tsp/TSP-BEST.html)).
La colonne d'écart est calculée à partir de la moyenne des runs par rapport à
cet optimum; elle n'est pas un taux de succès du seuil glouton.

<!-- AUTO_HIGH_BUDGET_START -->
| Instance | Méthode | Meilleure valeur | Moyenne ± écart-type | Médiane | Succès | Évaluations au seuil (n) | Temps moyen (s) | Écart moyen à l'optimum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rastrigin-10D | Fixe | 0.0093 | 0.0418 ± 0.0263 | 0.0309 | 30/30 (100.0%) | 2386.7 (30) | 3.7770 | — |
| Rastrigin-10D | Roulette | 0.0179 | 0.0422 ± 0.0211 | 0.0409 | 30/30 (100.0%) | 2202.7 (30) | 2.9486 | — |
| Rastrigin-10D | Jeu corrigé | 0.0112 | 0.0373 ± 0.0229 | 0.0344 | 30/30 (100.0%) | 2021.6 (30) | 3.0889 | — |
| Rosenbrock-10D | Fixe | 2.2943 | 7.1382 ± 1.0102 | 7.4507 | 30/30 (100.0%) | 397.1 (30) | 3.0541 | — |
| Rosenbrock-10D | Roulette | 4.7674 | 7.2142 ± 0.7186 | 7.5016 | 30/30 (100.0%) | 222.2 (30) | 8.2690 | — |
| Rosenbrock-10D | Jeu corrigé | 6.3136 | 7.3980 ± 0.3447 | 7.5064 | 30/30 (100.0%) | 242.4 (30) | 5.5035 | — |
| TSP-20 | Fixe | 386.3747 | 386.5296 ± 0.8487 | 386.3747 | 30/30 (100.0%) | 3421.9 (30) | 3.3328 | — |
| TSP-20 | Roulette | 386.3747 | 386.3747 ± 0.0000 | 386.3747 | 30/30 (100.0%) | 3321.7 (30) | 3.9904 | — |
| TSP-20 | Jeu corrigé | 386.3747 | 386.3747 ± 0.0000 | 386.3747 | 30/30 (100.0%) | 3532.2 (30) | 4.8274 | — |
| Berlin52 | Fixe | 8844.0000 | 9434.6333 ± 343.8056 | 9421.0000 | 4/30 (13.3%) | 21600.8 (4) | 2.2636 | 25.09% |
| Berlin52 | Roulette | 8791.0000 | 9420.7667 ± 328.5658 | 9404.0000 | 3/30 (10.0%) | 20729.3 (3) | 3.1040 | 24.91% |
| Berlin52 | Jeu corrigé | 8793.0000 | 9381.8667 ± 319.4292 | 9376.0000 | 4/30 (13.3%) | 21485.5 (4) | 2.9165 | 24.39% |
<!-- AUTO_HIGH_BUDGET_END -->

Les p-values appariées de cette campagne sont également sauvegardées dans
results/high_budget_wilcoxon.csv. Les courbes de convergence correspondantes
sont dans results/convergence_24000_*.png.

### E.5 Ablation : ancienne et nouvelle échelle

La comparaison ablation apparie les graines et garde les autres paramètres
fixes. Le tableau reprend le GA fixe, la roulette et le jeu corrigé de la
campagne principale, et ajoute `game_legacy`. Le fichier `ablation_runs.csv`
réexécute aussi le jeu corrigé : les fitness coïncident avec la campagne
principale, et les temps affichés ici restent ceux de cette campagne.

<!-- AUTO_FOUR_METHODS_START -->
| Instance | Méthode | Moyenne ± écart-type | Médiane | Temps moyen (s) |
| --- | ---: | ---: | ---: | ---: |
| Rastrigin-10D | Fixe | 9.3019 ± 3.8236 | 8.5527 | 0.2589 |
| Rastrigin-10D | Roulette | 9.1760 ± 3.3906 | 8.5062 | 0.3257 |
| Rastrigin-10D | Jeu legacy | 10.0331 ± 2.8437 | 10.2176 | 0.2155 |
| Rastrigin-10D | Jeu corrigé | 8.5894 ± 2.8124 | 8.0170 | 0.3332 |
| Rosenbrock-10D | Fixe | 9.7686 ± 9.6496 | 8.1208 | 0.2632 |
| Rosenbrock-10D | Roulette | 7.9242 ± 0.8434 | 8.0357 | 0.3174 |
| Rosenbrock-10D | Jeu legacy | 8.1797 ± 0.3806 | 8.1937 | 0.1959 |
| Rosenbrock-10D | Jeu corrigé | 8.0310 ± 0.5376 | 8.1595 | 0.3689 |
| TSP-20 | Fixe | 466.4283 ± 29.6407 | 471.1902 | 0.3500 |
| TSP-20 | Roulette | 465.8250 ± 35.4849 | 459.1212 | 0.4347 |
| TSP-20 | Jeu legacy | 470.8803 ± 42.0031 | 464.6802 | 0.2697 |
| TSP-20 | Jeu corrigé | 470.6046 ± 38.0956 | 477.8602 | 0.4445 |
| Berlin52 | Fixe | 14222.5000 ± 636.2034 | 14343.0000 | 0.4008 |
| Berlin52 | Roulette | 13870.4333 ± 662.1190 | 13869.5000 | 0.4972 |
| Berlin52 | Jeu legacy | 14393.8333 ± 733.6770 | 14537.5000 | 0.2915 |
| Berlin52 | Jeu corrigé | 13862.3333 ± 595.1231 | 13807.0000 | 0.4971 |
<!-- AUTO_FOUR_METHODS_END -->

La famille ablation contient quatre tests appariés `game` contre `game_legacy`;
elle reçoit sa propre correction de Holm, séparée des huit tests principaux.

<!-- AUTO_ABLATION_WILCOXON_START -->
| Instance | Différence médiane (corrigé − legacy) | p brute | p corrigée Holm (famille ablation) | Significatif à 0,05 |
| --- | ---: | ---: | ---: | ---: |
| Rastrigin-10D | -1.7384 | 0.0473 | 0.1418 | Non |
| Rosenbrock-10D | -0.1939 | 0.0919 | 0.1839 | Non |
| TSP-20 | 6.7766 | 0.8078 | 0.8078 | Non |
| Berlin52 | -596.0000 | 0.0030 | 0.0119 | Oui |
<!-- AUTO_ABLATION_WILCOXON_END -->

Diagnostic du nouveau jeu : récompenses brutes moyennes avant la normalisation
par génération, fraction d'enfants améliorants, et étendue de \(p_0\) sur
toutes les générations et toutes les graines, hors population initiale.

<!-- AUTO_GAME_DIAGNOSTICS_START -->
| Instance | Récompense brute locale | Récompense brute exploratoire | Enfants améliorants (fraction) | p0 min | p0 max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rastrigin-10D | 0.009288 | 0.005712 | 0.057 | 0.2629 | 0.7967 |
| Rosenbrock-10D | 0.023958 | 0.012150 | 0.108 | 0.4300 | 0.8073 |
| TSP-20 | 0.002410 | 0.002993 | 0.053 | 0.2002 | 0.7396 |
| Berlin52 | 0.002106 | 0.002613 | 0.098 | 0.2013 | 0.7616 |
<!-- AUTO_GAME_DIAGNOSTICS_END -->

### E.6 Sensibilité au plancher et à la population

Le budget reste constant pendant que le plancher \(\mu\) et la taille de la
population varient. Ce test complémentaire porte sur Rastrigin-10D et TSP-20.

<!-- AUTO_MU_POPULATION_START -->
| Instance | Plancher mu | Population | Runs | Moyenne ± écart-type | Médiane |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rastrigin-10D | 0.05 | 10 | 30 | 3.2090 ± 1.8232 | 2.3685 |
| Rastrigin-10D | 0.05 | 30 | 30 | 8.1879 ± 2.2850 | 8.6026 |
| Rastrigin-10D | 0.05 | 60 | 30 | 10.9382 ± 3.1851 | 11.1169 |
| Rastrigin-10D | 0.10 | 10 | 30 | 3.5455 ± 1.4514 | 3.6726 |
| Rastrigin-10D | 0.10 | 30 | 30 | 8.5894 ± 2.8124 | 8.0170 |
| Rastrigin-10D | 0.10 | 60 | 30 | 11.2577 ± 3.0224 | 11.5705 |
| Rastrigin-10D | 0.20 | 10 | 30 | 4.0619 ± 1.6503 | 3.6788 |
| Rastrigin-10D | 0.20 | 30 | 30 | 8.4677 ± 2.6512 | 8.4843 |
| Rastrigin-10D | 0.20 | 60 | 30 | 12.5128 ± 3.7043 | 12.2538 |
| TSP-20 | 0.05 | 10 | 30 | 432.6692 ± 28.9648 | 425.6690 |
| TSP-20 | 0.05 | 30 | 30 | 462.1397 ± 25.3855 | 456.0498 |
| TSP-20 | 0.05 | 60 | 30 | 500.8341 ± 36.2779 | 501.4038 |
| TSP-20 | 0.10 | 10 | 30 | 447.6594 ± 39.0680 | 443.8234 |
| TSP-20 | 0.10 | 30 | 30 | 470.6046 ± 38.0956 | 477.8602 |
| TSP-20 | 0.10 | 60 | 30 | 508.3813 ± 31.5204 | 512.7121 |
| TSP-20 | 0.20 | 10 | 30 | 454.3396 ± 39.4477 | 444.6888 |
| TSP-20 | 0.20 | 30 | 30 | 451.6612 ± 32.1519 | 444.1431 |
| TSP-20 | 0.20 | 60 | 30 | 513.3667 ± 32.5010 | 516.4661 |
<!-- AUTO_MU_POPULATION_END -->

### E.7 Figures

Convergence moyenne, avec bandes d'un écart-type :

![Convergence Rastrigin-10D](../results/convergence_rastrigin.png)

![Convergence Rosenbrock-10D](../results/convergence_rosenbrock.png)

![Convergence TSP-20](../results/convergence_tsp20.png)

![Convergence Berlin52](../results/convergence_berlin52.png)

Évolution moyenne des fréquences de stratégie du jeu :

![Probabilités des stratégies](../results/strategies.png)

Valeurs finales par méthode :

![Boxplots des résultats](../results/boxplots.png)

Sensibilité du résultat moyen aux paramètres \(\eta\) et \(\rho\) :

![Courbes de sensibilité](../results/sensitivity.png)

Les fréquences montrent aussi l'effet des grands taux d'apprentissage :

![Réponse des fréquences au taux d'apprentissage](../results/sensitivity_strategies.png)

Récompenses brutes moyennes des opérateurs au cours de la recherche :

![Récompenses par stratégie](../results/rewards.png)

Les stratégies et récompenses au budget étendu sont aussi enregistrées dans
results/strategies_24000.png et results/rewards_24000.png.

## F. Analyse et discussion

<!-- AUTO_DISCUSSION_START -->
Au budget principal, la roulette a une moyenne finale plus basse que le jeu corrigé dans 2 cas sur quatre. Parmi les huit comparaisons appariées jeu-référence, aucune différence ne reste significative après correction de Holm. Le tableau à quatre méthodes compare aussi le nouveau jeu à son ancienne version.

Dans l'ablation appariée, la normalisation par génération donne une moyenne finale plus basse que l'échelle legacy dans les quatre cas. Après Holm, la famille d'ablation retient une comparaison significative sur quatre.

Pour Rosenbrock, le seuil de succès opérationnel f≤50 n'est pas discriminant au vu des meilleures valeurs finales. La moyenne et la médiane sont les mesures principales; la colonne de succès strict f≤10 est uniquement descriptive et a été calculée après coup à partir des résultats finaux.

Sur Rosenbrock à budget principal, l'écart-type du jeu corrigé est 0,5376, contre 9,6496 pour le GA fixe; leurs médianes sont 8,1595 et 8,1208, et leurs maxima observés sont 8,8072 et 60,7344. L'écart de dispersion persiste, mais le contraste jeu-fixe n'est pas significatif après Holm (p corrigée 1,0000).

À 24 000 évaluations, les trois méthodes atteignent le seuil de Rastrigin dans 30, 30, 30 runs chacune. Sur TSP-20, les écarts-types sont 0,8487 (fixe), 0,0000 (roulette) et 0,0000 (jeu); aucune différence ne reste significative après correction dans cette campagne. Pour Berlin52, les moyennes restent entre 9381,8667 et 9434,6333, soit 24,39–25,09 % au-dessus de l'optimum TSPLIB de 7542.

Le diagnostic par génération montre la fréquence locale p0 dans les plages suivantes : Rastrigin-10D : p0 de 0,2629 à 0,7967; Rosenbrock-10D : p0 de 0,4300 à 0,8073; TSP-20 : p0 de 0,2002 à 0,7396; Berlin52 : p0 de 0,2013 à 0,7616. Les moyennes des récompenses brutes et la fraction d'enfants améliorants sont détaillées dans le tableau et les traces dédiées.

À rho=0, le coût de congestion disparaît et la dynamique devient une mise à jour multiplicative de type exponential weights sur les récompenses. En moyennant tous les taux d'apprentissage, le rho de plus basse moyenne est 0,00 sur Rastrigin et 0,50 sur TSP-20. La meilleure cellule de chaque tableau peut correspondre à un autre rho; la grille ne montre donc pas un bénéfice uniforme du terme de congestion.

L'étude complémentaire fait varier le plancher et la taille de population à budget constant. Ses minima descriptifs (Rastrigin-10D : meilleure moyenne descriptive pour mu=0,05, population 10; TSP-20 : meilleure moyenne descriptive pour mu=0,05, population 10) ne sont pas utilisés pour retuner les paramètres nominaux.

Le jeu corrigé prend plus de temps que le GA fixe dans les quatre cas. La normalisation rend les écarts de récompense visibles, mais ne garantit pas une meilleure solution; les résultats et les tests appariés restent propres à ces instances et budgets.
<!-- AUTO_DISCUSSION_END -->

Limites : le nombre d'instances reste réduit; TSP-20 est synthétique; Berlin52
est une seule instance TSPLIB; et son seuil de succès glouton diffère de
l'écart à l'optimum. L'étude du plancher et de la population porte uniquement
sur Rastrigin-10D et TSP-20 à un taux d'apprentissage et un coût de congestion
nominaux. Le test de Wilcoxon ne remplace pas une validation sur un ensemble
externe. Les résultats restent circonscrits à ce protocole.

## Fichiers de résultats et reproductibilité

- results/runs.csv : répétitions de la campagne principale.
- results/sensitivity_runs.csv : grille \(\eta\times\rho\).
- results/high_budget_runs.csv : répétitions à 24 000 évaluations.
- results/ablation_runs.csv et results/ablation_wilcoxon.csv : comparaison
  appariée entre `game_legacy` et `game`.
- results/mu_population_runs.csv et results/mu_population_summary.csv :
  sensibilité complémentaire.
- results/summary.csv, results/wilcoxon.csv, results/ablation_summary.csv,
  results/high_budget_summary.csv et les CSV de sensibilité : agrégats et tests.
- results/instances.json : graines, coordonnées et seuils des instances TSP.
- results/*.png : figures référencées dans la Partie E.

Les historiques de génération volumineux sont ignorés dans le livrable. Ils
sont régénérés par `python experiments/run_experiments.py`; les CSV de
résultats légers et les figures restent présents. Les fichiers bruts gardent
plus de décimales que les tableaux et font foi en cas d'arrondi.



## Compléments expérimentaux — références mono-opérateur et population 10

Deux références supplémentaires ont été évaluées avec 30 graines appariées et un budget de 2 400 évaluations : `local_only` impose la mutation locale à chaque enfant, tandis que `exploratory_only` impose la mutation exploratoire. Ces références répondent directement à la question de savoir si le mécanisme adaptatif fait mieux qu'un opérateur utilisé seul.

Les tests de Wilcoxon appariés comparent `game` à chacune de ces références. La taille d'effet A12 est calculée dans le sens favorable à `game` (valeur objectif plus faible) : A12=0,5 indique une absence de tendance, A12>0,5 favorise le jeu. Les p-values sont corrigées par Holm au sein de la famille des huit comparaisons.

| Instance | Comparaison | A12 (jeu meilleur) | p corrigée Holm |
|---|---|---:|---:|
| Berlin52 | Jeu vs local seul | 0,833 | 0,00023 |
| Berlin52 | Jeu vs exploratoire seul | 0,300 | 0,14663 |
| Rastrigin-10D | Jeu vs local seul | 0,400 | 0,14663 |
| Rastrigin-10D | Jeu vs exploratoire seul | 0,900 | 0,00005 |
| Rosenbrock-10D | Jeu vs local seul | 0,600 | 0,78610 |
| Rosenbrock-10D | Jeu vs exploratoire seul | 0,900 | 0,00013 |
| TSP-20 | Jeu vs local seul | 0,567 | 0,78610 |
| TSP-20 | Jeu vs exploratoire seul | 0,433 | 0,28830 |

Ces résultats ne montrent pas une supériorité universelle du jeu : il surpasse nettement l'opérateur exploratoire seul sur Rastrigin et Rosenbrock, et l'opérateur local seul sur Berlin52. En revanche, il ne bat pas significativement toutes les références sur toutes les familles. Les CSV `single_operator_runs.csv`, `single_operator_summary.csv` et `single_operator_wilcoxon.csv` contiennent les valeurs complètes.

Une campagne complémentaire avec population 10 a été exécutée pour les méthodes `fixed`, `roulette` et `game`, sur les quatre problèmes, avec 30 graines par configuration et un budget constant de 2 400 évaluations. Aucune des huit comparaisons appariées `game` contre `fixed` ou `roulette` ne reste significative après correction de Holm. Le jeu ne démontre donc pas d'avantage statistique général dans cette configuration de petite population. Les données se trouvent dans `population10_runs.csv`, `population10_summary.csv` et `population10_wilcoxon.csv`; les courbes sont dans `population10_convergence_*.png` et `population10_strategies.png`.

| Instance | Méthode fixe (moyenne) | Roulette (moyenne) | Jeu (moyenne) | p Holm jeu/fixe | p Holm jeu/roulette |
|---|---:|---:|---:|---:|---:|
| Rastrigin-10D | 3,9194 | 3,7299 | 3,5455 | 1,0000 | 1,0000 |
| Rosenbrock-10D | 9,0731 | 7,2332 | 6,6974 | 1,0000 | 0,9526 |
| TSP-20 | 443,9691 | 449,3495 | 447,6594 | 1,0000 | 1,0000 |
| Berlin52 | 13 062,87 | 12 727,33 | 12 873,87 | 1,0000 | 1,0000 |

L'analyse de sensibilité utilise le test de Friedman en blocs de graines, en moyennant sur le facteur nuisance, puis une correction de Holm sur la famille des tests. Les taux d'apprentissage eta et coûts de congestion rho ne présentent pas d'effet statistiquement détectable sur les deux problèmes étudiés (p ajustées supérieures à 0,05). Le plancher mu n'est pas significatif après correction. En revanche, la taille de population est associée à une différence significative pour Rastrigin et TSP-20 (p ajustées respectivement 2,40×10⁻¹¹ et 1,89×10⁻⁹). Cette conclusion est limitée aux niveaux testés et au budget fixe. Voir `sensitivity_factor_tests.csv`.

### Écart à l'optimum et coût de calcul sur Berlin52

L'optimum TSPLIB de Berlin52 est 7 542. L'écart moyen est défini par `(moyenne - 7542) / 7542 × 100`. À 2 400 évaluations, le jeu obtient une moyenne de 13 862,33, soit un écart moyen de 83,80 %; le temps moyen mesuré est de 0,0810 s contre 0,0688 s pour `fixed`, soit un surcoût relatif de 17,71 %. À 24 000 évaluations, le jeu obtient une moyenne de 9 381,87, soit 24,39 % au-dessus de l'optimum; le temps moyen est de 0,8425 s contre 0,7190 s pour `fixed`, soit 17,18 % de surcoût. Le coût mesuré est donc réel, mais inférieur à l'estimation initiale de 25–55 % sur cet environnement. Les mesures détaillées sont enregistrées dans `berlin52_cost_metrics.csv` et `berlin52_cost_metrics_24000.csv`.

### Deuxième instance TSP synthétique

Une seconde instance euclidienne de 20 villes, générée avec une graine de coordonnées différente, a été évaluée sur 30 graines algorithmiques. Les moyennes finales sont 388,36 (`fixed`), 389,07 (`roulette`) et 390,40 (`game`). Aucune comparaison du jeu contre les références ne reste significative après Holm. Cette instance supplémentaire confirme qu'il ne faut pas généraliser les résultats d'un seul TSP synthétique. Voir `second_tsp_runs.csv`, `second_tsp_summary.csv` et `second_tsp_wilcoxon.csv`.

### Limites et extensions non incluses

La présente version conserve volontairement le jeu à deux stratégies (`mutation_locale` et `mutation_exploratoire`). Le troisième opérateur (par exemple mutation de Cauchy sur les problèmes continus) et la variante regret-matching ne sont pas intégrés à cette campagne : les ajouter nécessite de redéfinir les vecteurs de fréquences, les traces, les tests et les comparaisons de référence, puis de relancer 30 répétitions par configuration. Les présenter sans cette campagne complète serait méthodologiquement trompeur. Ils constituent une extension possible, et non un résultat de cette version.


## Références bibliographiques

1. Cuevas, E., Luque, A., Aguirre, N., Navarro, M. A. et Rodríguez, A. (2024).
   « Metaheuristic optimization with dynamic strategy adaptation:
   An evolutionary game theory approach ». *Physica A: Statistical Mechanics
   and its Applications*, 645, article 129831. DOI et numéro d'article
   confirmés sur la page de l'éditeur Elsevier.
   [https://doi.org/10.1016/j.physa.2024.129831](https://doi.org/10.1016/j.physa.2024.129831)
2. Consoli, P. A., Mei, Y., Minku, L. L. et Yao, X. (2016). « Dynamic
   selection of evolutionary operators based on online learning and fitness
   landscape analysis ». *Soft Computing*, 20, 3889–3914.
   [https://doi.org/10.1007/s00500-016-2126-x](https://doi.org/10.1007/s00500-016-2126-x)
3. Leboucher, C., Shin, H.-S., Chelouah, R., Le Ménec, S., Siarry, P.,
   Formoso, M., Tsourdos, A. et Kotenkoff, A. (2018). « An Enhanced Particle
   Swarm Optimisation Method Integrated With Evolutionary Game Theory ».
   *IEEE Transactions on Games*, 10(2), 221–230.
   [https://doi.org/10.1109/TG.2017.2787343](https://doi.org/10.1109/TG.2017.2787343)
4. Liu, H. et Nishi, T. (2022). « Strategy dynamics particle swarm
   optimizer ». *Information Sciences*, 582, 665–703.
   [https://doi.org/10.1016/j.ins.2021.10.028](https://doi.org/10.1016/j.ins.2021.10.028)
5. Yang, G. (2017). « Game Theory-Inspired Evolutionary Algorithm for Global
   Optimization ». *Algorithms*, 10(4), article 111.
   [https://doi.org/10.3390/a10040111](https://doi.org/10.3390/a10040111)
6. Reinelt, G. (1991). « TSPLIB—A Traveling Salesman Problem Library ».
   *ORSA Journal on Computing*, 3(4), 376–384.
   [https://doi.org/10.1287/ijoc.3.4.376](https://doi.org/10.1287/ijoc.3.4.376)

7. Thierens, D. (2005). “An Adaptive Pursuit Strategy for Allocating Operator Probabilities.” *Proceedings of the Genetic and Evolutionary Computation Conference (GECCO 2005)*, 1539–1546. Cette approche adapte les probabilités d'opérateurs et constitue un point de comparaison voisin de notre sélection adaptative. [Actes GECCO](https://gpbib.cs.ucl.ac.uk/gecco2005/docs/p1539.pdf)
8. DaCosta, L., Fialho, Á., Schoenauer, M. et Sebag, M. (2008). “Adaptive Operator Selection with Dynamic Multi-Armed Bandits.” *Proceedings of GECCO 2008*. Cette référence formalise la sélection adaptative d'opérateurs comme un problème de bandits dynamiques. [Manuscrit](https://www.cs.ubc.ca/~hutter/EARG.shtml/earg/papers08/pap333s1-dacosta.pdf)
9. Hart, S. et Mas-Colell, A. (2000). “A Simple Adaptive Procedure Leading to Correlated Equilibrium.” *Econometrica*, 68(5), 1127–1150. [DOI: 10.1111/1468-0262.00153](https://doi.org/10.1111/1468-0262.00153)
10. Hofbauer, J. et Sigmund, K. (1998). *Evolutionary Games and Population Dynamics*. Cambridge University Press. [DOI: 10.1017/CBO9781139173179](https://doi.org/10.1017/CBO9781139173179)
