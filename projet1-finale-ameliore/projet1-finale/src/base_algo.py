"""Noyau commun de l'algorithme génétique, indépendant du choix de stratégie."""

from __future__ import annotations

import time
from typing import Dict, List, Optional

import numpy as np

from .game_component import normalize_gain, normalize_generation_rewards
from .utils import seeded_rng


class GeneticAlgorithm:
    """AG élitiste à budget exact et mécanisme de mutation injectable."""

    strategy_names = ("mutation_locale", "mutation_exploratoire")

    def __init__(self, population_size: int = 30, evaluation_budget: int = 2400,
                 seed: int = 1, target: Optional[float] = None,
                 algorithm: str = "fixed", learning_rate: float = 0.35,
                 congestion: float = 0.25, probability_floor: float = 0.10,
                 reward_scaling: Optional[str] = None):
        self.population_size = int(population_size)
        self.evaluation_budget = int(evaluation_budget)
        self.seed = int(seed)
        self.target = target
        self.algorithm = algorithm
        self.learning_rate = float(learning_rate)
        self.congestion = float(congestion)
        self.probability_floor = float(probability_floor)
        if reward_scaling is None:
            reward_scaling = ("generation_max" if algorithm == "game"
                              else "parent_relative")
        self.reward_scaling = reward_scaling
        if self.population_size < 2 or self.evaluation_budget < self.population_size:
            raise ValueError("Le budget doit couvrir une population d'au moins 2.")
        if algorithm not in ("fixed", "roulette", "game", "game_legacy",
                             "local_only", "exploratory_only"):
            raise ValueError("Algorithme inconnu: " + algorithm)
        if reward_scaling not in ("generation_max", "parent_relative"):
            raise ValueError("Normalisation de récompense inconnue: " + reward_scaling)

    @staticmethod
    def _tournament(fitness: np.ndarray, rng: np.random.Generator,
                    tournament_size: int = 3) -> int:
        candidates = rng.integers(0, len(fitness),
                                  size=min(tournament_size, len(fitness)))
        return int(candidates[np.argmin(fitness[candidates])])

    def run(self, problem) -> Dict[str, object]:
        """Exécute une répétition et retourne mesures finales et trace."""
        start = time.perf_counter()
        rng = seeded_rng(self.seed)
        count = min(self.population_size, self.evaluation_budget)
        population = []
        initial_fitness = []
        first_hit = np.nan
        for index in range(count):
            individual = problem.initialize(rng)
            value = float(problem.evaluate(individual))
            population.append(individual)
            initial_fitness.append(value)
            if (np.isnan(first_hit) and self.target is not None
                    and value <= self.target):
                first_hit = index + 1
        fitness = np.asarray(initial_fitness, dtype=float)
        evaluations = count
        probabilities = np.full(2, 0.5, dtype=float)
        reward_memory = np.zeros(2, dtype=float)
        history: List[Dict[str, float]] = []

        def record(used: np.ndarray, raw_rewards: np.ndarray,
                   improved_frac: float) -> None:
            row = {
                "evaluations": int(evaluations),
                "generation": len(history),
                "best": float(np.min(fitness)),
                "mean": float(np.mean(fitness)),
                "p0": float(probabilities[0]),
                "p1": float(probabilities[1]),
                "use0": float(used[0]),
                "use1": float(used[1]),
                "r0_raw": float(raw_rewards[0]),
                "r1_raw": float(raw_rewards[1]),
                "improved_frac": float(improved_frac),
            }
            history.append(row)

        record(np.zeros(2), np.zeros(2), 0.0)
        while evaluations < self.evaluation_budget:
            batch_size = min(self.population_size, self.evaluation_budget - evaluations)
            batch_children = []
            batch_fitness = []
            batch_operators = []
            batch_rewards = []
            batch_improved = []
            for _ in range(batch_size):
                p1_idx = self._tournament(fitness, rng)
                p2_idx = self._tournament(fitness, rng)
                child = problem.crossover(population[p1_idx], population[p2_idx], rng)
                if self.algorithm == "local_only":
                    operator = 0
                elif self.algorithm == "exploratory_only":
                    operator = 1
                elif self.algorithm == "fixed":
                    operator = int(rng.integers(0, 2))
                else:
                    operator = int(rng.choice(2, p=probabilities))
                child = problem.mutate(child, operator, rng)
                value = float(problem.evaluate(child))
                if (np.isnan(first_hit) and self.target is not None
                        and value <= self.target):
                    first_hit = evaluations + len(batch_children) + 1
                reward = normalize_gain(fitness[p1_idx], value)
                batch_improved.append(int(value < fitness[p1_idx]))
                batch_children.append(child)
                batch_fitness.append(value)
                batch_operators.append(operator)
                batch_rewards.append(reward)

            old_count = len(population)
            combined_population = population + batch_children
            combined_fitness = np.concatenate((fitness, np.asarray(batch_fitness)))
            keep = np.argsort(combined_fitness, kind="stable")[:old_count]
            population = [combined_population[int(i)] for i in keep]
            fitness = combined_fitness[keep]
            evaluations += batch_size
            used = np.bincount(batch_operators, minlength=2).astype(float) / batch_size
            generation_rewards = np.zeros(2, dtype=float)
            observed = np.zeros(2, dtype=bool)
            for operator in range(2):
                rewards_i = [batch_rewards[j] for j, op in enumerate(batch_operators)
                             if op == operator]
                if rewards_i:
                    generation_rewards[operator] = float(np.mean(rewards_i))
                    reward_memory[operator] = float(np.mean(rewards_i))
                    observed[operator] = True
            if self.algorithm in ("game", "game_legacy"):
                from .game_component import replicator_update
                if self.reward_scaling == "generation_max":
                    rewards_for_update = normalize_generation_rewards(
                        generation_rewards)
                else:
                    # Reproduit la version historique : moyenne mémorisée
                    # et gains relatifs au parent sans remise à l'échelle.
                    rewards_for_update = reward_memory
                probabilities = replicator_update(
                    probabilities, rewards_for_update, self.learning_rate,
                    self.congestion, self.probability_floor)
            elif self.algorithm == "roulette":
                # Appariement classique : allocation proportionnelle au gain
                # moyen récent, avec exploration minimale de chaque opérateur.
                raw = reward_memory + 1e-6
                matched = raw / np.sum(raw)
                probabilities = ((1.0 - self.probability_floor) * matched
                                 + self.probability_floor / 2.0)
            record(used, generation_rewards,
                   float(np.mean(batch_improved)) if batch_improved else 0.0)

        elapsed = time.perf_counter() - start
        return {
            "algorithm": self.algorithm,
            "reward_scaling": self.reward_scaling,
            "problem": problem.name,
            "seed": self.seed,
            "evaluations": evaluations,
            "best": float(np.min(fitness)),
            "mean_population": float(np.mean(fitness)),
            "success": int(self.target is not None and np.min(fitness) <= self.target),
            "target": float(self.target) if self.target is not None else np.nan,
            "evals_to_target": float(first_hit),
            "seconds": float(elapsed),
            "history": history,
        }
