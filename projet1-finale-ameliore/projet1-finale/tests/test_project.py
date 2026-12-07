"""Tests unitaires : optima, permutations, normalisation et exécution."""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.base_algo import GeneticAlgorithm
from src.game_component import (normalize_gain, normalize_generation_rewards,
                                payoff_matrix, replicator_update)
from src.problems.continu import make_continuous
from src.problems.tsp import make_tsp, make_tsplib_berlin52, nearest_neighbor_length


class ContinuousTests(unittest.TestCase):
    def test_known_optima(self):
        self.assertAlmostEqual(make_continuous("sphere", 10).evaluate(np.zeros(10)), 0.0)
        self.assertAlmostEqual(make_continuous("rastrigin", 10).evaluate(np.zeros(10)), 0.0)
        self.assertAlmostEqual(make_continuous("rosenbrock", 10).evaluate(np.ones(10)), 0.0)

    def test_initialization_is_bounded_and_seeded(self):
        problem = make_continuous("rastrigin", 10)
        a = problem.initialize(np.random.default_rng(10))
        b = problem.initialize(np.random.default_rng(10))
        np.testing.assert_array_equal(a, b)
        self.assertTrue(np.all(a >= problem.bounds[0]))
        self.assertTrue(np.all(a <= problem.bounds[1]))


class TSPTests(unittest.TestCase):
    def test_operators_preserve_valid_route(self):
        problem = make_tsp(20, 31)
        rng = np.random.default_rng(7)
        a = problem.initialize(rng)
        b = problem.initialize(rng)
        child = problem.crossover(a, b, rng)
        self.assertEqual(set(child.tolist()), set(range(20)))
        for operator in (0, 1):
            mutated = problem.mutate(child, operator, rng)
            self.assertEqual(set(mutated.tolist()), set(range(20)))
            self.assertTrue(np.isfinite(problem.evaluate(mutated)))

    def test_tsp_target_is_reproducible_feasible_tour(self):
        p1 = make_tsp(20, 99)
        p2 = make_tsp(20, 99)
        self.assertEqual(p1.target, p2.target)
        self.assertEqual(p1.target, nearest_neighbor_length(p1.coordinates))
        self.assertGreater(p1.target, 0)

    def test_tsplib_berlin52_and_euc_2d_rounding(self):
        problem = make_tsplib_berlin52()
        self.assertEqual(problem.dimension, 52)
        self.assertEqual(problem.source, "TSPLIB95 berlin52")
        self.assertTrue(problem.round_distances)
        route = np.arange(52)
        self.assertAlmostEqual(problem.target,
                               nearest_neighbor_length(problem.coordinates, True))
        self.assertGreater(problem.evaluate(route), 0.0)


class GameTests(unittest.TestCase):
    def test_gain_is_clipped_and_normalized(self):
        self.assertAlmostEqual(normalize_gain(10, 8), 0.2)
        self.assertEqual(normalize_gain(10, 11), 0.0)
        self.assertEqual(normalize_gain(1, -10), 1.0)

    def test_generation_reward_scaling_uses_maximum(self):
        scaled = normalize_generation_rewards(np.array([0.001, 0.004]))
        np.testing.assert_allclose(scaled, [0.25, 1.0])
        self.assertTrue(np.all((scaled >= 0.0) & (scaled <= 1.0)))
        self.assertEqual(float(np.max(scaled)), 1.0)

    def test_generation_reward_scaling_handles_no_gain(self):
        scaled = normalize_generation_rewards(np.zeros(2))
        np.testing.assert_array_equal(scaled, [0.0, 0.0])
        x = replicator_update(np.array([0.5, 0.5]), scaled, 0.35, 0.25, 0.10)
        self.assertAlmostEqual(float(np.sum(x)), 1.0)
        self.assertGreaterEqual(float(np.min(x)), 0.05)

    def test_generation_scaling_moves_more_than_legacy_scale(self):
        raw = np.array([0.001, 0.004])
        scaled = normalize_generation_rewards(raw)
        old = replicator_update(np.array([0.5, 0.5]), raw, 0.35, 0.25, 0.10)
        new = replicator_update(np.array([0.5, 0.5]), scaled, 0.35, 0.25, 0.10)
        self.assertGreater(abs(new[1] - 0.5), 50.0 * abs(old[1] - 0.5))

    def test_game_legacy_reproduces_parent_relative_mode(self):
        problem_a = make_continuous("rastrigin", 3)
        problem_b = make_continuous("rastrigin", 3)
        legacy = GeneticAlgorithm(population_size=8, evaluation_budget=40,
                                  seed=17, algorithm="game_legacy")
        explicit_old_scale = GeneticAlgorithm(
            population_size=8, evaluation_budget=40, seed=17,
            algorithm="game", reward_scaling="parent_relative")
        result_a = legacy.run(problem_a)
        result_b = explicit_old_scale.run(problem_b)
        self.assertEqual(result_a["best"], result_b["best"])
        self.assertEqual(result_a["reward_scaling"], "parent_relative")
        np.testing.assert_allclose(
            [row["p0"] for row in result_a["history"]],
            [row["p0"] for row in result_b["history"]])

    def test_payoffs_and_probabilities(self):
        matrix = payoff_matrix(np.array([0.2, 0.8]), congestion=0.25)
        self.assertTrue(np.all(matrix >= 0.0))
        self.assertTrue(np.all(matrix <= 1.0))
        x = replicator_update(np.array([0.5, 0.5]), np.array([0.2, 0.8]),
                              learning_rate=0.35, congestion=0.25,
                              probability_floor=0.10)
        self.assertTrue(np.all(x > 0.0))
        self.assertAlmostEqual(float(np.sum(x)), 1.0)
        self.assertGreaterEqual(float(np.min(x)), 0.05)
        self.assertGreater(x[1], x[0])


    def test_single_operator_references_force_their_operator(self):
        problem = make_continuous("rastrigin", 3)
        local = GeneticAlgorithm(population_size=8, evaluation_budget=40,
                                  seed=91, algorithm="local_only").run(problem)
        exploratory = GeneticAlgorithm(population_size=8, evaluation_budget=40,
                                       seed=91, algorithm="exploratory_only").run(problem)
        for row in local["history"][1:]:
            self.assertAlmostEqual(row["use0"], 1.0)
            self.assertAlmostEqual(row["use1"], 0.0)
        for row in exploratory["history"][1:]:
            self.assertAlmostEqual(row["use0"], 0.0)
            self.assertAlmostEqual(row["use1"], 1.0)


    def test_fixed_budget_and_trace(self):
        problem = make_continuous("sphere", 3)
        solver = GeneticAlgorithm(population_size=8, evaluation_budget=37,
                                  seed=5, target=1e-3, algorithm="game")
        result = solver.run(problem)
        self.assertEqual(result["evaluations"], 37)
        self.assertEqual(result["history"][-1]["evaluations"], 37)
        for row in result["history"]:
            self.assertAlmostEqual(row["p0"] + row["p1"], 1.0)
            self.assertGreaterEqual(row["p0"], 0.05)
            self.assertGreaterEqual(row["p1"], 0.05)


if __name__ == "__main__":
    unittest.main()
