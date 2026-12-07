"""Instances euclidiennes reproductibles du problème du voyageur de commerce."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import numpy as np

from ..utils import seeded_rng


@dataclass(frozen=True)
class TSPProblem:
    """TSP symétrique à distances euclidiennes et permutations comme solutions."""

    name: str
    coordinates: np.ndarray
    target: float
    kind: str = "tsp"
    round_distances: bool = False
    source: str = "synthetic"
    instance_seed: Optional[int] = None

    @property
    def dimension(self) -> int:
        return int(self.coordinates.shape[0])

    def evaluate(self, route: np.ndarray) -> float:
        points = self.coordinates[np.asarray(route, dtype=int)]
        closed = np.vstack((points, points[:1]))
        edges = np.diff(closed, axis=0)
        lengths = np.sqrt(np.sum(edges * edges, axis=1))
        if self.round_distances:
            lengths = np.floor(lengths + 0.5)
        return float(np.sum(lengths))

    def initialize(self, rng: np.random.Generator) -> np.ndarray:
        return rng.permutation(self.dimension)

    def crossover(self, a: np.ndarray, b: np.ndarray,
                  rng: np.random.Generator) -> np.ndarray:
        """Croisement ordonné OX, qui conserve une permutation valide."""
        n = self.dimension
        left, right = sorted(rng.choice(n, size=2, replace=False).tolist())
        child = np.full(n, -1, dtype=int)
        child[left:right] = a[left:right]
        present = set(int(v) for v in child if v >= 0)
        fill = [int(v) for v in b if int(v) not in present]
        cursor = 0
        for position in list(range(right, n)) + list(range(0, left)):
            child[position] = fill[cursor]
            cursor += 1
        return child

    def mutate(self, child: np.ndarray, operator: int,
               rng: np.random.Generator) -> np.ndarray:
        result = np.array(child, dtype=int, copy=True)
        left, right = sorted(rng.choice(self.dimension, size=2,
                                       replace=False).tolist())
        if operator == 0:
            result[left], result[right] = result[right], result[left]
        elif operator == 1:
            result[left:right + 1] = result[left:right + 1][::-1]
        else:
            raise ValueError("Opérateur TSP inconnu")
        return result


def nearest_neighbor_length(coordinates: np.ndarray,
                            round_distances: bool = False) -> float:
    """Longueur d'une tournée gloutonne déterministe depuis la ville 0."""
    coords = np.asarray(coordinates, dtype=float)
    n = len(coords)
    remaining = set(range(1, n))
    route = [0]
    while remaining:
        current = route[-1]
        def edge_length(city):
            length = float(np.linalg.norm(coords[current] - coords[city]))
            return float(np.floor(length + 0.5)) if round_distances else length
        nxt = min(remaining, key=lambda city: (edge_length(city), city))
        route.append(nxt)
        remaining.remove(nxt)
    points = coords[route]
    closed = np.vstack((points, points[:1]))
    edges = np.diff(closed, axis=0)
    lengths = np.sqrt(np.sum(edges * edges, axis=1))
    if round_distances:
        lengths = np.floor(lengths + 0.5)
    return float(np.sum(lengths))


def make_tsp(size: int, seed: int) -> TSPProblem:
    """Génère une instance euclidienne fixe; le seuil est la tournée gloutonne."""
    rng = seeded_rng(seed)
    coordinates = rng.uniform(0.0, 100.0, size=(size, 2))
    target = nearest_neighbor_length(coordinates)
    return TSPProblem("tsp%d" % size, coordinates, target,
                      source="synthetic", instance_seed=seed)


def make_tsplib_berlin52() -> TSPProblem:
    """Charge Berlin52 depuis le fichier TSPLIB95 versionné dans le dépôt."""
    data_path = Path(__file__).resolve().parent / "data" / "berlin52.tsp"
    coordinates = []
    in_section = False
    with data_path.open(encoding="utf-8") as stream:
        for raw_line in stream:
            line = raw_line.strip()
            if line == "NODE_COORD_SECTION":
                in_section = True
                continue
            if line == "EOF":
                break
            if in_section and line:
                _node_id, x, y = line.split()
                coordinates.append((float(x), float(y)))
    points = np.asarray(coordinates, dtype=float)
    if points.shape != (52, 2):
        raise ValueError("Le fichier berlin52 doit contenir 52 coordonnées.")
    return TSPProblem(
        "berlin52", points, nearest_neighbor_length(points, round_distances=True),
        round_distances=True, source="TSPLIB95 berlin52", instance_seed=None)
