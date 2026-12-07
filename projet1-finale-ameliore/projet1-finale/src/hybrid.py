"""Constructeur de l'AG hybride avec composant jeu évolutionnaire."""

from __future__ import annotations

from .base_algo import GeneticAlgorithm


def make_hybrid(**kwargs) -> GeneticAlgorithm:
    """Construit l'AG de jeu à normalisation par génération."""
    kwargs.setdefault("reward_scaling", "generation_max")
    return GeneticAlgorithm(algorithm="game", **kwargs)


def make_legacy_hybrid(**kwargs) -> GeneticAlgorithm:
    """Construit l'ancienne variante, à gains relatifs non remis à l'échelle."""
    kwargs.setdefault("reward_scaling", "parent_relative")
    return GeneticAlgorithm(algorithm="game_legacy", **kwargs)
