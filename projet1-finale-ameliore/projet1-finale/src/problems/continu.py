"""Fonctions de test continues, toutes formulées en minimisation."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Tuple

import numpy as np


@dataclass(frozen=True)
class ContinuousProblem:
    """Fonction continue séparable par son interface, avec boîte de recherche."""

    name: str
    dimension: int
    bounds: Tuple[float, float]
    target: float
    optimum: float
    function: Callable[[np.ndarray], float]
    kind: str = "continuous"

    def evaluate(self, x: np.ndarray) -> float:
        return float(self.function(np.asarray(x, dtype=float)))

    def initialize(self, rng: np.random.Generator) -> np.ndarray:
        low, high = self.bounds
        return rng.uniform(low, high, size=self.dimension)

    def crossover(self, a: np.ndarray, b: np.ndarray,
                  rng: np.random.Generator) -> np.ndarray:
        # Croisement arithmétique avec extrapolation modérée.
        alpha = rng.uniform(-0.15, 1.15, size=self.dimension)
        return np.clip(alpha * a + (1.0 - alpha) * b, *self.bounds)

    def mutate(self, child: np.ndarray, operator: int,
               rng: np.random.Generator) -> np.ndarray:
        low, high = self.bounds
        result = np.array(child, dtype=float, copy=True)
        mask = rng.random(self.dimension) < max(1.0 / self.dimension, 0.1)
        if not np.any(mask):
            mask[int(rng.integers(self.dimension))] = True
        if operator == 0:
            # Mutation locale : bruit gaussien sur un petit sous-ensemble.
            result[mask] += rng.normal(0.0, 0.10 * (high - low),
                                       size=int(np.sum(mask)))
        elif operator == 1:
            # Mutation exploratoire : réinitialisation uniforme de gènes.
            result[mask] = rng.uniform(low, high, size=int(np.sum(mask)))
        else:
            raise ValueError("Opérateur continu inconnu")
        return np.clip(result, low, high)


def sphere(x: np.ndarray) -> float:
    return float(np.dot(x, x))


def rastrigin(x: np.ndarray) -> float:
    d = x.size
    return float(10.0 * d + np.sum(x * x - 10.0 * np.cos(2.0 * np.pi * x)))


def rosenbrock(x: np.ndarray) -> float:
    if x.size < 2:
        return float((1.0 - x[0]) ** 2)
    return float(np.sum(100.0 * (x[1:] - x[:-1] ** 2) ** 2
                        + (1.0 - x[:-1]) ** 2))


def make_continuous(name: str, dimension: int = 10) -> ContinuousProblem:
    """Construit une fonction test et son seuil de succès opérationnel."""
    key = name.lower()
    if key == "sphere":
        return ContinuousProblem("sphere", dimension, (-5.12, 5.12), 1e-3,
                                 0.0, sphere)
    if key == "rastrigin":
        # Seuil pratique fixe, différent de l'optimum analytique nul.
        return ContinuousProblem("rastrigin", dimension, (-5.12, 5.12), 10.0,
                                 0.0, rastrigin)
    if key == "rosenbrock":
        return ContinuousProblem("rosenbrock", dimension, (-2.0, 2.0), 50.0,
                                 0.0, rosenbrock)
    raise ValueError("Fonction continue inconnue: " + name)
