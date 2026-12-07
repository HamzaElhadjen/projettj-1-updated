# Données TSP

berlin52.tsp contient les 52 coordonnées de Berlin52, instance de la bibliothèque
TSPLIB95 de Gerhard Reinelt. Le dépôt contient une copie locale pour que les
expériences n'aient pas besoin d'accès réseau. Le code applique le type de poids
EUC_2D de TSPLIB : chaque distance entre deux villes est arrondie à l'entier le
plus proche avant de sommer les arêtes. Référence de la bibliothèque :
https://doi.org/10.1287/ijoc.3.4.376. Copie locale des coordonnées :
https://github.com/pdrozdowski/TSPLib.Net/blob/master/TSPLIB95/tsp/berlin52.tsp

La seconde instance, tsp20, est générée par src/problems/tsp.py avec la graine
20261123. Ses coordonnées sont sauvegardées dans results/instances.json avec
les sorties d'expérience.
