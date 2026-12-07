"""Constructeurs nommés des méthodes de référence."""

from __future__ import annotations

from .base_algo import GeneticAlgorithm


def make_baseline(name: str, **kwargs) -> GeneticAlgorithm:
    """Retourne la baseline à opérateurs fixes ou par roulette adaptative."""
    if name not in ("fixed", "roulette"):
        raise ValueError("Baseline inconnue: " + name)
    return GeneticAlgorithm(algorithm=name, **kwargs)
